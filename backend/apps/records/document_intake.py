"""Accepted private sources produce reviewable proposals, never automatic approvals."""
import hashlib,json,subprocess,sys,tempfile
from datetime import timedelta
from pathlib import Path
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError,PermissionDenied
from backend.api.permissions import require_workspace_access
from backend.apps.evidence.models import EvidenceVersion
from backend.apps.records.models import DocumentIntake,DocumentIntakeCommit
from backend.apps.records.course_workflow import fingerprint,can_assign
from backend.apps.academics.datasets import validate_dataset_sources
from types import SimpleNamespace

KINDS=('program_specification','course_catalog','course_specification','schedule','grades')
MAX_BYTES=20*1024*1024

def source_check(item):
    validate_dataset_sources(SimpleNamespace(workspace=item.workspace,workspace_id=item.workspace_id,study=None,payload={'evidence_versions':[str(item.source_id)]}))
    if item.source.sha256!=item.source_hash:raise ValidationError('The preview source hash changed. Create a new preview.')

def intake_payload(item):
    return {'id':str(item.pk),'preview_id':str(item.pk),'status':item.status,'kind':item.kind,'parser_version':item.parser_version,'source_hash':item.source_hash,'source_version':str(item.source_id),'proposals':item.proposals,'warnings':item.warnings,'expires_at':item.expires_at,'committed_records':item.committed_records,'review_required':True}

@transaction.atomic
def create_preview(workspace,user,version_id,kind):
    require_workspace_access(user,workspace,write=True)
    if kind not in KINDS:raise ValidationError('Choose a supported document intake kind.')
    if kind in ('program_specification','course_catalog') and not can_assign(user,workspace):raise PermissionDenied('A faculty/program administrator registers official source documents.')
    source=EvidenceVersion.objects.select_related('evidence').filter(pk=version_id,evidence__workspace=workspace).first()
    if not source:raise ValidationError('Select an available source evidence version in this workspace.')
    from .access import require_evidence_access
    require_evidence_access(user,source.evidence)
    if source.size>MAX_BYTES:raise ValidationError('Document extraction is limited to 20 MB.')
    suffix=Path(source.original_name).suffix.lower()
    if suffix not in ('.pdf','.docx'):raise ValidationError('Local extraction supports text-based PDF and DOCX. Use existing CSV/JSON intake or manual entry for other formats.')
    item=DocumentIntake(workspace=workspace,source=source,source_hash=source.sha256,kind=kind,expires_at=timezone.now()+timedelta(hours=24),created_by=user)
    source_check(item);item.save()
    from .tasks import dispatch_document_intake
    transaction.on_commit(lambda:dispatch_document_intake(str(item.pk)))
    return item

def extract(item_id):
    with transaction.atomic():
        item=DocumentIntake.objects.select_for_update().select_related('source','workspace').filter(pk=item_id).first()
        if not item or item.status not in ('queued','running') or item.attempts>=3:return
        if item.lease_until and item.lease_until>timezone.now():return
        if item.expires_at<=timezone.now():
            item.status='expired';item.save();return
        item.status='running';item.attempts+=1;item.lease_until=timezone.now()+timedelta(seconds=90);item.save()
    try:
        source_check(item)
        suffix=Path(item.source.original_name).suffix.lower()
        with tempfile.TemporaryDirectory(prefix='qa-intake-') as directory:
            path=Path(directory)/('source'+suffix)
            digest=hashlib.sha256();size=0
            with item.source.file.open('rb') as source,path.open('wb') as destination:
                for chunk in iter(lambda:source.read(65536),b''):
                    size+=len(chunk)
                    if size>MAX_BYTES:raise ValidationError('Document exceeds the extraction size limit.')
                    digest.update(chunk);destination.write(chunk)
            if digest.hexdigest()!=item.source_hash:raise ValidationError('Document failed integrity validation.')
            completed=subprocess.run([sys.executable,'-m','backend.apps.records.document_parser',str(path),suffix],capture_output=True,timeout=30,check=False)
            if completed.returncode or len(completed.stdout)>2*1024*1024:raise ValidationError('Document extraction exceeded its processing limit. Enter the information manually.')
            result=json.loads(completed.stdout)
        if not result.get('ok'):raise ValidationError(result.get('error','Document extraction is unavailable.'))
        proposals=result['data']
        if item.kind=='course_specification' and proposals.get('clos'):proposals['outcomes']=proposals['clos']
        warnings=['Verify every extracted value against the original document. Extraction does not establish academic approval.']
        if not proposals['locations']:
            status='needs_manual';warnings.append('No extractable text was found. Scanned documents require manual entry; OCR is not enabled.')
        else:
            status='ready'
            if not proposals['outcomes'] and item.kind in ('program_specification','course_specification'):warnings.append('No confidently structured outcome rows were identified. Enter or correct outcomes manually using the source text.')
            if item.kind=='course_catalog' and not proposals['courses']:warnings.append('No structured catalog rows were identified. Supply verified course entries manually.')
        proposals['source']={'evidence_version':str(item.source_id),'sha256':item.source_hash,'original_name':item.source.original_name}
        DocumentIntake.objects.filter(pk=item.pk,status='running').update(status=status,proposals=proposals,warnings=warnings,lease_until=None)
    except Exception as exc:
        # Bounded public message; subprocess diagnostics and source content stay private.
        message=str(getattr(exc,'detail',exc))[:500]
        DocumentIntake.objects.filter(pk=item.pk,status='running').update(status='needs_manual',warnings=[message,'Use manual entry; no academic records were replaced.'],lease_until=None)

