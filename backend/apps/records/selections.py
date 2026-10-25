"""Safe unselection retains projections, file bytes, histories and frozen snapshots."""
from rest_framework.exceptions import ValidationError
from backend.apps.studies.services import touch_study
from .revisions import resources

def unselect_record(study,link,user):
    resource=link.source.resource
    model=resources()[resource]
    target=model.objects.select_for_update().get(pk=link.target_id)
    if resource=='courses' and study.datasets.filter(payload__course_id=str(target.pk)).exists():
        raise ValidationError('Remove dependent academic datasets before unselecting this course.')
    if resource=='evidence':
        versions={str(v) for v in target.versions.values_list('pk',flat=True)}
        if study.evidence_links.filter(evidence_version__evidence=target).exists():
            raise ValidationError('Remove requirement citations before unselecting this evidence.')
        for row in study.courses.all():
            if any(str(ref['version_id']) in versions for group in row.payload.get('_supporting_evidence',{}).values() for ref in group):
                raise ValidationError('Remove dependent course selections before unselecting this evidence.')
        if any(versions.intersection(row.payload.get('evidence_versions',[])) for row in study.datasets.all()) or any(versions.intersection(row.impact_evidence) for row in study.actions.all()):
            raise ValidationError('Remove dependent academic records and actions before unselecting this evidence.')
    target.archived=True;target.save(update_fields=['archived','updated_at'])
    link.active=False;link.save(update_fields=['active','updated_at'])
    touch_study(study,user,link,'record.unselected')

def compare_payloads(before,after):
    changes=[]
    ignored={'id','study','workspace','archived','revision','approved_revision','submitted_revision','approved_by','created_by','assigned_to','source_scope_key'}
    def walk(left,right,path=''):
        if len(changes)>=200:return
        if isinstance(left,dict) and isinstance(right,dict):
            for key in sorted(set(left)|set(right)):
                if not path and key in ignored:continue
                walk(left.get(key),right.get(key),f'{path}.{key}' if path else key)
        elif left!=right:changes.append({'field':path,'before':left,'after':right})
    walk(before,after)
    return changes
