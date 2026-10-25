# Galala University Course File System
## Complete Web App Project Specification

---

## Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| Frontend | **React 18 + Vite + Tailwind CSS** | Fast dev, great Cursor support |
| Backend | **Python FastAPI** | Best docx generation ecosystem |
| Doc Generation | **python-docx** (template filling) + **zipfile/lxml** (raw OOXML) | Proven approach |
| Image Handling | **Pillow** | Convert any logo to JPEG |
| Deployment | **Railway** (single service) | FastAPI serves React static build |
| State | **React Context + useReducer** | All form data in one state tree |
| i18n | **react-i18next** | English + Arabic with RTL support |

---

## Architecture: Single Service

FastAPI serves everything: the API endpoints AND the built React frontend as static files. One Railway service, one deploy.

```python
# In production, FastAPI serves the React build:
app.mount("/", StaticFiles(directory="frontend/dist", html=True))

# API routes take precedence:
@app.post("/api/generate/all")
```

**Build process on Railway:**
1. Install Python deps
2. Install Node deps + build React (`cd frontend && npm ci && npm run build`)
3. Start uvicorn

---

## Monorepo Structure

```
galala-coursespec/
├── README.md
├── .gitignore
├── railway.toml
├── Procfile                              # web: uvicorn backend.main:app --host 0.0.0.0 --port $PORT
├── requirements.txt
├── build.sh                              # Railway build: pip install + npm build + convert logo
│
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── index.html
│   ├── public/
│   │   └── GREEN.png                     # Galala University logo (5504x2710, 300dpi)
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── index.css                     # Tailwind base + RTL styles
│       │
│       ├── i18n/
│       │   ├── index.js                  # i18next config
│       │   ├── en.json                   # English translations
│       │   └── ar.json                   # Arabic translations
│       │
│       ├── context/
│       │   └── CourseDataContext.jsx      # Global state for all form data
│       │
│       ├── components/
│       │   ├── Layout.jsx                # Sidebar + main content + lang toggle
│       │   ├── Sidebar.jsx               # Navigation between sections
│       │   ├── FormField.jsx             # Reusable input (supports RTL)
│       │   ├── FormTable.jsx             # Reusable editable table
│       │   ├── CheckboxGrid.jsx          # For matrix pages (checkmark grids)
│       │   ├── GeneratePanel.jsx         # Document generation controls
│       │   ├── ProgressIndicator.jsx     # Completion % per section
│       │   └── LanguageToggle.jsx        # EN/AR switch
│       │
│       ├── pages/
│       │   ├── CourseInfo.jsx            # Sheet 1
│       │   ├── CLOs.jsx                  # Sheet 2
│       │   ├── Schedule.jsx              # Sheet 4
│       │   ├── Assessment.jsx            # Sheet 5
│       │   ├── Resources.jsx             # Sheet 6
│       │   ├── CourseMatrix.jsx          # Sheet 7
│       │   ├── TeachingMatrix.jsx        # Sheet 8
│       │   ├── AssessmentMatrix.jsx      # Sheet 9
│       │   ├── BlueprintWritten.jsx      # Sheet 10
│       │   ├── CourseReport.jsx          # Sheet 3
│       │   └── Generate.jsx             # Generate & download
│       │
│       └── utils/
│           ├── api.js                    # Axios calls to /api/*
│           ├── validation.js             # Field validation
│           └── constants.js              # ILO labels, methods, etc.
│
└── backend/
    ├── __init__.py
    ├── main.py                           # FastAPI app
    │
    ├── models/
    │   ├── __init__.py
    │   └── course_data.py                # Pydantic models
    │
    ├── generators/
    │   ├── __init__.py
    │   ├── course_spec.py                # Doc 1 (template-based)
    │   ├── course_matrix.py              # Doc 2 (raw OOXML)
    │   ├── teaching_matrix.py            # Doc 3 (raw OOXML)
    │   ├── assessment_matrix.py          # Doc 4 (raw OOXML)
    │   ├── course_report.py              # Doc 5 (template-based)
    │   ├── blueprint_written.py          # Doc 6 (raw OOXML)
    │   ├── ooxml_helpers.py              # Shared XML builders
    │   └── template_filler.py            # Find-and-replace logic
    │
    ├── templates/
    │   ├── CourseSpec_Template.docx       # Jinja2 placeholder template (provided)
    │   └── CourseReport_Template.docx     # Jinja2 placeholder template (provided)
    │
    └── assets/
        └── galala_logo.jpeg              # Auto-converted from GREEN.png at build time
```

---

## Data Model (Pydantic + React State Shape)

