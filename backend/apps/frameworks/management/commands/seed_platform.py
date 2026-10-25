"""Import source catalogs and template provenance without inventing university records."""
import hashlib
import json
import os
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from backend.apps.frameworks.models import SourceDocument, FrameworkVersion, TemplateVersion

class Command(BaseCommand):
    help='Import immutable framework catalogs and supplied template references; optional admin from environment.'
    @transaction.atomic
    def handle(self,*args,**options):
        base=settings.BASE_DIR
        for path in sorted((base/'frameworks').glob('*.json')):
            raw=path.read_bytes(); catalog=json.loads(raw); digest=hashlib.sha256(raw).hexdigest()
            source_path=catalog.get('source','')
            source_file=base/source_path
            source_digest=hashlib.sha256(source_file.read_bytes()).hexdigest() if source_file.is_file() else digest
            source,_=SourceDocument.objects.get_or_create(source_path=source_path or str(path.relative_to(base)),sha256=source_digest,
                defaults={'name':Path(source_path).name or path.name,'edition':str(catalog.get('version','')),'verified':False})
            FrameworkVersion.objects.get_or_create(key=catalog['id'],source_hash=digest,defaults={'type':catalog['type'],
                'version':str(catalog.get('version','')),'title':catalog.get('titleEn',catalog['id']),'catalog':catalog,'source':source})
        patterns=[('course-spec','CourseSpec_Template_jinja.docx'),('course-report','CourseReport_Template_jinja.docx'),
            ('faculty-self-study','نموذج الدراسة الذاتية للكلية.docx'),('program-review','نموذج مراجعة اعتماد برامجى معدل 2022.docx'),
            ('institutional-review','نموذج مراجعة اعتماد مؤسسى المعدل.docx')]
        from backend.documents.program_sources import QUALIFICATION_SOURCES,SPECIFICATION_SOURCES
        patterns.extend((key,f'LATEST FILES/{filename}') for key,filename in QUALIFICATION_SOURCES.items())
        patterns.extend(SPECIFICATION_SOURCES.items())
        # Source filenames can use composed or decomposed Arabic Unicode.
        import unicodedata
        root_files={unicodedata.normalize('NFC',p.name):p for p in base.glob('*.docx')}
        for key,name in patterns:
            path=(base/name) if (base/name).is_file() else root_files.get(unicodedata.normalize('NFC',name))
            if not path: continue
            digest=hashlib.sha256(path.read_bytes()).hexdigest(); relative=str(path.relative_to(base))
            source,_=SourceDocument.objects.get_or_create(source_path=relative,sha256=digest,defaults={'name':path.name,'edition':'supplied; applicability requires confirmation','verified':False})
            rules={'page_size':'A4','max_pages':100,'font':'Times New Roman','font_size':12,'line_spacing':1.5} if key=='faculty-self-study' else {}
            TemplateVersion.objects.get_or_create(key=key,sha256=digest,defaults={'name':path.name,'version':digest[:12],'source':source,'source_path':relative,'rules':rules})
        from backend.apps.records.models import StudySetupPolicy
        for kind in ('institutional','program'):
            framework=FrameworkVersion.objects.filter(type=kind).order_by('-created_at').first()
            template=TemplateVersion.objects.filter(key='faculty-self-study').order_by('-created_at').first() if kind=='institutional' else None
            if framework:
                StudySetupPolicy.objects.get_or_create(kind=kind,defaults={'framework':framework,'template':template,'profile':'faculty_without_postgraduate' if template else 'full'})
        username=os.getenv('GALALA_ADMIN_USERNAME','')
        password=os.getenv('GALALA_ADMIN_PASSWORD','')
        if username or password:
            if not username or not password: raise CommandError('Both GALALA_ADMIN_USERNAME and GALALA_ADMIN_PASSWORD are required.')
            if not get_user_model().objects.filter(username=username).exists():
                validate_password(password)
                get_user_model().objects.create_superuser(username=username,password=password)
                self.stdout.write('Created the explicitly configured administrator.')
        self.stdout.write(self.style.SUCCESS('Source catalogs and template references imported; no factual university sample data created.'))