@transaction.atomic
def commit_preview(workspace,user,preview_id,request):
    require_workspace_access(user,workspace,write=True)
    item=DocumentIntake.objects.select_for_update().select_related('source','workspace').filter(pk=preview_id,workspace=workspace).first()
    if not item:raise ValidationError('Document preview unavailable.')
    if item.created_by_id!=user.pk:raise PermissionDenied('Only the preview author may confirm its corrections.')
    if item.kind in ('program_specification','course_catalog') and not can_assign(user,workspace):raise PermissionDenied('A faculty/program administrator confirms official source documents.')
    previous=DocumentIntakeCommit.objects.filter(preview=item).first()
    if previous:return previous
    if item.expires_at<=timezone.now():raise ValidationError('The preview expired. Extract the source again.')
    if item.status not in ('ready','needs_manual'):raise ValidationError('Wait for extraction before confirming the document.')
    source_check(item)
    if request.data.get('confirmed_source_hash')!=item.source_hash:raise ValidationError('Confirm the exact source hash shown in the extraction preview.')
    if item.kind in ('program_specification','course_catalog'):
        from .intake import validate_batch
        rows=request.data.get('rows')
        if not isinstance(rows,list) or not rows or len(rows)>100:raise ValidationError('Confirm between 1 and 100 corrected academic rows.')
        for row in rows:
            if not isinstance(row,dict) or row.get('kind')!=item.kind or set(row)-{'kind','code','title','period','payload'}:raise ValidationError('Confirmed rows must match the extraction kind and cannot contain ownership or approvals.')
            body=row.get('payload')
            if not isinstance(body,dict):raise ValidationError('Each academic row requires a corrected payload.')
            body['evidence_versions']=list(dict.fromkeys([*body.get('evidence_versions',[]),str(item.source_id)]))
        if len(json.dumps(rows).encode())>2*1024*1024:raise ValidationError('Confirmed intake data exceeds 2 MB.')
        clean,ids,errors=validate_batch(workspace,rows,user,request,preview=False)
        if errors:raise ValidationError({'rows':errors})
        confirmed=clean
    else:
        from backend.apps.academics.models import CourseRecord,CourseRevision
        from backend.api.serializers import CourseSerializer
        from backend.api.views import Conflict
        from .revisions import capture_revision
        course=CourseRecord.objects.select_for_update().filter(pk=request.data.get('course_id'),workspace=workspace).first()
        if not course:raise ValidationError('Choose an available course offering.')
        if request.data.get('expected_revision')!=course.revision:raise Conflict('The course changed. Compare the extraction against the latest revision.')
        payload=request.data.get('payload')
        if not isinstance(payload,dict):raise ValidationError('Confirm the corrected complete course payload before applying extraction.')
        if len(json.dumps(payload).encode())>2*1024*1024:raise ValidationError('Course intake data exceeds 2 MB.')
        if item.kind=='course_specification':
            import uuid
            original={row.get('id'):row for row in course.payload.get('clos',[]) if row.get('id')}
            by_content={(str(row.get('clo_code','')).strip(),str(row.get('clo_text','')).strip()):row.get('id') for row in course.payload.get('clos',[]) if row.get('id')}
            for index,row in enumerate(payload.get('clos',[])):
                if not isinstance(row,dict):continue
                pair=(str(row.get('clo_code','')).strip(),str(row.get('clo_text','')).strip())
                prior=original.get(row.get('id'))
                if prior and pair==(str(prior.get('clo_code','')).strip(),str(prior.get('clo_text','')).strip()):continue
                if pair in by_content:row['id']=by_content[pair]
                elif not row.get('id') or row.get('id') in original:row['id']=str(uuid.uuid5(item.pk,f'clo:{index}:{pair[0]}:{pair[1]}'))
        refs=payload.setdefault('_intake_sources',[])
        if not isinstance(refs,list):raise ValidationError('Intake source references must be a list.')
        refs.append({'preview':str(item.pk),'version_id':str(item.source_id),'sha256':item.source_hash,'kind':item.kind})
        serializer=CourseSerializer(course,data={'payload':payload},partial=True,context={'request':request});serializer.is_valid(raise_exception=True)
        course=serializer.save(revision=course.revision+1)
        CourseRevision.objects.create(course=course,number=course.revision,payload=course.payload,created_by=user)
        from .examinations import sync_examinations
        sync_examinations(course,user);capture_revision(course,user)
        ids=[str(course.pk)];confirmed=course.payload
    receipt=DocumentIntakeCommit.objects.create(preview=item,record_ids=ids,confirmed_hash=fingerprint(confirmed),created_by=user)
    item.committed_records=ids;item.status='committed';item.save(update_fields=['committed_records','status','updated_at'])
    from backend.apps.studies.services import audit
    audit(user,'course_intake.confirmed',receipt,detail={'workspace':str(workspace.pk),'source_hash':item.source_hash,'parser':item.parser_version,'kind':item.kind})
    return receipt