```python
from pydantic import BaseModel
from typing import Optional

class CourseInfo(BaseModel):
    course_name: str = ""
    course_code: str = ""
    department: str = ""
    faculty: str = ""
    university: str = "Galala University"
    academic_program: str = ""
    semester: str = ""
    academic_year: str = ""
    course_type: str = ""
    academic_level: str = ""
    coordinator_name: str = ""
    approval_date: str = ""
    approval_attachment: str = ""
    credit_theoretical: str = ""
    credit_practical: str = ""
    credit_other: str = ""
    credit_total: str = ""
    course_overview: str = ""

class CLO(BaseModel):
    po_code: str = ""
    po_text: str = ""
    clo_code: str = ""
    clo_text: str = ""

class WeekTopic(BaseModel):
    week: int
    topic: str = ""
    total_weekly_hours: str = ""
    theoretical_hours: str = ""
    training_hours: str = ""
    self_learning_hours: str = ""
    other_hours: str = ""

class AssessmentMethod(BaseModel):
    key: str
    label: str
    timing: str = ""
    marks: str = ""
    percentage: str = ""

class Resources(BaseModel):
    main_reference: str = ""
    other_references: str = ""
    electronic_sources: str = ""
    learning_platform: str = ""
    other_resources: str = ""
    devices: str = ""
    supplies: str = ""
    electronic_programs: str = ""
    skill_labs: str = ""
    virtual_labs: str = ""
    other_facilities: str = ""

class CourseMatrixRow(BaseModel):
    week: int
    topic: str = ""
    ilos: dict[str, bool] = {}

class TeachingMatrixEntry(BaseModel):
    topic_index: int
    ilo_code: str = ""
    methods: dict[str, bool] = {}

class AssessmentMatrixEntry(BaseModel):
    topic_index: int
    ilo_text: str = ""
    values: dict[str, str] = {}

class BlueprintEntry(BaseModel):
    topic_index: int
    ilo_text: str = ""
    num_lectures: str = ""
    mark_m: str = ""
    mark_q: str = ""
    mark_f: str = ""
    question_types: dict[str, str] = {}

class InstructorInfo(BaseModel):
    name: str = ""
    specialty: str = ""
    degree: str = ""
    department: str = ""

class TeachingHours(BaseModel):
    theoretical: str = ""
    training: str = ""
    field: str = ""
    self_learning: str = ""
    other: str = ""
    weeks: str = ""

class ReportAssessment(BaseModel):
    method_name: str
    date: str = ""
    marks: str = ""
    questions: str = ""
    clos: str = ""

class DevPlanRow(BaseModel):
    points: str = ""
    actions: str = ""
    methods: str = ""
    notes: str = ""

class CourseReport(BaseModel):
    ta_part_time: str = ""
    ta_full_time: str = ""
    staff_part_time: str = ""
    staff_full_time: str = ""
    instructors: list[InstructorInfo] = [InstructorInfo() for _ in range(4)]
    teaching_hours: TeachingHours = TeachingHours()
    teaching_notes: str = ""
    teaching_hours_notes: str = ""
    assessments: list[ReportAssessment] = []
    assessment_comment: str = ""
    students_started: str = ""
    students_completed: str = ""
    students_absent: str = ""
    students_passed: str = ""
    pct_success: str = ""
    students_failed: str = ""
    pct_failure: str = ""
    grade_counts: dict[str, str] = {}
    grade_pcts: dict[str, str] = {}
    student_results_comment: str = ""
    feedback_means: str = ""
    feedback_timing: str = ""
    feedback_count: str = ""
    feedback_percentage: str = ""
    satisfaction_points: str = ""
    dissatisfaction_points: str = ""
    instructors_reflection: str = ""
    course_enhancement: str = ""
    dev_plan: list[DevPlanRow] = [DevPlanRow() for _ in range(4)]

class FullCourseData(BaseModel):
    course_info: CourseInfo = CourseInfo()
    clos: list[CLO] = [CLO() for _ in range(13)]
    schedule: list[WeekTopic] = [WeekTopic(week=i+1) for i in range(15)]
    assessments: list[AssessmentMethod] = []
    resources: Resources = Resources()
    course_matrix: list[CourseMatrixRow] = []
    teaching_matrix: list[TeachingMatrixEntry] = []
    assessment_matrix: list[AssessmentMatrixEntry] = []
    blueprint_written: list[BlueprintEntry] = []
    course_report: CourseReport = CourseReport()
```

---

## API Endpoints

```
POST /api/generate/all                -> ZIP of all 6 documents
POST /api/generate/course-spec        -> .docx
POST /api/generate/course-matrix      -> .docx
POST /api/generate/teaching-matrix    -> .docx
POST /api/generate/assessment-matrix  -> .docx
POST /api/generate/course-report      -> .docx
POST /api/generate/blueprint-written  -> .docx
POST /api/upload-logo                 -> Upload custom logo
POST /api/export-data                 -> Export form data as JSON
POST /api/import-data                 -> Import form data from JSON
GET  /api/health                      -> Health check
```

All generate endpoints accept `FullCourseData` JSON body, return `.docx` or `.zip`.

---

## Template Filling Strategy

**Use python-docx with find-and-replace.** Do NOT use docxtpl (it cannot be pip-installed in all environments and has quirks with merged cells).

```python
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import io, re

def fill_template(template_path: str, data: dict) -> bytes:
    """Replace all {{placeholder}} tags in a .docx with data values."""
    doc = Document(template_path)

    def replace_in_paragraph(paragraph):
        full_text = paragraph.text
        if "{{" not in full_text:
            return
        new_text = full_text
        for key, value in data.items():
            placeholder = "{{" + key + "}}"
            if placeholder in new_text:
                new_text = new_text.replace(placeholder, str(value) if value else "")
        if new_text != full_text:
            for run in paragraph.runs:
                run.text = ""
            if paragraph.runs:
                paragraph.runs[0].text = new_text
            else:
                paragraph.add_run(new_text)

    def replace_in_element(element):
        """Recursively search all paragraphs including those inside SDTs."""
        for p in element.findall('.//' + qn('w:p')):
            # Build full text from all w:t elements in this paragraph
            t_elements = p.findall('.//' + qn('w:t'))
            full_text = ''.join(t.text or '' for t in t_elements)
            if '{{' not in full_text:
                continue
            new_text = full_text
            for key, value in data.items():
                placeholder = '{{' + key + '}}'
                if placeholder in new_text:
                    new_text = new_text.replace(placeholder, str(value) if value else '')
            if new_text != full_text:
                # Clear all t elements and put text in the first one
                for i, t in enumerate(t_elements):
                    t.text = new_text if i == 0 else ''

    # Method 1: python-docx API for normal paragraphs and table cells
    for paragraph in doc.paragraphs:
        replace_in_paragraph(paragraph)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    replace_in_paragraph(paragraph)

    # Method 2: lxml for SDT elements (dropdowns, date pickers)
    # These are not exposed by python-docx
    replace_in_element(doc.element)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
```

**Important notes:**
- Merged cells in python-docx return the same cell for multiple indices. This is fine because find-and-replace operates on text content.
- SDT rows (Course Type dropdown, Academic Level dropdown, Approval Date picker) contain `<w:sdt><w:sdtContent>` elements. The `replace_in_element` fallback handles these via lxml.
- The template files provided (`CourseSpec_Template_jinja.docx` and `CourseReport_Template_jinja.docx`) already have `{{placeholder}}` text inserted in all data cells.

---

## Template Placeholder Mapping

### CourseSpec_Template.docx

**Table 0: Basic Information (13 rows)**

| Row | Placeholder(s) | Data Source |
|-----|----------------|-------------|
| 0 | `{{course_name}}` (merged cols 1-4) | course_info.course_name |
| 1 | `{{course_code}}` (merged cols 1-4) | course_info.course_code |
| 2 | `{{department}}` (merged cols 1-4) | course_info.department |
| 3 | Headers only (Theoretical/Practical/Other/Total) | - |
| 4 | `{{credit_theoretical}}` `{{credit_practical}}` `{{credit_other}}` `{{credit_total}}` | course_info.credit_* |
| 5 | `{{course_type}}` (inside SDT dropdown) | course_info.course_type |
| 6 | `{{academic_level}}` (inside SDT dropdown) | course_info.academic_level |
| 7 | `{{academic_program}}` (merged) | course_info.academic_program |
| 8 | `{{faculty}}` (merged) | course_info.faculty |
| 9 | `{{university}}` (merged) | course_info.university |
| 10 | `{{coordinator_name}}` (merged) | course_info.coordinator_name |
| 11 | `{{approval_date}}` (inside SDT date picker) | course_info.approval_date |
| 12 | `{{approval_attachment}}` (merged) | course_info.approval_attachment |

