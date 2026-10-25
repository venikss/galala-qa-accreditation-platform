"""Bounded upload validation and fail-closed ClamAV INSTREAM scanning."""
import hashlib
import socket
import struct
import zipfile
import re
from django.db import transaction
from pathlib import Path
from django.conf import settings
from rest_framework.exceptions import ValidationError
from .models import EvidenceVersion

ALLOWED_EXTENSIONS = {'.pdf','.docx','.xlsx','.csv','.txt','.png','.jpg','.jpeg','.zip','.doc','.xls'}

def validate_upload(upload):
    if upload.size <= 0 or upload.size > settings.MAX_EVIDENCE_BYTES:
        raise ValidationError({'file':'File must be nonempty and within the configured upload limit.'})
    name = Path(upload.name.replace('\\','/')).name
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS: raise ValidationError({'file':'Unsupported file type.'})
    upload.seek(0); header = upload.read(16); upload.seek(0)
    expected = {'.pdf':b'%PDF-', '.png':b'\x89PNG\r\n\x1a\n', '.jpg':b'\xff\xd8', '.jpeg':b'\xff\xd8', '.doc':b'\xd0\xcf\x11\xe0', '.xls':b'\xd0\xcf\x11\xe0'}
    if ext in expected and not header.startswith(expected[ext]):
        raise ValidationError({'file':'File contents do not match its extension.'})
    if ext in ('.docx','.xlsx','.zip'):
        try:
            with zipfile.ZipFile(upload) as archive:
                entries = archive.infolist()
                if len(entries)>10000 or sum(item.file_size for item in entries)>250*1024*1024:
                    raise ValidationError({'file':'Archive exceeds expanded content limits.'})
                if any(item.flag_bits & 1 or '..' in Path(item.filename.replace('\\','/')).parts or item.filename.startswith(('/', '\\')) or re.match(r'^[a-zA-Z]:',item.filename) or len(item.filename)>500 or (item.compress_size and item.file_size/item.compress_size>200) for item in entries):
                    raise ValidationError({'file':'Unsafe or encrypted archive.'})
                if ext in ('.docx','.xlsx'):
                    if any(any(active in item.filename.lower() for active in ('vbaproject','activex','embeddings/')) for item in entries):
                        raise ValidationError({'file':'Active or embedded Office content is not accepted.'})
                    for item in entries:
                        if item.filename.endswith('.rels'):
                            if item.file_size>1024*1024: raise ValidationError({'file':'Oversized relationship metadata.'})
                            from lxml import etree
                            raw=archive.read(item)
                            if b'<!doctype' in raw.lower() or b'<!entity' in raw.lower():
                                raise ValidationError({'file':'Office relationship declarations are not accepted.'})
                            try:
                                parser=etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False,huge_tree=False)
                                relationships=etree.fromstring(raw,parser=parser)
                            except etree.XMLSyntaxError as exc:
                                raise ValidationError({'file':'Invalid Office relationship metadata.'}) from exc
                            for relationship in relationships.iter():
                                attributes={etree.QName(key).localname.lower():value.strip().lower() for key,value in relationship.attrib.items()}
                                if attributes.get('targetmode')=='external' or attributes.get('target','').startswith(('http:','https:','file:','ftp:','//')):
                                    raise ValidationError({'file':'External Office relationships are not accepted.'})
                if ext == '.docx' and 'word/document.xml' not in archive.namelist():
                    raise ValidationError({'file':'Invalid Word document.'})
                if ext == '.xlsx' and 'xl/workbook.xml' not in archive.namelist():
                    raise ValidationError({'file':'Invalid spreadsheet.'})
        except zipfile.BadZipFile: raise ValidationError({'file':'Invalid archive.'})
        finally: upload.seek(0)
    if ext in ('.csv','.txt'):
        try:
            content=upload.read(); content.decode('utf-8-sig')
            if b'\0' in content: raise ValueError('Binary text')
        except (UnicodeError,ValueError): raise ValidationError({'file':'Text files must contain UTF-8 text.'})
        finally: upload.seek(0)
    digest = hashlib.sha256()
    for chunk in upload.chunks(): digest.update(chunk)
    upload.seek(0)
    return name, digest.hexdigest()


def scan_version(version):
    try:
        with socket.create_connection((settings.CLAMAV_HOST,settings.CLAMAV_PORT), timeout=settings.CLAMAV_TIMEOUT) as connection:
            connection.sendall(b'zINSTREAM\0')
            with version.file.open('rb') as stream:
                while chunk := stream.read(65536):
                    connection.sendall(struct.pack('!I',len(chunk))+chunk)
            connection.sendall(struct.pack('!I',0))
            result = bytearray()
            while len(result)<4096:
                data=connection.recv(4096-len(result))
                if not data: break
                result.extend(data)
                if b'\0' in data: break
            message=result.decode('utf-8','replace').strip('\0')
            if message == 'stream: OK': state='accepted'
            elif ' FOUND' in message: state='rejected'
            else: state='error'
    except (OSError, ValueError) as exc:
        state='error'; message=f'Scanner unavailable: {type(exc).__name__}'
    from backend.apps.studies.models import Study
    from backend.apps.studies.services import touch_study
    from django.utils import timezone
    from datetime import timedelta
    # Compatibility probes have no database identity; stored versions retain
    # the same scan outbox and lock their actual study or record workspace.
    if not isinstance(version,EvidenceVersion):
        version.scan_status=state;version.scan_detail=message[:500]
        return version
    from backend.apps.records.scopes import scope_of,lock_scope,touch_scope
    with transaction.atomic():
        scope=lock_scope(scope_of(version.evidence))
        version.refresh_from_db()
        version.scan_status=state; version.scan_detail=message[:500]
        version.next_scan_at=timezone.now()+timedelta(seconds=min(3600,15*(2**version.scan_attempts))) if state=='error' else None
        version.save(update_fields=['scan_status','scan_detail','next_scan_at','updated_at'])
        touch_scope(scope,version.created_by,version,'evidence.scanned')
    return version


@transaction.atomic
def create_version(evidence, upload, user):
    from .models import Evidence
    evidence=Evidence.objects.select_for_update().get(pk=evidence.pk)
    name,digest=validate_upload(upload)
    number=(evidence.versions.order_by('-number').values_list('number',flat=True).first() or 0)+1
    version=EvidenceVersion.objects.create(evidence=evidence,number=number,file=upload,original_name=name,
        sha256=digest,size=upload.size,created_by=user)
    # The pending version is a durable outbox; a periodic reconciler retries broker outages.
    from .tasks import dispatch_scan
    transaction.on_commit(lambda:dispatch_scan(str(version.pk)))
    evidence.current_version=version; evidence.save(update_fields=['current_version','updated_at'])
    return version
