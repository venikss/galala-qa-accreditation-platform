"""Explicit, versioned academic collection requirements; never guessed from counts."""
from types import SimpleNamespace
from fastapi import HTTPException
from rest_framework import serializers
from backend.apps.academics.models import AcademicDataset
from backend.apps.academics.datasets import validate_dataset_sources
from .revisions import resources

class PeriodInput(serializers.Serializer):
    academic_year=serializers.CharField(max_length=30)
    semester=serializers.ChoiceField(choices=['any','year','fall','spring','summer'],default='any')
    def validate_academic_year(self,value):
        from .course_workflow import normalize_period
        return normalize_period(value)

class CollectionRuleInput(serializers.Serializer):
    key=serializers.RegexField(r'^[a-zA-Z0-9_-]{1,60}$')
    title=serializers.CharField(max_length=300)
    resource=serializers.ChoiceField(choices=list(resources()))
    dataset_kind=serializers.ChoiceField(choices=list(AcademicDataset.KINDS),required=False,allow_blank=True,default='')
    codes=serializers.ListField(child=serializers.CharField(max_length=100),max_length=300,default=list)
    periods=PeriodInput(many=True,allow_empty=False)
    minimum=serializers.IntegerField(min_value=1,max_value=10000,default=1)
    course_stage=serializers.ChoiceField(choices=['specification','complete_file'],default='specification')
    standard_id=serializers.CharField(max_length=100,required=False,allow_blank=True,default='')
    program=serializers.UUIDField(required=False,allow_null=True,default=None)
    def validate(self,data):
        if len(data['periods'])>20:raise serializers.ValidationError('Use at most 20 reporting periods per requirement.')
        periods=[(p['academic_year'],p['semester']) for p in data['periods']]
        if len(set(periods))!=len(periods):raise serializers.ValidationError('Reporting periods must be unique within a requirement.')
        if len(set(data['codes']))!=len(data['codes']):raise serializers.ValidationError('Required record codes must be unique.')
        if data['dataset_kind'] and data['resource']!='datasets':raise serializers.ValidationError('A dataset kind can only filter academic datasets.')
        return data

class CollectionPlanInput(serializers.Serializer):
    rules=CollectionRuleInput(many=True,allow_empty=False)
    rationale=serializers.CharField(max_length=5000)
    def validate_rules(self,rules):
        if len(rules)>100:raise serializers.ValidationError('Use at most 100 collection requirements.')
        if len({r['key'] for r in rules})!=len(rules):raise serializers.ValidationError('Collection requirement keys must be unique.')
        study=self.context['study']
        standards={str(s['id']) for s in study.framework.catalog.get('standards',[])}
        from backend.apps.organizations.models import Program
        for rule in rules:
            if rule['standard_id'] and rule['standard_id'] not in standards:raise serializers.ValidationError('Choose a standard from this study framework.')
            if rule['program']:
                if not Program.objects.filter(pk=rule['program'],faculty_id=study.faculty_id).exists() or (study.program_id and study.program_id!=rule['program']):
                    raise serializers.ValidationError('Collection requirements must stay within the study faculty and program.')
                rule['program']=str(rule['program'])
        return rules

def latest_plan(study):
    return study.collection_plans.select_related('created_by','confirmation__created_by').order_by('-number').first()

def plan_payload(study,plan=None):
    plan=plan or latest_plan(study)
    if not plan:return {'configured':False,'required':study.collection_plan_required,'number':0,'rules':[],'confirmed':False,'rationale':''}
    confirmation=getattr(plan,'confirmation',None)
    return {'id':str(plan.pk),'configured':True,'required':study.collection_plan_required,'number':plan.number,'rules':plan.rules,'rationale':plan.rationale,'created_by':str(plan.created_by_id),'created_at':plan.created_at.isoformat(),'confirmed':confirmation is not None,'confirmed_by':str(confirmation.created_by_id) if confirmation else None,'confirmed_at':confirmation.created_at.isoformat() if confirmation else None,'confirmation_comment':confirmation.comment if confirmation else ''}

