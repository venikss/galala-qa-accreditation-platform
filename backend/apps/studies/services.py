import hashlib
import json
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils import timezone
from django.db.models import F
from rest_framework.exceptions import ValidationError
from backend.apps.audit.models import AuditEvent
from backend.apps.studies.models import Study, StudySnapshot, Applicability


def audit(user, action, obj, study=None, detail=None):
    event=AuditEvent.objects.create(actor=user, study=study, action=action, object_type=obj._meta.label_lower,
                              object_id=str(obj.pk), detail=detail or {})
    from backend.apps.identity.notifications import notify_for_event
    notify_for_event(event,obj,user)


def touch_study(study, user, obj, action='updated'):
    Study.objects.filter(pk=study.pk).update(revision=F('revision')+1, status='draft', updated_at=timezone.now())
    audit(user, action, obj, study)


def indicator_map(study):
    return {str(i['id']): (s, i) for s in study.framework.catalog.get('standards', []) for i in s.get('indicators', [])}


def initialize_applicability(study):
    for key, (standard, _) in indicator_map(study).items():
        excluded = study.profile == 'faculty_without_postgraduate' and str(standard.get('code')) == '11'
        Applicability.objects.create(study=study, indicator_id=key, applicable=not excluded,
            reason='Postgraduate studies excluded by the supplied faculty self-study template.' if excluded else '')


def readiness(study):
    mapping = indicator_map(study)
    applicability = {a.indicator_id: a.applicable for a in study.applicability.all()}
    responses = {r.indicator_id:r for r in study.responses.all()}
    waivers = {}
    for waiver in study.requirement_waivers.order_by('created_at'):
        waivers[(waiver.indicator_id, waiver.requirement_id)] = waiver
    links = {}
    for link in study.evidence_links.select_related('evidence_version'):
        links.setdefault((link.indicator_id, link.requirement_id), []).append(link.evidence_version)
    items = []
    verified_files = {}
    for key, (_, indicator) in mapping.items():
        if not applicability.get(key, True):
            continue
        response = responses.get(key)
        missing = []
        if not response or not response.narrative.strip(): missing.append('Narrative is missing')
        if not response or response.compliance == 'unassessed': missing.append('Compliance judgment is missing')
        answers = response.requirement_answers if response else {}
        for requirement in indicator.get('requirements', []):
            if not requirement.get('required', True): continue
            rid = requirement['id']
            answer = answers.get(rid, {})
            if answer.get('not_applicable') and str(answer.get('reason', '')).strip():
                waiver = waivers.get((key, rid))
                if waiver and waiver.approved and waiver.reason.strip() == str(answer['reason']).strip():
                    continue
                missing.append(f'{rid}: non-applicability requires an independent reviewer decision for this justification')
                continue
            versions = links.get((key, rid), [])
            accepted = []
            for version in versions:
                if version.pk not in verified_files:
                    valid=False
                    asset=version.evidence
                    if version.scan_status=='accepted' and version.file and (not asset.valid_from or asset.valid_from<=timezone.localdate()) and (not asset.valid_until or asset.valid_until>=timezone.localdate()):
                        try:
                            digest=hashlib.sha256()
                            with version.file.open('rb') as stream:
                                for chunk in iter(lambda:stream.read(65536),b''): digest.update(chunk)
                            valid=digest.hexdigest()==version.sha256
                        except (OSError,ValueError): valid=False
                    verified_files[version.pk]=valid
                if verified_files[version.pk]: accepted.append(version)
            if not accepted: missing.append(f'{rid}: accepted evidence file is missing')
        items.append({'indicator_id': key, 'ready': not missing, 'missing': missing,
                      'compliance': response.compliance if response else 'unassessed'})
    sections_missing = [key for key in ('profile','methodology','executive_summary','conclusion')
                        if not study.sections.filter(key=key).exclude(content='').exists()]
    datasets_missing = []
    from backend.apps.academics.datasets import academic_summary, validate_dataset_sources
    for dataset in study.datasets.all():
        if dataset.approved_revision != dataset.revision or not dataset.approved_by_id:
            datasets_missing.append(str(dataset.id))
        else:
            try: validate_dataset_sources(dataset)
            except ValidationError: datasets_missing.append(str(dataset.id))
    academic = academic_summary(study)
    datasets_missing = sorted(set(datasets_missing + academic['stale_course_datasets']))
    from backend.apps.records.collection import collection_readiness
    collection=collection_readiness(study)
    return {'study_id': str(study.pk), 'revision': study.revision, 'total': len(items),
            'ready_count': sum(item['ready'] for item in items), 'indicators': items,
            'collection':collection,
            'missing_sections': sections_missing, 'unreviewed_or_stale_datasets': datasets_missing, 'ready': collection['ready'] and not datasets_missing and bool(items) and all(i['ready'] for i in items) and not sections_missing}


