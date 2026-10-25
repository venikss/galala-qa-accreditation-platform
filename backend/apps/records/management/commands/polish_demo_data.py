"""Explicit local seed presentation migration; existing immutable histories stay intact."""
import hashlib
import json
import sys
from datetime import datetime,timedelta
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import BaseCommand,CommandError
from django.db import transaction
from backend.apps.records.demo_presentation import ACCOUNT_NAMES,clean_text,clean_values,clean_course

class Command(BaseCommand):
    def add_arguments(self,parser):parser.add_argument('--seed-report-stdin',action='store_true')
    def handle(self,*args,**options):
        if not options['seed_report_stdin'] or not settings.DEBUG:raise CommandError('Explicit local seed report input is required.')
        data=json.load(sys.stdin)
        if not data.get('programs') or not data.get('completed_at'):raise CommandError('A completed seed manifest is required.')
        from backend.apps.academics.models import CourseRecord,CourseRevision,AcademicDataset,DatasetRevision
        from backend.apps.evidence.models import Evidence,EvidenceVersion
        from backend.apps.evidence.services import scan_version
        from backend.apps.records.models import RecordRevision,RecordReview,CourseStageDecision
        from backend.apps.records.revisions import capture_revision,approve_record
        from backend.apps.records.course_workflow import stage_state,stage_submit,stage_review,stage_snapshot
        from backend.apps.records.examinations import sync_examinations,decide_exam
        from backend.apps.studies.models import Study
        from backend.apps.studies.services import touch_study
        from backend.apps.records.linking import select_record
        from backend.apps.improvement.models import ImprovementAction
        from django.db.models import Q
        cutoff=datetime.fromisoformat(data['completed_at'])+timedelta(seconds=10)
        users=get_user_model();renamed={}
        for old,(new,first,last) in ACCOUNT_NAMES.items():
            user=users.objects.filter(username=old).first() or users.objects.filter(username=new).first()
            if not user:raise CommandError('Seed accounts are unavailable.')
            user.username=new;user.first_name=first;user.last_name=last;user.save(update_fields=['username','first_name','last_name']);renamed[old]=new
        author=users.objects.get(username='course.author');reviewer=users.objects.get(username='qa.reviewer');qa=users.objects.get(username='qa.coordinator');admin=users.objects.filter(is_superuser=True,is_active=True).first()
        programs=[p['id'] for p in data['programs']];study_ids=[p['study_url'].rsplit('/',1)[-1] for p in data['programs']]
        ids=[r['id'] for p in data['programs'] for r in p['course_scenarios']]+[r['id'] for r in data.get('historical_test_offerings',[])]
        courses=list(CourseRecord.objects.filter(pk__in=ids).select_related('workspace'))
        states={str(c.pk):{stage:stage_state(c,stage)['state'] for stage in ('specification','complete_file')} for c in courses}
        # Changing a seed user's display name must not lose the demonstrable
        # approval scope of the exact same course revision. Ignore only that
        # presentation field, never academic content or a newer amendment.
        from copy import deepcopy
        for course in courses:
            prior=CourseStageDecision.objects.filter(course=course,stage='complete_file',state='approved',course_revision=course.revision).order_by('-created_at').first()
            if prior:
                before=deepcopy(prior.snapshot);now=stage_snapshot(course,'complete_file')
                for snapshot in (before,now):
                    for action in snapshot.get('actions',[]):action.pop('owner_name',None)
                if before==now:states[str(course.pk)]['complete_file']='approved'
        faculty=courses[0].workspace.faculty
        study_ids.extend(str(s.pk) for s in Study.objects.filter(faculty=faculty,program__isnull=True,created_at__lte=cutoff))
        evidence=Evidence.objects.filter(Q(workspace__program_id__in=programs)|Q(workspace__faculty=faculty,workspace__program__isnull=True),created_at__lte=cutoff)
        mapping={};changed=0
        with transaction.atomic():
            for asset in evidence.select_related('current_version'):
                version=asset.current_version
                asset.title=clean_text(asset.title).replace('Simulated ','').replace('simulated ','');asset.code=clean_text(asset.code);asset.description=clean_text(asset.description)
                if version and version.original_name.lower().endswith(('.txt','.csv')) and version.created_at<=cutoff:
                    raw=version.file.read();version.file.close()
                    text=clean_text(raw.decode('utf-8'));name=clean_text(version.original_name)
                    new=EvidenceVersion(evidence=asset,number=asset.versions.order_by('-number').first().number+1,original_name=name,size=len(text.encode()),sha256=hashlib.sha256(text.encode()).hexdigest(),created_by=qa)
                    new.file.save(name,ContentFile(text.encode()),save=False);new.save();scan_version(new);new.refresh_from_db()
                    if new.scan_status!='accepted':raise CommandError('A cleaned source did not pass real scanning.')
                    mapping[str(version.pk)]=str(new.pk);asset.current_version=new
                    mapping[version.sha256]=new.sha256
                asset.revision+=1;asset.save();capture_revision(asset,qa);asset.submitted_revision=asset.revision;asset.save(update_fields=['submitted_revision']);approve_record(asset,reviewer,'Source record reviewed')
                changed+=1
            datasets=list(AcademicDataset.objects.filter(workspace__program_id__in=programs,created_at__lte=cutoff))
            source_payloads={}
            for row in datasets:
                approved=row.approved_revision==row.revision
                old=RecordRevision.objects.filter(resource='datasets',record_id=row.pk,number=row.revision).first()
                row.payload=clean_values(row.payload,mapping);row.title=clean_text(row.title);row.code=clean_text(row.code)
                labels={'program_specification':'Program Specification','course_policy':'Assessment and Evidence Policy','students':'Student Cohort Statistics','course_catalog':'Course Catalog','qualification_description':'Qualification Reference Standards'}
                if row.kind in labels:row.title=labels[row.kind]+' — '+row.workspace.program.code
                if row.kind=='course_policy':row.payload['reference']='Assessment policy 2026/2027'
                if row.kind=='program_specification':
                    row.payload.update(mission='Develop graduates who apply disciplinary knowledge, professional judgment and responsible practice.',degree='Bachelor degree',academic_reference='Program academic reference and qualification framework')
                if row.kind=='students':row.payload.update(cohort='Course cohort 2026/2027',boundary_definition='Enrolled students, examination participants and pass counts use distinct populations; this cohort does not represent the entire program.')
                if row.payload.get('source'):row.payload['source']='Faculty academic records, 2026/2027'
                row.revision+=1;row.save();DatasetRevision.objects.create(dataset=row,number=row.revision,payload=row.payload,created_by=qa)
                new=capture_revision(row,qa)
                if approved:
                    row.submitted_revision=row.revision;row.save(update_fields=['submitted_revision']);approve_record(row,reviewer,'Academic source record reviewed')
                if old:mapping[str(old.pk)]=str(new.pk)
                source_payloads[str(new.pk)]=row.payload
            for task in ImprovementAction.objects.filter(workspace__program_id__in=programs,created_at__lte=cutoff):
                approved=task.approved_revision==task.revision
                for field in ('title','description','target','impact','resources'):setattr(task,field,clean_text(getattr(task,field)))
                if 'simulat' in task.description.lower():task.description='Provide guided practice, monitor participation and review the impact of formative feedback.'
                task.revision+=1;task.save();capture_revision(task,qa)
                if approved:task.submitted_revision=task.revision;task.save(update_fields=['submitted_revision']);approve_record(task,reviewer,'Improvement action reviewed')
            for course in courses:
                course.payload=clean_course(course.payload,mapping,source_payloads)
                # Source pins change explicitly to the new approved editions.
                for name in ('catalog_revision','program_revision','policy_revision'):
                    pin=course.payload.get('sources',{}).get(name)
                    if pin in mapping:course.payload['sources'][name]=mapping[pin]
                for row in course.payload.get('clos',[]):
                    for link in row.get('plo_links',[]):
                        if link.get('source_revision') in mapping:link['source_revision']=mapping[link['source_revision']]
                policy=source_payloads.get(course.payload.get('sources',{}).get('policy_revision'))
                if policy:
                    course.payload['policy']=policy
                    for exam in course.payload.get('examinations',[]):exam['policy_reference']=policy['reference']
                course.revision+=1;course.save();CourseRevision.objects.create(course=course,number=course.revision,payload=course.payload,created_by=qa);capture_revision(course,qa);sync_examinations(course,qa)
                previous=states[str(course.pk)]
                for exam in course.examinations.filter(archived=False):
                    decide_exam(exam,author,'submit');decide_exam(exam,reviewer,'approve','Examination blueprint reviewed')
                if previous['specification'] in ('approved','submitted','returned'):
                    stage_submit(course,author,'specification')
                    if previous['specification']!='submitted':stage_review(course,reviewer,'specification',previous['specification']=='approved','Specification reviewed' if previous['specification']=='approved' else 'Clarify the teaching plan and resubmit.')
                if previous['complete_file']=='approved':stage_submit(course,author,'complete_file');stage_review(course,reviewer,'complete_file',True,'Complete course file reviewed')
            for study in Study.objects.filter(pk__in=study_ids):
                study.title=clean_text(study.title);study.cycle='Accreditation cycle 2026/2027';study.save(update_fields=['title','cycle']);touch_study(study,qa,study,'demo.presentation_updated')
                from backend.apps.records.linking import reviewed_revision
                for resource in ('evidence','datasets','actions'):
                    children=list(study.record_links.filter(active=True,source__resource=resource).select_related('source'))
                    for child in children:
                        fresh=reviewed_revision(resource,child.source.record_id)
                        if fresh.pk!=child.source_id:select_record(study,fresh,admin,replace=True)
                # Upgrade the existing demo projections through normal selection;
                # source revisions and earlier outputs remain immutable.
                links=list(study.record_links.filter(active=True,source__resource='courses').select_related('source'))
                for link in links:
                    origin=CourseRecord.objects.filter(pk=link.source.record_id).first()
                    if origin and str(origin.pk) in states:
                        source=RecordRevision.objects.get(resource='courses',record_id=origin.pk,number=origin.revision)
                        from backend.apps.records.models import StudyRecordLink
                        projected=CourseRecord.objects.get(pk=link.target_id);scope=projected.payload.get('_workflow_provenance',{}).get('stage','specification')
                        select_record(study,source,admin,replace=True,course_stage=scope)
                from backend.apps.records.collection import latest_plan
                from backend.apps.records.models import StudyCollectionPlan,CollectionPlanConfirmation
                previous=latest_plan(study)
                if previous:
                    plan=StudyCollectionPlan.objects.create(study=study,number=previous.number+1,rules=clean_values(previous.rules),rationale='Academic record collection for the reporting period.',created_by=qa)
                    CollectionPlanConfirmation.objects.create(plan=plan,created_by=reviewer,comment='Collection scope and reporting periods reviewed.')
        self.stdout.write(json.dumps({'renamed_accounts':renamed,'courses_updated':len(courses),'source_evidence_updated':changed,'dataset_sources_updated':len(datasets),'simulated_data':True,'histories_preserved':True}))