def valid_reviewed_record(resource,row):
    """Validate the pinned projection itself; newer source drafts do not invalidate it."""
    if row.approved_revision!=row.revision or not row.approved_by_id:return False
    try:
        if resource=='datasets':validate_dataset_sources(row)
        elif resource=='evidence':
            if not row.current_version_id:return False
            validate_dataset_sources(SimpleNamespace(study=row.study,payload={'evidence_versions':[str(row.current_version_id)]}))
        elif resource=='courses':
            from backend.models.course_data import FullCourseData
            from backend.generators.common import enforce_valid
            enforce_valid(FullCourseData.model_validate(row.payload),document_key='course-spec')
            ids=list({ref['version_id'] for group in row.payload.get('_supporting_evidence',{}).values() for ref in group})
            validate_dataset_sources(SimpleNamespace(study=row.study,payload={'evidence_versions':ids}))
        elif resource=='actions' and row.status=='completed' and not row.impact_reviewed_by_id:return False
        return True
    except (serializers.ValidationError,ValueError,OSError,HTTPException):return False

def collection_readiness(study):
    plan=latest_plan(study)
    state=plan_payload(study,plan)
    results=[]
    if plan:
        links={str(link.target_id):link for link in study.record_links.filter(active=True).select_related('source')}
        from .models import RecordWorkspace
        workspaces={str(w.pk):w for w in RecordWorkspace.objects.filter(pk__in={link.source.payload['workspace'] for link in links.values()})}
        by_resource={key:list(model.objects.filter(study=study)) for key,model in resources().items()}
        valid={}
        for rule in plan.rules:
            for period in rule['periods']:
                matched=[];unreviewed=[]
                for row in by_resource[rule['resource']]:
                    if rule['dataset_kind'] and getattr(row,'kind','')!=rule['dataset_kind']:continue
                    code=getattr(row,'course_code',getattr(row,'code',''))
                    if rule['codes'] and code not in rule['codes']:continue
                    link=links.get(str(row.pk))
                    if link:
                        # Only selected immutable metadata establishes the source scope.
                        source=link.source.payload
                        workspace_id=source.get('workspace')
                        workspace=workspaces.get(str(workspace_id))
                        if not workspace:continue
                        year,semester,program=workspace.academic_year,workspace.semester,workspace.program_id
                    else:
                        info=getattr(row,'payload',{}).get('course_info',{}) if rule['resource']=='courses' else {}
                        year=info.get('academic_year') or getattr(row,'period','') or getattr(row,'coverage_period','')
                        semester=str(info.get('semester','year')).lower();program=study.program_id
                    from .course_workflow import normalize_period
                    if normalize_period(year)!=normalize_period(period['academic_year']) or (period['semester']!='any' and semester!=period['semester']):continue
                    if rule['program'] and str(program)!=rule['program']:continue
                    key=(rule['resource'],row.pk,rule.get('course_stage','specification'))
                    if key not in valid:
                        reviewed=valid_reviewed_record(rule['resource'],row)
                        if rule['resource']=='courses' and rule.get('course_stage')=='complete_file':
                            provenance=row.payload.get('_workflow_provenance',{})
                            reviewed=reviewed and provenance.get('stage')=='complete_file' and bool(provenance.get('decision_id'))
                        valid[key]=reviewed
                    (matched if valid[key] else unreviewed).append({'id':str(row.pk),'code':code})
                missing_codes=sorted(set(rule['codes'])-{r['code'] for r in matched})
                count=len(matched);missing_count=max(0,rule['minimum']-count)
                results.append({'key':rule['key'],'title':rule['title'],'resource':rule['resource'],'dataset_kind':rule['dataset_kind'],'course_stage':rule.get('course_stage','specification'),'standard_id':rule['standard_id'],'program':rule['program'],'period':period,'minimum':rule['minimum'],'matched_count':count,'missing_count':missing_count,'missing_codes':missing_codes,'unreviewed_ids':[r['id'] for r in unreviewed],'ready':not missing_count and not missing_codes})
    required=state['required'] or state['configured']
    state.update(results=results,ready=(not required or (state['confirmed'] and bool(results) and all(r['ready'] for r in results))))
    return state
