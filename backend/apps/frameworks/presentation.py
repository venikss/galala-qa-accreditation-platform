"""Human-readable labels, separate from immutable filenames and version hashes."""
import re
import unicodedata

TEMPLATE_NAMES = {
    'course-spec': 'Course Specification',
    'course-report': 'Course Report',
    'faculty-self-study': 'Faculty Self-Study',
    'institutional-self-study-full':'Faculty Self-Study — All Institutional Standards',
    'institutional-review-full':'Institutional Accreditation Review — Full Scope',
    'program-review': 'Program Accreditation Review (2022 Revision)',
    'institutional-review': 'Institutional Accreditation Review',
}

TEMPLATE_NAMES.update({'qualification-cs': 'Full Qualification Description — Computer Science', 'qualification-ce': 'Full Qualification Description — Computer Engineering', 'qualification-bdi': 'Full Qualification Description — Biomedical Informatics', 'qualification-ais': 'Full Qualification Description — Artificial Intelligence Science', 'qualification-aie': 'Full Qualification Description — Artificial Intelligence Engineering', 'qualification-se': 'Full Qualification Description — Software Engineering (ASU)', 'qualification-git': 'Full Qualification Description — Graphic Information Technology (ASU)'})
TEMPLATE_NAMES.update({'program-specification-bdi': 'Program Specification — Biomedical Informatics (2025 form)', 'program-specification-ce': 'Program Specification — Computer Engineering (2025 form)', 'program-specification-aie': 'Program Specification — Artificial Intelligence Engineering (2025 form)'})

KEY_ALIASES = {
    'course-specification': 'course-spec',
    'institutional-self-study': 'faculty-self-study',
}

SOURCE_NAMES = {
    unicodedata.normalize('NFC', filename): TEMPLATE_NAMES[key]
    for filename, key in (
        ('CourseSpec_Template_jinja.docx', 'course-spec'),
        ('CourseSpec_Template.docx', 'course-spec'),
        ('CourseReport_Template_jinja.docx', 'course-report'),
        ('CourseReport_Template.docx', 'course-report'),
        ('نموذج الدراسة الذاتية للكلية.docx', 'faculty-self-study'),
        ('نموذج مراجعة اعتماد برامجى معدل 2022.docx', 'program-review'),
        ('نموذج مراجعة اعتماد مؤسسى المعدل.docx', 'institutional-review'),
    )
}


def template_display_name(key, original_name):
    if key.endswith('-derived'):
        return template_display_name(key.removesuffix('-derived'), original_name) + ' — Working Copy'
    canonical = KEY_ALIASES.get(key, key)
    if canonical in TEMPLATE_NAMES:
        return TEMPLATE_NAMES[canonical]
    filename = unicodedata.normalize('NFC', str(original_name).replace('\\', '/').rsplit('/', 1)[-1])
    if filename in SOURCE_NAMES:
        return SOURCE_NAMES[filename]
    name = re.sub(r'\.(?:docx?|dotx|pdf)$', '', filename, flags=re.IGNORECASE)
    name = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', name)
    name = re.sub(r'[_-]+', ' ', name)
    name = re.sub(r'\b(?:jinja|template)\b', '', name, flags=re.IGNORECASE)
    return ' '.join(word.capitalize() if word.islower() else word for word in name.split()) or 'Document Template'
