from backend.apps.records.scopes import owner_filter,scope_of
"""Validated study datasets and an explicit, versioned attainment method.

The calculation is a weighted percentage of assessment observations. It never
claims unique-student PLO attainment or infers learning outcomes from grades.
"""
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, model_validator
from rest_framework import serializers
from backend.apps.academics.models import CourseRecord
from typing import Literal

class CurriculumCourse(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    code:str=Field(min_length=1,max_length=40)
    title:str=Field(min_length=1,max_length=300)
    course_type:str=Field(min_length=1,max_length=100)
    credit_hours:Decimal=Field(gt=0,le=100)
    prerequisites:str=Field(default='',max_length=500)
    outcomes:list[str]=Field(default_factory=list,max_length=200)

class ProgramComponent(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    category:str=Field(min_length=1,max_length=150)
    courses:int=Field(ge=0,le=1000)
    credit_hours:Decimal=Field(ge=0,le=1000)

class QualificationAlignment(BaseModel):
    model_config=ConfigDict(extra='forbid')
    outcome_code:str=Field(min_length=1,max_length=60)
    knowledge:bool=False
    intellectual:bool=False
    professional:bool=False
    responsibility:bool=False
    communication:bool=False
    information_technology:bool=False

class Data(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    source: str = Field(min_length=1, max_length=5000)
    evidence_versions: list[UUID] = Field(default_factory=list, max_length=30)

class ProfileData(Data):
    mission: str = Field(min_length=1)
    vision: str = ''
    establishment: str = ''
    academic_units: str = ''
    governance: str = ''

class TeamData(Data):
    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    affiliation: str = ''
    responsibilities: str = Field(min_length=1)

class StudentData(Data):
    cohort: str = Field(min_length=1)
    admitted: int = Field(ge=0)
    enrolled: int = Field(ge=0)
    progressed: int = Field(ge=0)
    completed: int = Field(ge=0)
    withdrew: int = Field(ge=0)
    surveyed_graduates: int = Field(ge=0)
    employed: int = Field(ge=0)
    boundary_definition: str = Field(min_length=1)
    @model_validator(mode='after')
    def counts(self):
        if self.progressed > self.enrolled or self.withdrew > self.enrolled:
            raise ValueError('Progression and withdrawal cannot individually exceed enrolled students.')
        if self.employed > self.surveyed_graduates:
            raise ValueError('Employed graduates cannot exceed surveyed graduates.')
        return self

class StaffData(Data):
    staff_code: str = Field(min_length=1)
    qualification: str = Field(min_length=1)
    appointment: str = Field(min_length=1)
    teaching_load_hours: Decimal = Field(ge=0, le=10000)
    development_hours: Decimal = Field(ge=0, le=10000)

class ResourceData(Data):
    category: str = Field(min_length=1)
    facility: str = Field(min_length=1)
    capacity: int = Field(ge=0)
    budget: Decimal = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    safety_review: str = Field(min_length=1)

class Outcome(BaseModel):
    model_config = ConfigDict(extra='forbid')
    code: str = Field(min_length=1, max_length=60)
    text: str = Field(min_length=1)

class ProgramSpecification(Data):
    effective_from:str=''
    effective_until:str=''
    mission: str = Field(min_length=1)
    degree: str = Field(min_length=1)
    duration_years: Decimal = Field(gt=0, le=15)
    credit_hours: Decimal = Field(gt=0, le=1000)
    academic_reference: str = Field(min_length=1)
    plos: list[Outcome] = Field(min_length=1, max_length=200)
    layout_source:Literal['program-specification-bdi','program-specification-ce','program-specification-aie']='program-specification-bdi'
    aims:str=Field(default='',max_length=15000)
    departments:str=Field(default='',max_length=3000)
    coordinator:str=Field(default='',max_length=300)
    tracks:str=Field(default='',max_length=3000)
    partnerships:str=Field(default='',max_length=3000)
    approval_date:str=Field(default='',max_length=100)
    approving_council:str=Field(default='',max_length=1000)
    teaching_methods:str=Field(default='',max_length=15000)
    assessment_methods:str=Field(default='',max_length=15000)
    components:list[ProgramComponent]=Field(default_factory=list,max_length=100)
    curriculum:list[CurriculumCourse]=Field(default_factory=list,max_length=500)
    @model_validator(mode='after')
    def unique_outcomes(self):
        if len({x.code for x in self.plos}) != len(self.plos):
            raise ValueError('PLO codes must be unique.')
        validate_curriculum(self.curriculum,self.plos)
        if self.components and sum(c.credit_hours for c in self.components)!=self.credit_hours:raise ValueError('Program component credit hours must equal the program total. Use non-overlapping categories.')
        if self.curriculum and sum(c.credit_hours for c in self.curriculum)!=self.credit_hours:raise ValueError('Curriculum credit hours must equal the program total. List only the courses required for one study plan.')
        return self

def validate_curriculum(courses,outcomes):
    codes={o.code for o in outcomes}
    if len({c.code for c in courses})!=len(courses):raise ValueError('Curriculum course codes must be unique.')
    if any(not set(c.outcomes)<=codes for c in courses):raise ValueError('Curriculum mappings must reference declared program outcomes.')

class QualificationDescription(Data):
    layout_source:Literal['qualification-cs','qualification-ce','qualification-bdi','qualification-ais','qualification-aie','qualification-se','qualification-git']
    qualification_name_ar:str=Field(min_length=1,max_length=300)
    qualification_name_en:str=Field(min_length=1,max_length=300)
    awarding_body:str=Field(min_length=1,max_length=300)
    academic_reference:str=Field(min_length=1,max_length=15000)
    council_date:str=Field(default='',max_length=100)
    council_reference:str=Field(default='',max_length=3000)
    plos:list[Outcome]=Field(min_length=1,max_length=200)
    curriculum:list[CurriculumCourse]=Field(min_length=1,max_length=500)
    nqf_alignment:list[QualificationAlignment]=Field(default_factory=list,max_length=200)
    nqf_required:bool=True
    nqf_exemption_reason:str=Field(default='',max_length=3000)
    @model_validator(mode='after')
    def consistent(self):
        if not self.nqf_required and not self.nqf_exemption_reason.strip():raise ValueError('Explain why the NQF matrix is not required under the adopted academic standards.')
        if len({p.code for p in self.plos})!=len(self.plos):raise ValueError('PLO codes must be unique.')
        validate_curriculum(self.curriculum,self.plos)
        codes={p.code for p in self.plos}
        if any(a.outcome_code not in codes for a in self.nqf_alignment):raise ValueError('NQF alignment must reference declared program outcomes.')
        if len({a.outcome_code for a in self.nqf_alignment})!=len(self.nqf_alignment):raise ValueError('NQF outcome rows must be unique.')
        return self

class ProgramReport(Data):
    report_language:Literal['en','ar']='en'
    coordinator:str=Field(default='',max_length=300)
    approval_date:str=Field(default='',max_length=100)
    approving_council:str=Field(default='',max_length=1000)
    delivery_review:str=Field(default='',max_length=15000)
    assessment_review:str=Field(default='',max_length=15000)
    curriculum_review:str=Field(default='',max_length=15000)
    stakeholder_review:str=Field(default='',max_length=15000)
    previous_actions_review:str=Field(default='',max_length=15000)
    recommendations:str=Field(default='',max_length=15000)
    analysis: str = Field(min_length=1)
    strengths: str = Field(min_length=1)
    weaknesses: str = Field(min_length=1)
    follow_up: str = Field(min_length=1)

class MappingData(Data):
    course_id: UUID
    course_revision: int = Field(ge=1)
    clo_code: str = Field(min_length=1)
    plo_code: str = Field(min_length=1)
    weight: Decimal = Field(gt=0, le=1)

class AttainmentData(Data):
    course_id: UUID
    course_revision: int = Field(ge=1)
    clo_code: str = Field(min_length=1)
    cohort: str = Field(min_length=1)
    assessment_code: str = Field(min_length=1)
    method_version: str = Field(min_length=1)
    criterion: str = Field(min_length=1)
    threshold_percent: Decimal = Field(ge=0, le=100)
    target_percent: Decimal = Field(ge=0, le=100)
    assessed: int = Field(gt=0)
    achieved: int = Field(ge=0)
    @model_validator(mode='after')
    def counts(self):
        if self.achieved > self.assessed:
            raise ValueError('Achieved count cannot exceed assessed count.')
        return self

SCHEMAS = {'profile':ProfileData, 'team':TeamData, 'students':StudentData,
    'staff':StaffData, 'resources':ResourceData, 'program_specification':ProgramSpecification,
    'program_report':ProgramReport,'qualification_description':QualificationDescription, 'curriculum_mapping':MappingData, 'attainment':AttainmentData}


def validate_dataset(kind, payload, study, instance=None):
    from pydantic import ValidationError
    from backend.apps.evidence.models import EvidenceVersion
    if kind not in SCHEMAS:
        raise serializers.ValidationError('Unsupported dataset kind.')
    try:
        data = SCHEMAS[kind].model_validate(payload).model_dump(mode='json')
    except ValidationError as exc:
        errors={}
        for error in exc.errors(include_url=False,include_input=False,include_context=False)[:30]:
            field='.'.join(str(part) for part in error['loc']) or 'non_field_errors'
            kind=error['type'];message=error['msg'].removeprefix('Value error, ')
            if kind=='missing':message='This field is required.'
            elif kind=='extra_forbidden':message='This field is not allowed.'
            elif kind in ('literal_error','enum'):message='Choose a valid value.'
            elif kind in ('int_parsing','int_type','int_from_float'):message='A valid integer is required.'
            elif kind in ('decimal_parsing','decimal_type','float_parsing','float_type'):message='A valid number is required.'
            errors.setdefault(field,[]).append(message)
        raise serializers.ValidationError(errors) from exc
    except (TypeError,ValueError) as exc:
        raise serializers.ValidationError('Enter a valid dataset object.') from exc
    ids = data.get('evidence_versions', [])
    if len(set(ids)) != len(ids) or EvidenceVersion.objects.filter(pk__in=ids, **owner_filter(study,'evidence__')).count() != len(ids):
        raise serializers.ValidationError('Source evidence must belong to this study and contain no duplicates.')
    if kind in ('program_specification','program_report','qualification_description','curriculum_mapping','attainment') and not study.program_id:
        raise serializers.ValidationError('Program academic datasets require a program study.')
    if 'course_id' in data:
        course = CourseRecord.objects.filter(pk=data['course_id'], **owner_filter(study)).first()
        if course is None or course.revision != data['course_revision']:
            raise serializers.ValidationError('Select an available course and its current revision.')
        codes = {row.get('clo_code') for row in course.payload.get('clos', []) if row.get('clo_text','').strip()}
        if data['clo_code'] not in codes:
            raise serializers.ValidationError('The CLO must be defined in the selected course revision.')
    # Prevent alternative codes from double-counting a natural observation.
    identities = {'students':('cohort',), 'staff':('staff_code',),
        'curriculum_mapping':('course_id','clo_code','plo_code'),
        'attainment':('course_id','clo_code','cohort','assessment_code','method_version')}
    if kind in identities:
        # Period is checked by the serializer after merging a PATCH.
        data['_identity_fields'] = list(identities[kind])
    return data


def academic_summary(study):
    rows = list(study.datasets.all())
    current_courses = {str(c.id):c.revision for c in study.courses.all()}
    approved = []
    invalid_sources = []
    for row in rows:
        if row.approved_revision != row.revision or not row.approved_by_id: continue
        try: validate_dataset_sources(row)
        except serializers.ValidationError: invalid_sources.append(str(row.id)); continue
        approved.append(row)
    specs = [r for r in approved if r.kind == 'program_specification']
    plos = {x['code'] for r in specs for x in r.payload['plos']}
    mappings = [r for r in approved if r.kind == 'curriculum_mapping' and current_courses.get(r.payload['course_id']) == r.payload['course_revision'] and r.payload['plo_code'] in plos]
    observations = [r for r in approved if r.kind == 'attainment' and current_courses.get(r.payload['course_id']) == r.payload['course_revision']]
    # Keep periods, cohorts and approved criterion versions separate.
    groups = {}
    for row in observations:
        d = row.payload
        for mapping in mappings:
            m = mapping.payload
            if (m['course_id'],m['clo_code'],mapping.period) != (d['course_id'],d['clo_code'],row.period): continue
            key = (m['plo_code'], row.period, d['cohort'], d['method_version'], d['threshold_percent'], d['target_percent'])
            g = groups.setdefault(key, {'achieved':Decimal(0),'assessed':Decimal(0),'observations':0})
            weight = Decimal(m['weight'])
            g['achieved'] += Decimal(d['achieved']) * weight
            g['assessed'] += Decimal(d['assessed']) * weight
            g['observations'] += 1
    results = []
    for (plo, period, cohort, method, threshold, target), value in sorted(groups.items()):
        percent = value['achieved'] / value['assessed'] * 100
        results.append({'plo_code':plo,'period':period,'cohort':cohort,'method_version':method,
            'threshold_percent':threshold,'target_percent':target,'weighted_assessed':str(value['assessed']),
            'weighted_achieved':str(value['achieved']),'percentage':str(percent.quantize(Decimal('.01'))),
            'meets_target':percent >= Decimal(target),'observation_count':value['observations']})
    mapped = {m.payload['plo_code'] for m in mappings}
    stale = [str(r.id) for r in approved if 'course_id' in r.payload and current_courses.get(r.payload['course_id']) != r.payload['course_revision']]
    return {'algorithm_version':'assessment-observations-weighted/v1',
        'interpretation':'Weighted assessment observations, not a count of unique students. Planned mappings alone are not evidence of attainment.',
        'results':results,'unmapped_plos':sorted(plos-mapped),'stale_course_datasets':stale,'invalid_source_datasets':invalid_sources,
        'unapproved_dataset_count':len(rows)-len(approved),
        'approved_observation_count':len(observations),'registered_plo_count':len(plos)}


def validate_dataset_sources(dataset):
    import hashlib
    from django.utils import timezone
    from backend.apps.evidence.models import EvidenceVersion
    for key in dataset.payload.get('evidence_versions',[]):
        version = EvidenceVersion.objects.filter(pk=key,**owner_filter(scope_of(dataset),'evidence__')).select_related('evidence').first()
        if version is None or version.scan_status != 'accepted' or (version.evidence.valid_from and version.evidence.valid_from > timezone.localdate()) or (version.evidence.valid_until and version.evidence.valid_until < timezone.localdate()):
            raise serializers.ValidationError('A dataset source is missing, expired or has not passed scanning.')
        try:
            digest = hashlib.sha256()
            with version.file.open('rb') as stream:
                for chunk in iter(lambda:stream.read(65536),b''): digest.update(chunk)
            if digest.hexdigest() != version.sha256: raise OSError('Digest mismatch')
        except (OSError,ValueError) as exc:
            raise serializers.ValidationError('A dataset source failed its storage integrity check.') from exc

class CatalogEntry(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    code:str=Field(min_length=1,max_length=40)
    title:str=Field(min_length=1,max_length=300)
    credit_theoretical:str=''
    credit_practical:str=''
    credit_other:str=''
    department:str=''
    level:str=''
    semester:str=''
    course_type:str=''
    prerequisites:str=''

class CourseCatalog(Data):
    edition:str=Field(min_length=1,max_length=100)
    effective_from:str=''
    effective_until:str=''
    courses:list[CatalogEntry]=Field(min_length=1,max_length=1000)
    @model_validator(mode='after')
    def unique_codes(self):
        if len({x.code for x in self.courses})!=len(self.courses):raise ValueError('Catalog course codes must be unique.')
        return self

class CoursePolicy(Data):
    edition:str=Field(min_length=1,max_length=100)
    effective_from:str=''
    effective_until:str=''
    profile:Literal['legacy','flexible']='flexible'
    week_count:int=Field(default=15,ge=1,le=52)
    credit_maximum:Decimal=Field(default=Decimal('4'),gt=0,le=100,allow_inf_nan=False)
    fractional_credits:bool=False
    max_weekly_hours:Decimal=Field(default=Decimal('40'),gt=0,le=168,allow_inf_nan=False)
    cognitive_levels:list[str]=Field(default_factory=list,max_length=30)
    required_examination_categories:list[str]=Field(default_factory=lambda:['midterm','final_written','final_practical','final_oral','practical','oral'],max_length=30)
    required_evidence:list[str]=Field(default_factory=list,max_length=50)
    assessment_groups:list[dict]=Field(default_factory=list,max_length=30)
    reference:str=Field(min_length=1)
    @model_validator(mode='after')
    def groups(self):
        from decimal import InvalidOperation
        try:
            categories=[str(x['category']).strip() for x in self.assessment_groups]
            if not all(categories) or len(set(categories))!=len(categories):raise ValueError('Assessment group categories must be present and unique.')
            weights=[Decimal(str(x['percentage'])) for x in self.assessment_groups]
            if any(not w.is_finite() or w<0 or w>100 for w in weights) or weights and sum(weights)!=100:raise ValueError('Assessment group weights must total 100 and each be between 0 and 100.')
        except (KeyError,InvalidOperation,TypeError) as exc:raise ValueError('Each assessment group requires category and numeric percentage.') from exc
        return self

SCHEMAS.update({'course_catalog':CourseCatalog,'course_policy':CoursePolicy})