**Paragraph after section 2 heading:**
`{{course_overview}}` -> course_info.course_overview

**Table 1: CLOs (rows 2-14, 13 CLO slots)**

| Column | Placeholder pattern (N=1..13) |
|--------|-------------------------------|
| 0 | `{{clo_N_po_code}}` |
| 1 | `{{clo_N_po_text}}` |
| 2 | `{{clo_N_code}}` |
| 3 | `{{clo_N_text}}` |

Note: PO code columns (0-1) have vertical merges grouping CLOs by programme outcome. The template groups them in sets, but the fill code just replaces text in each cell regardless of merge structure.

**Table 2: Schedule (rows 2-16, weeks 1-15)**

| Column | Placeholder pattern (N=1..15) |
|--------|-------------------------------|
| 0 | Week number (pre-filled, don't touch) |
| 1 | `{{week_N_topic}}` |
| 2 | `{{week_N_total_hours}}` |
| 3 | `{{week_N_theoretical}}` |
| 4 | `{{week_N_training}}` |
| 5 | `{{week_N_self_learning}}` |
| 6 | `{{week_N_other}}` |

**Table 3: Assessment Methods (rows 1-8)**

| Row | Key | Placeholders |
|-----|-----|-------------|
| 1 | exam1 | `{{assess_exam1_timing}}` `{{assess_exam1_marks}}` `{{assess_exam1_pct}}` |
| 2 | exam2 | `{{assess_exam2_timing}}` `{{assess_exam2_marks}}` `{{assess_exam2_pct}}` |
| 3 | final_written | `{{assess_final_written_timing}}` `...marks` `...pct` |
| 4 | final_practical | `{{assess_final_practical_timing}}` `...marks` `...pct` |
| 5 | final_oral | `{{assess_final_oral_timing}}` `...marks` `...pct` |
| 6 | assignments | `{{assess_assignments_timing}}` `...marks` `...pct` |
| 7 | field_training | `{{assess_field_training_timing}}` `...marks` `...pct` |
| 8 | other | `{{assess_other_timing}}` `...marks` `...pct` |

**Table 4: Resources (data in col 2)**

| Row | Placeholder |
|-----|------------|
| 0 | `{{main_reference}}` |
| 1 | `{{other_references}}` |
| 2 | `{{electronic_sources}}` |
| 3 | `{{learning_platform}}` |
| 4 | `{{other_resources}}` |
| 5 | (empty separator row) |
| 6 | `{{devices}}` |
| 7 | `{{supplies}}` |
| 8 | `{{electronic_programs}}` |
| 9 | `{{skill_labs}}` |
| 10 | `{{virtual_labs}}` |
| 11 | `{{other_facilities}}` |

---

### CourseReport_Template.docx

**Table 0: Header row**
`{{academic_year}}` (col 1), `{{semester}}` (col 3)

**Table 1: Course Identity (12 rows, data in col 1)**

| Row | Placeholder |
|-----|------------|
| 0 | `{{course_name}}` |
| 1 | `{{course_code}}` |
| 2 | `{{department}}` |
| 3 | `{{credit_total}}` |
| 4 | `{{course_type}}` |
| 5 | `{{academic_level}}` |
| 6 | `{{academic_program}}` |
| 7 | `{{faculty}}` |
| 8 | `{{university}}` |
| 9 | `{{coordinator_name}}` |
| 10 | `{{approval_attachment}}` |
| 11 | `{{approval_date}}` |

**Table 2: Staff & Instructors (11 rows)**

| Location | Placeholders |
|----------|-------------|
| Row 3, cols 0-3 | `{{ta_part_time}}` `{{ta_full_time}}` `{{staff_part_time}}` `{{staff_full_time}}` |
| Row 6, cols 0-3 | `{{instr_1_name}}` `{{instr_1_specialty}}` `{{instr_1_degree}}` `{{instr_1_dept}}` |
| Row 7 | `{{instr_2_name}}` ... `{{instr_2_dept}}` |
| Row 8 | `{{instr_3_name}}` ... `{{instr_3_dept}}` |
| Row 9 | `{{instr_4_name}}` ... `{{instr_4_dept}}` |
| Row 10 (merged) | `{{teaching_notes}}` |

**Table 3: Teaching Hours (4 rows)**

| Location | Placeholder |
|----------|------------|
| Row 2, col 0 | `{{hours_other}}` |
| Row 2, col 1 | `{{hours_self_learning}}` |
| Row 2, col 2 | `{{hours_field}}` |
| Row 2, col 3 | `{{hours_training}}` |
| Row 2, col 4 | `{{hours_theoretical}}` |
| Row 2, col 5 | `{{hours_weeks}}` |
| Row 3 (merged) | `{{teaching_hours_notes}}` |

**Table 4: Assessment Report (rows 2-10)**

Keys in order: exam1, exam2, midterm, final_practical, final_oral, final_written, field_training, projects, other.
Each row cols 1-4: `{{ra_KEY_date}}` `{{ra_KEY_marks}}` `{{ra_KEY_questions}}` `{{ra_KEY_clos}}`

**Table 5: Student Results (14 rows)**

| Location | Placeholder |
|----------|------------|
| Row 1, col 4 (merged) | `{{students_started}}` |
| Row 2, col 4 (merged) | `{{students_completed}}` |
| Row 3, col 4 (merged) | `{{students_absent}}` |
| Row 4, col 4 (merged) | `{{students_passed}}` |
| Row 5/6, col 4 (merged) | `{{pct_success}}` |
| Row 8, cols 1-8 | `{{grade_aplus_count}}` through `{{grade_d_count}}` |
| Row 9, cols 1-8 | `{{grade_aplus_pct}}` through `{{grade_d_pct}}` |
| Row 11/12 | `{{students_failed}}` `{{pct_failure}}` |
| Row 13 (merged) | `{{student_results_comment}}` |

Grade key mapping: aplus, a, cplus, c, bplus, b, dplus, d

**Table 6: Student Feedback (7 rows, data in col 1)**
`{{feedback_means}}` `{{feedback_timing}}` `{{feedback_count}}`
`{{feedback_percentage}}` `{{satisfaction_points}}` `{{dissatisfaction_points}}`

**Standalone paragraphs:**
- Paragraph 27: `{{instructors_reflection}}`
- Paragraph 33: `{{course_enhancement}}`

**Table 7: Development Plan (rows 1-4, cols 1-4)**
`{{dev_N_points}}` `{{dev_N_actions}}` `{{dev_N_methods}}` `{{dev_N_notes}}` (N=1..4)

---

## Raw OOXML Generation (Docs 2, 3, 4, 6)

### Shared Package Structure

Every raw OOXML document is a ZIP containing:

```
[Content_Types].xml
_rels/.rels
word/
  document.xml
  styles.xml
  settings.xml
  _rels/document.xml.rels
  media/logo.jpeg
```

### Key ooxml_helpers.py Functions

```python
def create_content_types_xml(has_image=True) -> str
def create_rels_xml() -> str
def create_document_rels_xml(has_image=True) -> str
def create_settings_xml(landscape=True) -> str
def create_styles_xml() -> str
def create_logo_paragraph(width_emu=2313360, height_emu=1139760) -> str
def create_table_cell(text, width_dxa, bold=False, rotated=False,
                       vmerge=None, gridspan=None, shading=None,
                       font_name="Times New Roman", font_size=20) -> str
def create_table_row(cells, height_dxa=None) -> str
def build_docx_package(document_xml, styles_xml, settings_xml,
                        logo_bytes=None) -> bytes
```

### Page Setup Constants

```python
PAGE_W = 15840    # US Letter landscape width (DXA)
PAGE_H = 12240    # US Letter landscape height (DXA)
MARGIN_TB = 1800  # Top/bottom margins (DXA)
MARGIN_LR = 1440  # Left/right margins (DXA)
CONTENT_W = 12960 # = PAGE_W - 2*MARGIN_LR

LOGO_W_EMU = 2313360  # 64.26mm width in documents
LOGO_H_EMU = 1139760  # 31.66mm height (maintains 5504:2710 aspect ratio of GREEN.png)

# Source logo: GREEN.png, 5504x2710px, 300dpi, 32-bit
# Must be converted to JPEG before embedding in OOXML (see gotchas)
# Aspect ratio: 2.03:1
```

### Doc 2: Course Matrix

- **Columns:** 24 total (Week + Topic + 22 ILOs: a1-a7, b1-b5, c1-c6, d1-d4)
- **Header rows:** 3 (row 1: "Intended Learning Outcomes" spanning 22 cols; row 2: domain group names; row 3: individual ILO codes)
- **Data rows:** 15 (one per week)
- **ILO header text:** Rotated 90 degrees with `<w:textDirection w:val="btLr"/>`
- **Cell content:** Checkmark U+2713 where topic addresses ILO, empty otherwise
- **Title:** "Course Matrix: Course Content and ILO's"
- **Subtitle:** "(Course Name, Course Code, Semester/year)"

### Doc 3: Teaching Matrix

- **Columns:** 14 (Topic + ILOs + 12 teaching methods)
- **Header rows:** 2 (row 1: "Teaching & Learning Methods" spanning 12; row 2: method names)
- **Data rows:** 60 (15 topics x 4 ILO rows each)
- **Topic column:** Vertical merge spanning 4 rows per topic
- **Cell content:** Checkmarks for applicable methods
- **Footer lines:** Course Director, Head of Division, Head of Department, Date of Approval

### Doc 4: Assessment Matrix

- **Columns:** 15 (Topic + ILOs + 9 written exam types + 4 other types)
- **Header rows:** 2 (row 1: "Written exams" spanning 9 + individual spans; row 2: type names)
- **Data rows:** 24 (6 topics x 4 ILO rows)
- **Topic column:** Vertical merge spanning 4 rows
- **Cell content:** Mark values (numbers)
- **Column widths (DXA):** 826, 2113, 471, 472, 471, 474, 474, 474, 474, 570, 621, 1610, 1610, 1609, 1609
- **Footer lines:** Same as Doc 3

### Doc 6: Blueprint for Written Exams

- **Columns:** 15 (Topic, ILOs, No. of Lectures, M, Q, F, 9 question types)
- **Header rows:** 2 (row 1: "Marks" spanning M/Q/F; row 2: question type names)
- **Data rows:** 24 (6 topics x 4 ILO rows)
- **Font:** Times New Roman body, Cambria bold 14pt titles
- **Legend paragraph:** "M: Mid-term; Q: Quiz; F: Final"
- **Column widths (DXA):** 804, 752, 1016, 443, 402, 363, 924, 1032, 931, 990, 1112, 1067, 1059, 1278, 1417
- **Footer lines:** Same as Doc 3

---

## Constants (frontend/src/utils/constants.js)

```javascript
export const ILO_DOMAINS = {
  knowledge: { label: "Knowledge & Understanding", labelAr: "المعرفة والفهم", codes: ["a1","a2","a3","a4","a5","a6","a7"] },
  intellectual: { label: "Intellectual Skills", labelAr: "المهارات الذهنية", codes: ["b1","b2","b3","b4","b5"] },
  professional: { label: "Professional & Practical Skills", labelAr: "المهارات المهنية والعملية", codes: ["c1","c2","c3","c4","c5","c6"] },
  transferable: { label: "General & Transferable Skills", labelAr: "المهارات العامة والقابلة للنقل", codes: ["d1","d2","d3","d4"] }
};

export const ALL_ILO_CODES = [
  "a1","a2","a3","a4","a5","a6","a7",
  "b1","b2","b3","b4","b5",
  "c1","c2","c3","c4","c5","c6",
  "d1","d2","d3","d4"
];

export const TEACHING_METHODS = [
  "Traditional Lectures", "Blended", "e-learning",
  "Distance learning", "Practical training", "Clinical training",
  "", "", "", "", "", ""
];

export const WRITTEN_EXAM_TYPES = [
  "MCQ", "Short Essay Q", "Long Essay Q", "True & False",
  "Modified True & false", "Short answer Q", "Match", "Complete", "Problem solving"
];

export const ASSESSMENT_COLUMNS = [
  ...WRITTEN_EXAM_TYPES,
  "Practical / Clinical exam", "Oral exam",
  "Assignment / Project / Research", "Requirements (Practical/clinical)"
];

export const ASSESSMENT_METHODS = [
  { key: "exam1", label: "Exam 1 written (Semester work)" },
  { key: "exam2", label: "Exam 2 (Semester work)" },
  { key: "final_written", label: "Final Written Exam" },
  { key: "final_practical", label: "Final Practical/Clinical Exam" },
  { key: "final_oral", label: "Final Oral Exam" },
  { key: "assignments", label: "Assignments / Project / Portfolio / Logbook" },
  { key: "field_training", label: "Field training" },
  { key: "other", label: "Other (Mention)" }
];

export const REPORT_ASSESSMENT_METHODS = [
  { key: "exam1", label: "Exam (1) Semester work" },
  { key: "exam2", label: "Exam (2) Semester work" },
  { key: "midterm", label: "Midterm exam" },
  { key: "final_practical", label: "Final Practical Exam" },
  { key: "final_oral", label: "Final Oral Exam" },
  { key: "final_written", label: "Final written exam" },
  { key: "field_training", label: "Field training" },
  { key: "projects", label: "Projects / Assignments / Portfolio" },
  { key: "other", label: "Other" }
];

export const GRADES = ["A+", "A", "B+", "B", "C+", "C", "D+", "D"];
export const GRADE_KEYS = ["aplus", "a", "bplus", "b", "cplus", "c", "dplus", "d"];

// ── Dropdown Options ──

export const SEMESTERS = [
  { value: "fall", label: "Fall", labelAr: "خريف" },
  { value: "spring", label: "Spring", labelAr: "ربيع" },
  { value: "summer", label: "Summer", labelAr: "صيف" }
];

export const COURSE_TYPES = [
  { value: "compulsory", label: "Compulsory", labelAr: "إجباري" },
  { value: "elective", label: "Elective", labelAr: "اختياري" }
];

export const ACADEMIC_LEVELS = [
  { value: "level_1", label: "Level 1", labelAr: "المستوى الأول" },
  { value: "level_2", label: "Level 2", labelAr: "المستوى الثاني" },
  { value: "level_3", label: "Level 3", labelAr: "المستوى الثالث" },
  { value: "level_4", label: "Level 4", labelAr: "المستوى الرابع" },
  { value: "level_5", label: "Level 5", labelAr: "المستوى الخامس" },
  { value: "level_6", label: "Level 6", labelAr: "المستوى السادس" }
];

export const ACADEMIC_DEGREES = [
  { value: "professor", label: "Professor", labelAr: "أستاذ" },
  { value: "assoc_professor", label: "Associate Professor", labelAr: "أستاذ مشارك" },
  { value: "asst_professor", label: "Assistant Professor", labelAr: "أستاذ مساعد" },
  { value: "lecturer", label: "Lecturer", labelAr: "مدرس" },
  { value: "asst_lecturer", label: "Assistant Lecturer", labelAr: "مدرس مساعد" },
  { value: "ta", label: "Teaching Assistant", labelAr: "معيد" }
];

export const FEEDBACK_MEANS = [
  { value: "questionnaire", label: "Questionnaire", labelAr: "استبيان" },
  { value: "interview", label: "Interview", labelAr: "مقابلة" },
  { value: "focus_group", label: "Focus Group", labelAr: "مجموعة تركيز" },
  { value: "online_survey", label: "Online Survey", labelAr: "استطلاع إلكتروني" },
  { value: "other", label: "Other", labelAr: "أخرى" }
];

export const FEEDBACK_TIMING = [
  { value: "mid_semester", label: "Mid-semester", labelAr: "منتصف الفصل" },
  { value: "end_semester", label: "End of semester", labelAr: "نهاية الفصل" },
  { value: "after_exams", label: "After final exams", labelAr: "بعد الامتحانات" },
  { value: "other", label: "Other", labelAr: "أخرى" }
];
```

---

## Validation Rules & Dropdown Fields

### Field Type Reference (which fields are dropdowns vs free text)

Every field that has a fixed set of valid values MUST be a `<select>` dropdown (or a styled equivalent), never a free text input. Here is the complete list:

| Page | Field | Input Type | Options Source |
|------|-------|-----------|----------------|
| CourseInfo | Semester | Dropdown | `SEMESTERS` (Fall, Spring, Summer) |
| CourseInfo | Course Type | Dropdown | `COURSE_TYPES` (Compulsory, Elective) |
| CourseInfo | Academic Level | Dropdown | `ACADEMIC_LEVELS` (Level 1-6) |
| CourseInfo | Credit Hours (each) | Number input | min=0, max=4, step=1 |
| CourseInfo | Credit Hours Total | Auto-calculated | Sum of Theoretical + Practical + Other (read-only) |
| CourseInfo | Approval Date | Date picker | Native HTML date input |
| CourseInfo | Academic Year | Dropdown | Generated list: current year -2 to current year +1, format "2024/2025" |
| CourseReport | Academic Degree (per instructor) | Dropdown | `ACADEMIC_DEGREES` |
| CourseReport | Feedback Means | Dropdown | `FEEDBACK_MEANS` |
| CourseReport | Feedback Timing | Dropdown | `FEEDBACK_TIMING` |
| CourseMatrix | ILO cells | Checkbox | Toggle on/off (checkmark) |
| TeachingMatrix | Method cells | Checkbox | Toggle on/off (checkmark) |

All other fields (course name, course code, department, topics, CLO text, comments, etc.) remain as free text inputs or textareas.

### Validation Rules

Validation runs in two layers: **live** (as the user types, immediate feedback) and **on generate** (when they click Generate, blocks generation if critical rules fail).

#### Live Validation (frontend, runs on every change)

**CourseInfo Page:**
- `credit_theoretical`: integer, min 0, max 4. Show red border + message "Must be between 0 and 4" if outside range.
- `credit_practical`: integer, min 0, max 4. Same rule.
- `credit_other`: integer, min 0, max 4. Same rule.
- `credit_total`: auto-calculated as `theoretical + practical + other`. Field is read-only, greyed out. If the sum exceeds 12, show a warning (unusual but not blocked).
- `course_code`: allow only uppercase letters, digits, spaces, and hyphens. Auto-uppercase on input. Max 20 characters.
- `academic_year`: must follow format "YYYY/YYYY" where second year = first year + 1.

**Assessment Page:**
- Each `percentage` field: number, min 0, max 100.
- **Sum of all 8 assessment percentages must equal exactly 100%.** Show a running total at the bottom of the table. If total != 100, show red text: "Total must equal 100% (currently X%)". This is a live indicator, not a blocker during input, but it blocks generation.
- Each `marks` field: number, min 0. No upper limit (marks depend on institution).

**Schedule Page:**
- `total_weekly_hours` per week: number, min 0, max 40.
- `theoretical_hours`, `training_hours`, `self_learning_hours`, `other_hours`: number, min 0, max the `total_weekly_hours` for that row.
- Sum of (theoretical + training + self_learning + other) should equal total_weekly_hours. If not, show warning: "Hours breakdown does not match total".

**Course Report Page:**
- `ta_part_time`, `ta_full_time`, `staff_part_time`, `staff_full_time`: integer, min 0.
- `students_started`: integer, min 0.
- `students_completed`: integer, min 0, must be <= `students_started`. Show warning if greater.
- `students_absent`: integer, min 0, must be <= `students_started`. Show warning if greater.
- `students_passed`: integer, min 0, must be <= `students_completed`. Show warning if greater.
- `students_failed`: auto-calculated as `students_completed - students_passed`. Read-only.
- `pct_success`: auto-calculated as `(students_passed / students_completed) * 100`. Read-only, shown to 1 decimal place.
- `pct_failure`: auto-calculated as `100 - pct_success`. Read-only.
- **Grade distribution counts:** each is integer, min 0. Sum of all 8 grade counts must equal `students_completed`. Show running total and warning if mismatch: "Grade total (X) does not match completed students (Y)".
- **Grade distribution percentages:** auto-calculated from counts. `grade_X_pct = (grade_X_count / students_completed) * 100`. Read-only fields, shown to 1 decimal place. Sum should be ~100% (allow rounding tolerance of +/-1%).
- `feedback_count`: integer, min 0.
- `feedback_percentage`: auto-calculated as `(feedback_count / students_started) * 100`. Read-only.
- `hours_theoretical`, `hours_training`, `hours_field`, `hours_self_learning`, `hours_other`: number, min 0.
- `hours_weeks`: integer, min 1, max 20.

**Blueprint Written & Assessment Matrix:**
- All mark/number cells: number, min 0. No negative values.

#### On-Generate Validation (blocks document creation)

When the user clicks any "Generate" button, run these checks. If any fail, show an error toast listing all failures and do NOT generate the document.

**Required fields (must not be empty):**
- Course Name
- Course Code
- Department
- Faculty
- Semester (must be selected)
- Academic Year (must be selected)
- Course Type (must be selected)
- Academic Level (must be selected)
- Coordinator Name

**Cross-field rules:**
- Assessment percentages must sum to exactly 100%
- At least 1 CLO must be filled in (CLO code + CLO text both non-empty)
- At least 1 week topic must be filled in
- Credit hours total must be > 0

**Document-specific requirements:**
- Course Matrix: at least 1 checkmark in the grid (warn if empty, but allow generation)
- Teaching Matrix: at least 1 checkmark (warn only)
- Course Report: if generating, students_started must be > 0

### Auto-Calculation Summary

These fields are computed automatically and shown as read-only (greyed out, not editable):

| Field | Formula |
|-------|---------|
| `credit_total` | `credit_theoretical + credit_practical + credit_other` |
| `students_failed` | `students_completed - students_passed` |
| `pct_success` | `(students_passed / students_completed) * 100` |
| `pct_failure` | `100 - pct_success` |
| `grade_X_pct` (all 8) | `(grade_X_count / students_completed) * 100` |
| `feedback_percentage` | `(feedback_count / students_started) * 100` |
| Assessment total row | Sum of all 8 assessment percentage fields |

### Validation UI Patterns

```jsx
// FormField component should support these states:
// 1. Normal: default border
// 2. Warning: yellow border + warning text below
// 3. Error: red border + error text below
// 4. Read-only: greyed background, not editable, shows computed value
// 5. Valid: subtle green tick (optional, for completed required fields)

<FormField
  label="Credit Hours (Theoretical)"
  type="number"
  min={0}
  max={4}
  value={data.credit_theoretical}
  onChange={handleChange}
  error={errors.credit_theoretical}   // red state
  warning={warnings.credit_theoretical} // yellow state
  readOnly={false}
  required={true}
/>

// Dropdown field:
<FormField
  label="Semester"
  type="select"
  options={SEMESTERS}
  value={data.semester}
  onChange={handleChange}
  required={true}
  placeholder="Select semester..."  // shown when nothing selected
/>
```

### Validation in Backend (Pydantic)

The backend should also validate on generate endpoints as a safety net:

```python
from pydantic import BaseModel, validator, root_validator

class CourseInfo(BaseModel):
    # ... fields ...

    @validator('credit_theoretical', 'credit_practical', 'credit_other')
    def credit_range(cls, v):
        if v and v.strip():
            val = int(v)
            if val < 0 or val > 4:
                raise ValueError('Credit hours must be between 0 and 4')
        return v

class FullCourseData(BaseModel):
    # ... fields ...

    @root_validator
    def check_assessment_total(cls, values):
        assessments = values.get('assessments', [])
        total = sum(float(a.percentage or 0) for a in assessments)
        if assessments and total != 100:
            raise ValueError(f'Assessment percentages must sum to 100 (got {total})')
        return values
```

---

## Arabic / RTL Support

### i18n Setup

```javascript
// frontend/src/i18n/index.js
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import en from './en.json';
import ar from './ar.json';

i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, ar: { translation: ar } },
  lng: 'en',
  fallbackLng: 'en',
  interpolation: { escapeValue: false }
});

export default i18n;
```

### RTL Layout

```jsx
// In App.jsx
import { useTranslation } from 'react-i18next';

function App() {
  const { i18n } = useTranslation();
  const isRtl = i18n.language === 'ar';

  useEffect(() => {
    document.documentElement.dir = isRtl ? 'rtl' : 'ltr';
    document.documentElement.lang = i18n.language;
  }, [i18n.language, isRtl]);

  return (
    <div className={isRtl ? 'font-arabic' : 'font-sans'}>
      <Layout />
    </div>
  );
}
```

### Tailwind RTL Config

```javascript
// tailwind.config.js
module.exports = {
  content: ['./src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        'galala-blue': '#29398A',
        'galala-green': '#A1C85E',
        'galala-grey': '#77787B',
        'galala-light': '#F0F2F5',
        'galala-input': '#F5FAE8',
      },
      fontFamily: {
        arabic: ['Cairo', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
```

```css
/* index.css */
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap');

@tailwind base;
@tailwind components;
@tailwind utilities;

/* RTL-aware spacing using logical properties */
[dir="rtl"] .sidebar { border-left: 1px solid #77787B; border-right: none; }
[dir="ltr"] .sidebar { border-right: 1px solid #77787B; border-left: none; }
```

### Translation Keys (en.json / ar.json)

```json
// en.json
{
  "app": { "title": "Course File System", "subtitle": "Galala University" },
  "nav": {
    "courseInfo": "Course Information",
    "clos": "Learning Outcomes (CLOs)",
    "schedule": "Weekly Schedule",
    "assessment": "Assessment Methods",
    "resources": "Learning Resources",
    "courseMatrix": "Course Matrix",
    "teachingMatrix": "Teaching Matrix",
    "assessmentMatrix": "Assessment Matrix",
    "blueprint": "Blueprint Written Exams",
    "courseReport": "Course Report",
    "generate": "Generate Documents"
  },
  "actions": {
    "generate": "Generate",
    "generateAll": "Generate All Documents",
    "download": "Download",
    "save": "Save Data",
    "load": "Load Data",
    "export": "Export JSON",
    "import": "Import JSON",
    "uploadLogo": "Upload Logo",
    "next": "Next",
    "previous": "Previous"
  },
  "fields": {
    "courseName": "Course Name",
    "courseCode": "Course Code",
    "department": "Department",
    "faculty": "Faculty / Institute",
    "university": "University",
    "academicProgram": "Academic Program",
    "semester": "Semester",
    "academicYear": "Academic Year",
    "courseType": "Course Type",
    "academicLevel": "Academic Level",
    "coordinatorName": "Course Coordinator",
    "approvalDate": "Approval Date",
    "creditHours": "Credit Hours",
    "theoretical": "Theoretical",
    "practical": "Practical",
    "other": "Other",
    "total": "Total",
    "courseOverview": "Course Overview",
    "selectOption": "Select..."
  },
  "validation": {
    "required": "This field is required",
    "creditRange": "Must be between 0 and 4",
    "assessmentTotal": "Total must equal 100% (currently {{current}}%)",
    "hoursBreakdown": "Hours breakdown does not match total",
    "gradeTotalMismatch": "Grade total ({{total}}) does not match completed students ({{completed}})",
    "completedExceedsStarted": "Cannot exceed number of students who started",
    "passedExceedsCompleted": "Cannot exceed number of students who completed",
    "generateBlocked": "Cannot generate document. Please fix the following errors:"
  }
}
```

```json
// ar.json
{
  "app": { "title": "نظام ملف المقرر", "subtitle": "جامعة الجلالة" },
  "nav": {
    "courseInfo": "معلومات المقرر",
    "clos": "مخرجات التعلم",
    "schedule": "الجدول الأسبوعي",
    "assessment": "طرق التقييم",
    "resources": "مصادر التعلم",
    "courseMatrix": "مصفوفة المقرر",
    "teachingMatrix": "مصفوفة التدريس",
    "assessmentMatrix": "مصفوفة التقييم",
    "blueprint": "مخطط الامتحانات التحريرية",
    "courseReport": "تقرير المقرر",
    "generate": "إنشاء المستندات"
  },
  "actions": {
    "generate": "إنشاء",
    "generateAll": "إنشاء جميع المستندات",
    "download": "تحميل",
    "save": "حفظ البيانات",
    "load": "تحميل البيانات",
    "export": "تصدير JSON",
    "import": "استيراد JSON",
    "uploadLogo": "رفع الشعار",
    "next": "التالي",
    "previous": "السابق"
  },
  "fields": {
    "courseName": "اسم المقرر",
    "courseCode": "كود المقرر",
    "department": "القسم",
    "faculty": "الكلية",
    "university": "الجامعة",
    "academicProgram": "البرنامج الأكاديمي",
    "semester": "الفصل الدراسي",
    "academicYear": "العام الأكاديمي",
    "courseType": "نوع المقرر",
    "academicLevel": "المستوى الأكاديمي",
    "coordinatorName": "منسق المقرر",
    "approvalDate": "تاريخ الاعتماد",
    "creditHours": "الساعات المعتمدة",
    "theoretical": "نظري",
    "practical": "عملي",
    "other": "أخرى",
    "total": "الإجمالي",
    "courseOverview": "نظرة عامة على المقرر",
    "selectOption": "اختر..."
  },
  "validation": {
    "required": "هذا الحقل مطلوب",
    "creditRange": "يجب أن تكون بين 0 و 4",
    "assessmentTotal": "المجموع يجب أن يساوي 100% (حالياً {{current}}%)",
    "hoursBreakdown": "تفصيل الساعات لا يتطابق مع الإجمالي",
    "gradeTotalMismatch": "مجموع الدرجات ({{total}}) لا يتطابق مع عدد الطلاب المكملين ({{completed}})",
    "completedExceedsStarted": "لا يمكن أن يتجاوز عدد المكملين عدد المسجلين",
    "passedExceedsCompleted": "لا يمكن أن يتجاوز عدد الناجحين عدد المكملين",
    "generateBlocked": "لا يمكن إنشاء المستند. يرجى تصحيح الأخطاء التالية:"
  }
}
```

**Important:** Generated `.docx` documents are always in English (official Galala University templates). Arabic support is UI-only for navigation and form labels.

---

## UI Design

### Colour Scheme (Galala Branding, from logo)
- Primary: `#29398A` (Galala blue, sidebar bg, headers, buttons)
- Accent/Green: `#A1C85E` (Galala green, success states, active indicators, hover accents)
- Grey: `#77787B` (secondary text, borders, muted labels)
- Light bg: `#F0F2F5` (main content area background)
- Input highlight: `#F5FAE8` (very light green tint for active/editable fields)
- Error: `#DC2626` (red for validation errors)
- Warning: `#F59E0B` (amber for validation warnings)
- White: `#FFFFFF` (cards, form sections)

### Layout
- **Sidebar** (280px, left in LTR, right in RTL): `#29398A` blue bg, white text, section links with `#A1C85E` green completion indicators
- **Main content**: `#F0F2F5` light bg, white cards for form sections
- **Top bar**: Galala logo left, app title centre, language toggle (EN/عربي) + save button right
- **Bottom of each page**: Previous/Next navigation buttons

### Key Behaviours
- **Auto-save:** Debounced localStorage save (500ms) on every field change
- **Data linking:** Schedule topics auto-populate topic columns in CourseMatrix, TeachingMatrix, AssessmentMatrix, BlueprintWritten
- **Auto-calculation:** Credit total, student pass/fail stats, grade percentages, feedback percentage are all computed live and shown as read-only greyed-out fields (see "Validation Rules & Dropdown Fields" section for full list)
- **Live validation:** Red borders + inline error messages for out-of-range values, yellow warnings for mismatched totals, running assessment percentage total shown at bottom of assessment table (see "Validation Rules & Dropdown Fields" section for every rule)
- **On-generate validation:** Blocks generation if required fields missing or assessment percentages don't sum to 100%, shows error toast listing all failures
- **Dropdowns:** Semester, Course Type, Academic Level, Academic Degree, Feedback Means, Feedback Timing, and Academic Year are all dropdown selects, never free text (see "Validation Rules & Dropdown Fields" section for all options)
- **Responsive:** Desktop-first, horizontal scroll on matrix tables for tablet

---

## Railway Deployment Config

### railway.toml
```toml
[build]
builder = "nixpacks"

[deploy]
startCommand = "uvicorn backend.main:app --host 0.0.0.0 --port $PORT"
```

### nixpacks.toml
```toml
[phases.setup]
nixPkgs = ["python312", "nodejs_20"]

[phases.install]
cmds = [
    "pip install -r requirements.txt",
    "cd frontend && npm ci && npm run build",
    "python -c \"from PIL import Image; Image.open('frontend/public/GREEN.png').convert('RGB').save('backend/assets/galala_logo.jpeg', 'JPEG', quality=90)\""
]
```

### requirements.txt
```
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
python-docx>=1.1.0
python-multipart>=0.0.6
Pillow>=10.0.0
lxml>=4.9.0
```

### frontend/package.json (key deps)
```json
{
  "dependencies": {
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "react-router-dom": "^6.20.0",
    "axios": "^1.6.0",
    "i18next": "^23.7.0",
    "react-i18next": "^13.5.0",
    "lucide-react": "^0.294.0"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.2.0",
    "autoprefixer": "^10.4.0",
    "postcss": "^8.4.0",
    "tailwindcss": "^3.3.0",
    "vite": "^5.0.0"
  }
}
```

### vite.config.js
```javascript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { '/api': 'http://localhost:8000' }
  },
  build: { outDir: 'dist' }
})
```

### FastAPI main.py skeleton
```python
from fastapi import FastAPI, UploadFile
from fastapi.staticfiles import StaticFiles
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from backend.models.course_data import FullCourseData
import os, io, zipfile

app = FastAPI(title="Galala CourseSpec Generator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
async def health():
    return {"status": "ok"}

@app.post("/api/generate/course-spec")
async def generate_course_spec(data: FullCourseData):
    from backend.generators.course_spec import generate
    docx_bytes = generate(data)
    filename = f"{data.course_info.course_code} - {data.course_info.course_name}.docx"
    return StreamingResponse(
        io.BytesIO(docx_bytes),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )

# ... repeat for other 5 documents ...

@app.post("/api/generate/all")
async def generate_all(data: FullCourseData):
    from backend.generators import course_spec, course_matrix, teaching_matrix
    from backend.generators import assessment_matrix, course_report, blueprint_written

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        code = data.course_info.course_code or "COURSE"
        name = data.course_info.course_name or "Untitled"
        zf.writestr(f"Course Specification/{code} - {name}.docx",
                     course_spec.generate(data))
        zf.writestr(f"Course Matrix/{code} - {name} - Matrix.docx",
                     course_matrix.generate(data))
        zf.writestr(f"Teaching Matrix/Code-{code} - {name} - Teaching & learning matrix.docx",
                     teaching_matrix.generate(data))
        zf.writestr(f"Assessment Matrix/{code} - {name} - Assessment Matrix.docx",
                     assessment_matrix.generate(data))
        zf.writestr(f"Course Report/{code} - {name} - CourseReport.docx",
                     course_report.generate(data))
        zf.writestr(f"Blueprint Written/{code} - {name} - Blueprint Written.docx",
                     blueprint_written.generate(data))
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{code} - {name} - All Documents.zip"'}
    )

@app.post("/api/upload-logo")
async def upload_logo(file: UploadFile):
    from PIL import Image
    img = Image.open(file.file)
    img = img.convert('RGB')
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=90)
    logo_path = os.path.join(os.path.dirname(__file__), 'assets', 'galala_logo.jpeg')
    with open(logo_path, 'wb') as f:
        f.write(buf.getvalue())
    return {"status": "ok", "size": buf.tell()}

# Serve React build in production
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True))
```

---

## Build Order

### Phase 1: Scaffold (Day 1)
1. Init git repo, create folder structure
2. Create Vite React app with Tailwind
3. Create FastAPI app with health endpoint
4. Set up Vite proxy, verify both run locally
5. Add .gitignore (node_modules, __pycache__, dist, .env)

### Phase 2: Data Layer (Day 1-2)
6. Pydantic models in backend/models/course_data.py
7. CourseDataContext.jsx with useReducer
8. FormField, FormTable, CheckboxGrid components
9. i18n setup with EN/AR JSON files
10. Layout + Sidebar + LanguageToggle

### Phase 3: Input Pages (Day 2-4)
11. CourseInfo (text fields + dropdowns)
12. CLOs (dynamic table, up to 13 rows)
13. Schedule (15-row fixed table, 7 columns)
14. Assessment (8-row fixed table)
15. Resources (simple form, 11 fields)
16. CourseMatrix (15 rows x 22 checkbox columns)
17. TeachingMatrix (60 rows x 12 checkbox columns)
18. AssessmentMatrix (24 rows x 13 text columns)
19. BlueprintWritten (24 rows x 15 columns)
20. CourseReport (multi-section complex form)

### Phase 4: Document Generation (Day 4-6)
21. ooxml_helpers.py (XML builders, package assembly)
22. template_filler.py (find-and-replace with SDT support)
23. Course Matrix generator (Doc 2)
24. Teaching Matrix generator (Doc 3)
25. Assessment Matrix generator (Doc 4)
26. Blueprint Written generator (Doc 6)
27. Course Specification generator (Doc 1)
28. Course Report generator (Doc 5)
29. ZIP-all endpoint
30. Generate page with download buttons

### Phase 5: Polish (Day 6-7)
31. localStorage auto-save/load
32. JSON export/import
33. Logo upload + JPEG conversion
34. Field validation + completion indicators
35. Loading states + error toasts
36. Complete Arabic translations

### Phase 6: Deploy (Day 7)
37. Push to GitHub
38. Connect to Railway
39. Configure nixpacks (Python + Node)
40. Deploy, test all 6 document types

---

## Key Gotchas

1. **SDT elements in templates:** Rows 5, 6, 11 in CourseSpec Table 0 use Word content controls. The fill code must search `<w:sdt><w:sdtContent>` with lxml, not just python-docx paragraphs.

2. **Merged cells:** python-docx returns the same cell object for all indices in a merge group. Text replacement still works correctly, just be aware of duplicate hits in verification output.

3. **Logo format:** The source logo is `GREEN.png` (5504x2710, 300dpi, 32-bit PNG). It MUST be converted to JPEG before embedding in any `.docx`. Use Pillow: `img = Image.open('GREEN.png').convert('RGB'); img.save('galala_logo.jpeg', 'JPEG', quality=90)`. Do this once at build time and store the result in `backend/assets/galala_logo.jpeg`. WebP and complex PNG (like 32-bit with alpha) cause Word rendering failures.

4. **OOXML images in headers don't work** when building from scratch. Place logos as the first inline paragraph in document body.

5. **Column widths must sum exactly** to content width (12960 DXA for landscape with 1440 margins).

6. **Vertical text:** `<w:textDirection w:val="btLr"/>` for 90-degree rotation in table cells.

7. **Vertical merge:** First cell: `<w:vMerge w:val="restart"/>`, continuation cells: `<w:vMerge/>` (no val attribute).

8. **Railway PORT:** Always use `$PORT` env var: `uvicorn ... --port $PORT`.

9. **Illegal filename chars:** Replace `\ / : * ? " < > |` with `_`.

10. **CORS not needed in production** when serving frontend from FastAPI, but keep the middleware for local dev where Vite runs on port 5173 and FastAPI on 8000.