def plain(qs, fields=None):
    qs=qs.order_by('id')
    values = list(qs.values(*fields)) if fields else list(qs.values())
    return json.loads(json.dumps(values, cls=DjangoJSONEncoder))


def snapshot_payload(study):
    from backend.apps.records.collection import plan_payload
    from backend.apps.publishing.generated_evidence import generated_provenance
    from backend.documents.registry import source_registry
    from backend.apps.academics.datasets import academic_summary
    evidence = []
    actions = plain(study.actions)
    owner_names = {str(action.pk): action.owner.get_full_name() or action.owner.username
                   for action in study.actions.select_related('owner') if action.owner_id}
    for action in actions:
        action['owner_name'] = owner_names.get(str(action['id']), '')
    for asset in study.evidence.prefetch_related('versions').order_by('id'):
        evidence.append({'id':str(asset.pk), 'title':asset.title, 'code':asset.code,'description':asset.description,'issuer':asset.issuer,'coverage_period':asset.coverage_period,
            'generated_source':generated_provenance(asset),'source_scope_key':asset.source_scope_key,'confidentiality':asset.confidentiality,'valid_from':str(asset.valid_from) if asset.valid_from else None,
            'valid_until':str(asset.valid_until) if asset.valid_until else None,
            'versions':plain(asset.versions, ['id','number','original_name','size','sha256','scan_status'])})
    return {
        'data_provenance':{'simulated':True,'academic_verification_required':True,'origin':'local demonstration seed'} if AuditEvent.objects.filter(study=study,action='demo.presentation_updated').exists() else {},
        'collection_plan':plan_payload(study),
        'study': {'id':str(study.pk), 'title':study.title,
            'faculty':{'id':str(study.faculty_id),'name':study.faculty.name,'code':study.faculty.code},
            'program':{'id':str(study.program_id),'name':study.program.name,'code':study.program.code} if study.program_id else None,
            'academic_year':study.academic_year, 'cycle':study.cycle, 'profile':study.profile,'revision':study.revision},
        'record_sources':[{'resource':link.source.resource,'record_id':str(link.source.record_id),'revision':link.source.number,'target_id':str(link.target_id),'source_revision':str(link.source_id)} for link in study.record_links.filter(active=True).select_related('source').order_by('id')],
        'framework':study.framework.catalog,
        'template_registry':source_registry(),
        'template': {'id':str(study.template_id),'sha256':study.template.sha256,'rules':study.template.rules} if study.template_id else None,
        'applicability':plain(study.applicability, ['indicator_id','applicable','reason']),
        'responses':plain(study.responses, ['id','indicator_id','narrative','strengths','weaknesses','compliance','requirement_answers','revision']),
        'sections':plain(study.sections, ['key','title','content','order','revision']),
        'evidence':evidence,
        'evidence_links':[{'id':row['id'],'indicator_id':row['indicator_id'],'requirement_id':row['requirement_id'],'evidence_version':row['evidence_version_id']} for row in plain(study.evidence_links, ['id','indicator_id','requirement_id','evidence_version_id'])],
        'courses':plain(study.courses, ['id','course_code','source_scope_key','title','payload','revision','approved_revision','approved_by_id']),
        'datasets':plain(study.datasets),
        'academic_summary':academic_summary(study),
        'assignments':plain(study.assignments), 'kpis':plain(study.kpis), 'actions':actions, 'surveys':plain(study.surveys), 'reviews':plain(study.reviews),
        'requirement_waivers':plain(study.requirement_waivers),
    }


@transaction.atomic
def build_snapshot(study, user, approved=False):
    # Caller and all content mutation services lock the study for a consistent boundary.
    study = Study.objects.select_for_update(of=('self',)).select_related('faculty','program','framework','template').get(pk=study.pk)
    payload = snapshot_payload(study)
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    snapshot = StudySnapshot.objects.create(study=study, revision=study.revision, payload=payload,
        content_hash=digest, created_by=user, approved=approved)
    audit(user, 'snapshot.approved' if approved else 'snapshot.created', snapshot, study)
    return snapshot
