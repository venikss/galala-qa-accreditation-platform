"""Read-only reconciliation; never guesses historical sources or rewrites records."""
import json
from collections import Counter
from django.core.management.base import BaseCommand
from backend.apps.academics.models import CourseRecord
from backend.apps.records.course_workflow import normalize_period

class Command(BaseCommand):
    help='Produce a read-only course workflow migration inventory as JSON.'
    def add_arguments(self,parser):parser.add_argument('--workspace',help='Limit to one authorized operator-selected workspace ID.')
    def handle(self,*args,**options):
        qs=CourseRecord.all_objects.select_related('workspace','study').order_by('pk')
        if options.get('workspace'):qs=qs.filter(workspace_id=options['workspace'])
        rows=[];counts=Counter()
        for course in qs.iterator():
            payload=course.payload or {};info=payload.get('course_info',{});issues=[]
            if info.get('course_code')!=course.course_code:issues.append('identity_conflict')
            if course.workspace_id and normalize_period(info.get('academic_year',''))!=normalize_period(course.workspace.academic_year):issues.append('period_conflict')
            codes=[x.get('clo_code','').strip().casefold() for x in payload.get('clos',[]) if x.get('clo_text','').strip()]
            if len(codes)!=len(set(codes)):issues.append('duplicate_clo_code')
            pins=payload.get('sources',{})
            if not pins.get('catalog_revision'):issues.append('missing_catalog_provenance')
            if not pins.get('program_revision'):issues.append('missing_program_provenance')
            if course.approved_revision and not course.stage_decisions.filter(stage='complete_file',state='approved',course_revision=course.approved_revision).exists():issues.append('specification_only_legacy_review')
            from backend.generators.common import validation_issues,relevant_issues,finalized_data
            from backend.models.course_data import FullCourseData
            try:
                errors=relevant_issues(validation_issues(finalized_data(FullCourseData.model_validate(payload))),document_key='course-spec')
                if errors:issues.append('planning_requires_correction')
            except Exception:issues.append('payload_requires_manual_reconciliation')
            for kind in ('clos','schedule','assessments'):
                ids=[x.get('id') for x in payload.get(kind,[]) if x.get('id')]
                if len(ids)!=len(set(ids)):issues.append(f'duplicate_{kind}_id')
            counts.update(issues)
            rows.append({'course_id':str(course.pk),'workspace_id':str(course.workspace_id) if course.workspace_id else None,'revision':course.revision,'payload_version':str(payload.get('version','1')),'archived':course.archived,'issues':issues,'action':'manual_reconciliation' if issues else 'compatible'})
        self.stdout.write(json.dumps({'schema':'course-migration-inventory/v1','read_only':True,'record_count':len(rows),'issue_counts':dict(counts),'records':rows},indent=2))
