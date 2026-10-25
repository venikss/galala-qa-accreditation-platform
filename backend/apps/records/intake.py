"""Bounded, create-only academic import; preview writes are transactionally rolled back."""
import csv,hashlib,io,json
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError,PermissionDenied
from backend.api.permissions import require_workspace_access
from backend.api.serializers import DatasetSerializer
from backend.apps.academics.models import DatasetRevision
from backend.apps.studies.services import audit
from backend.apps.records.models import AcademicImportPreview,AcademicImportCommit
from backend.apps.records.revisions import capture_revision,record_payload
from backend.apps.records.scopes import lock_scope

MAX_ROWS=500
MAX_BYTES=2*1024*1024
ALLOWED={'kind','code','title','period','payload'}

def read_rows(request):
    if request.FILES:
        upload=request.FILES.get('file')
        if not upload or upload.size>MAX_BYTES:raise ValidationError('Import files must be within the 2 MB limit.')
        try:
            content=upload.read().decode('utf-8-sig')
            if upload.name.lower().endswith('.json'):rows=json.loads(content)
            elif upload.name.lower().endswith('.csv'):
                reader=csv.DictReader(io.StringIO(content))
                if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames) or not {'kind','code','title','period','source'}<=set(reader.fieldnames):raise ValidationError('CSV requires unique kind, code, title, period and source column headers.')
                rows=[]
                for raw in reader:
                    if len(rows)>=MAX_ROWS:raise ValidationError('Import at most 500 academic records per batch.')
                    if None in raw or any(v is None for v in raw.values()):raise ValidationError('CSV rows must have the same columns as their header.')
                    row={k:raw[k] for k in ('kind','code','title','period')};payload={k:v for k,v in raw.items() if k not in row and v!=''}
                    if 'evidence_versions' in payload:payload['evidence_versions']=[v.strip() for v in payload['evidence_versions'].split(';') if v.strip()]
                    if 'plos' in payload:
                        outcomes=[]
                        for line in payload['plos'].splitlines():
                            code,separator,text=line.partition('|')
                            if not separator:raise ValidationError('CSV outcome rows require code | description.')
                            outcomes.append({'code':code.strip(),'text':text.strip()})
                        payload['plos']=outcomes
                    row['payload']=payload;rows.append(row)
            else:raise ValidationError('Choose a UTF-8 CSV or JSON import file.')
        except (UnicodeError,ValueError,csv.Error) as exc:raise ValidationError('The import file is not valid UTF-8 CSV or JSON.') from exc
    else:rows=request.data.get('rows')
    if not isinstance(rows,list) or not rows or len(rows)>MAX_ROWS:raise ValidationError('Import between 1 and 500 academic records per batch.')
    if len(json.dumps(rows,ensure_ascii=False).encode())>MAX_BYTES:raise ValidationError('Import data must be within the 2 MB limit.')
    if any(not isinstance(row,dict) or set(row)-ALLOWED for row in rows):raise ValidationError('Import rows may contain only kind, code, title, period and payload. Approvals and ownership cannot be imported.')
    return rows

def validate_batch(workspace,rows,user,request,preview=True):
    errors=[];clean=[];ids=[]
    with transaction.atomic():
        for number,row in enumerate(rows,1):
            try:
                with transaction.atomic():
                    serializer=DatasetSerializer(data={**row,'workspace':str(workspace.pk)},context={'request':request})
                    serializer.is_valid(raise_exception=True)
                    obj=serializer.save(created_by=user,assigned_to=user)
                    clean.append({key:serializer.data[key] for key in ('kind','code','title','period','payload')});ids.append(str(obj.pk))
                    if not preview:
                        DatasetRevision.objects.create(dataset=obj,number=1,payload=record_payload(obj),created_by=user)
                        capture_revision(obj,user)
            except ValidationError as exc:errors.append({'row':number,'code':row.get('code',''),'errors':exc.detail})
        if preview or errors:transaction.set_rollback(True)
    return clean,ids,errors

@transaction.atomic
def preview_import(workspace,rows,request):
    require_workspace_access(request.user,workspace,write=True);lock_scope(workspace)
    clean,_,errors=validate_batch(workspace,rows,request.user,request)
    if errors:return {'valid':False,'row_count':len(rows),'errors':errors,'preview_id':None,'rows':[]}
    canonical=json.dumps(clean,sort_keys=True,separators=(',',':')).encode()
    item=AcademicImportPreview.objects.create(workspace=workspace,rows=clean,content_hash=hashlib.sha256(canonical).hexdigest(),expires_at=timezone.now()+timedelta(hours=1),created_by=request.user)
    audit(request.user,'academic_import.previewed',item,detail={'workspace':str(workspace.pk),'rows':len(clean)})
    return {'valid':True,'preview_id':str(item.pk),'row_count':len(clean),'rows':clean,'errors':[],'expires_at':item.expires_at,'content_hash':item.content_hash}

@transaction.atomic
def commit_import(workspace,preview_id,request):
    require_workspace_access(request.user,workspace,write=True);lock_scope(workspace)
    item=AcademicImportPreview.objects.select_for_update().filter(pk=preview_id,workspace=workspace).first()
    if not item:raise ValidationError('The academic import preview is unavailable.')
    if item.created_by_id!=request.user.pk:raise PermissionDenied('Only the preview author may commit this import.')
    prior=AcademicImportCommit.objects.filter(preview=item).first()
    if prior:return prior
    if item.expires_at<=timezone.now():raise ValidationError('The import preview expired. Preview the file again.')
    if hashlib.sha256(json.dumps(item.rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=item.content_hash:raise ValidationError('The import preview failed integrity verification.')
    _,ids,errors=validate_batch(workspace,item.rows,request.user,request,preview=False)
    if errors:raise ValidationError({'detail':'The records changed since preview. Preview again before committing.','rows':errors})
    receipt=AcademicImportCommit.objects.create(preview=item,record_ids=ids,created_by=request.user)
    audit(request.user,'academic_import.committed',receipt,detail={'workspace':str(workspace.pk),'rows':len(ids),'preview_hash':item.content_hash})
    return receipt
