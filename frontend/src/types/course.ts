export type PathSegment = string | number;
export const ASSESSED_TOPIC_SLOTS = 15;

export const ALL_ILO_CODES = [
  "a1",
  "a2",
  "a3",
  "a4",
  "a5",
  "a6",
  "a7",
  "a8",
  "a9",
  "a10",
  "a11",
  "b1",
  "b2",
  "b3",
  "b4",
  "b5",
  "b6",
  "b7",
  "b8",
  "b9",
  "b10",
  "c1",
  "c2",
  "c3",
  "c4",
  "c5",
  "c6",
  "c7",
  "c8",
  "c9",
  "c10",
  "c11",
  "c12",
  "c13",
  "d1",
  "d2",
  "d3",
  "d4",
  "d5",
] as const;

export const TEACHING_METHOD_KEYS = Array.from({ length: 12 }, (_, index) => `m${index + 1}`);
export const ASSESSMENT_COLUMN_KEYS = [
  "mcq",
  "short_essay",
  "long_essay",
  "true_false",
  "modified_true_false",
  "short_answer",
  "match",
  "complete",
  "problem_solving",
  "practical_clinical",
  "oral_exam",
  "assignment_project",
  "requirements",
] as const;
export const QUESTION_TYPE_KEYS = ASSESSMENT_COLUMN_KEYS.slice(0, 9);
export const GRADE_KEYS = ["aplus", "a", "bplus", "b", "cplus", "c", "dplus", "d"] as const;
export const DEFAULT_ASSESSMENT_METHODS = [
  { key: "exam1", label: "Exam 1 written (Semester work)", timing: "Week 5", percentage: "" },
  { key: "exam2", label: "Exam 2 (Semester work)", timing: "Week 8", percentage: "" },
  { key: "midterm", label: "Midterm exam", timing: "Week 10", percentage: "10" },
  { key: "final_written", label: "Final Written Exam", timing: "Final exam period", percentage: "40" },
  { key: "final_practical", label: "Final Practical/Clinical Exam", timing: "Final exam period", percentage: "" },
  { key: "final_oral", label: "Final Oral Exam", timing: "Final exam period", percentage: "" },
  { key: "assignments", label: "Assignments / Project / Portfolio / Logbook", timing: "Throughout semester", percentage: "" },
  { key: "field_training", label: "Field training", timing: "Throughout semester", percentage: "" },
  { key: "other", label: "Other (Mention)", timing: "Throughout semester", percentage: "" },
] as const;

export interface CourseInfo {
  course_name: string;
  course_code: string;
  department: string;
  faculty: string;
  university: string;
  academic_program: string;
  semester: string;
  academic_year: string;
  course_type: string;
  academic_level: string;
  coordinator_name: string;
  approval_date: string;
  approval_attachment: string;
  credit_theoretical: string;
  credit_practical: string;
  credit_other: string;
  credit_total: string;
  course_overview: string;
}

export interface PLOLink { code: string; text: string; source_revision?: string; }
export interface CLO {
  id?: string;
  plo_links?: PLOLink[];
  po_code: string;
  po_text: string;
  clo_code: string;
  clo_text: string;
}

export interface WeekTopic {
  id?: string;
  clo_ids?: string[];
  activities?: string;
  week: number;
  topic: string;
  total_weekly_hours: string;
  theoretical_hours: string;
  training_hours: string;
  self_learning_hours: string;
  other_hours: string;
}

export interface AssessmentMethod {
  id?: string;
  category?: string;
  other_description?: string;
  max_marks?: string;
  clo_ids?: string[];
  archived?: boolean;
  key: string;
  label: string;
  timing: string;
  marks: string;
  percentage: string;
}

export interface Resources {
  main_reference: string;
  other_references: string;
  electronic_sources: string;
  learning_platform: string;
  other_resources: string;
  devices: string;
  supplies: string;
  electronic_programs: string;
  skill_labs: string;
  virtual_labs: string;
  other_facilities: string;
}

export interface AssessmentTopic {
  id?: string;
  title_override?: string;
  derived_title?: string;
  slot: number;
  source_week: number | null;
  title: string;
}

export interface CourseMatrixRow {
  clo_ids?: string[];
  week: number;
  topic: string;
  ilos: Record<string, boolean>;
}

export interface TeachingMatrixRow {
  clo_id?: string | null;
  clo_index: number | null;
  methods: Record<string, boolean>;
}

export interface TeachingMatrixTopic {
  topic_index: number;
  topic_title: string;
  rows: TeachingMatrixRow[];
}

export interface AssessmentMatrixRow {
  clo_id?: string | null;
  clo_index: number | null;
  values: Record<string, string>;
}

export interface AssessmentMatrixTopic {
  topic_slot: number;
  topic_title: string;
  source_week: number | null;
  rows: AssessmentMatrixRow[];
}

export interface BlueprintRow {
  clo_id?: string | null;
  question_identifier?: string;
  cognitive_level?: string;
  assessment_key?: string;
  clo_index: number | null;
  num_lectures: string;
  marks: Record<string, string>;
  question_types: Record<string, string>;
}

export interface BlueprintTopic {
  topic_slot: number;
  topic_title: string;
  source_week: number | null;
  rows: BlueprintRow[];
}

export interface InstructorInfo {
  name: string;
  specialty: string;
  degree: string;
  department: string;
}

export interface TeachingHours {
  theoretical: string;
  training: string;
  field: string;
  self_learning: string;
  other: string;
  weeks: string;
}

export interface ReportAssessment {
  clo_ids?: string[];
  key: string;
  label: string;
  date: string;
  marks: string;
  questions: string;
  clo_indexes: number[];
}

export interface DevPlanRow {
  points: string;
  actions: string;
  methods: string;
  notes: string;
}

export interface CourseReport {
  improvement_action_ids?: string[];
  results_source?: {filename:string;sha256:string;imported_at:string;course_code:string;academic_year:string;semester:string;method:string;};
  delivery_status?: "delivered" | "not_delivered" | "zero_enrollment";
  not_applicable_reason?: string;
  ta_part_time: string;
  ta_full_time: string;
  staff_part_time: string;
  staff_full_time: string;
  instructors: InstructorInfo[];
  teaching_hours: TeachingHours;
  teaching_notes: string;
  teaching_hours_notes: string;
  assessments: ReportAssessment[];
  assessment_comment: string;
  students_started: string;
  students_completed: string;
  students_absent: string;
  students_passed: string;
  pct_success: string;
  students_failed: string;
  pct_failure: string;
  grade_counts: Record<string, string>;
  grade_pcts: Record<string, string>;
  student_results_comment: string;
  feedback_means: string;
  feedback_timing: string;
  feedback_count: string;
  feedback_percentage: string;
  satisfaction_points: string;
  dissatisfaction_points: string;
  instructors_reflection: string;
  course_enhancement: string;
  dev_plan: DevPlanRow[];
}

export interface SupportingEvidenceReference { evidence_id: string; version_id: string; name: string; mime: string; }

export interface CoursePolicy { credit_maximum?: number; fractional_credits?: boolean; max_weekly_hours?: number; profile: "legacy" | "flexible"; week_count?: number; assessment_groups?: { category: string; percentage: number }[]; cognitive_levels?: string[]; reference?: string; }
export interface TimetableEntry { id: string; day: string; start_time: string; end_time: string; room: string; section: string; instructor: string; }
export interface ExaminationQuestion { id: string; topic_id: string; clo_ids: string[]; identifier: string; marks: string; format: string; cognitive_level: string; }
export interface Examination { source_examination?: string; id: string; assessment_key: string; title: string; date: string; duration_minutes: string; policy_reference: string; questions: ExaminationQuestion[]; evidence?: SupportingEvidenceReference[]; }
export interface FullCourseData {
  sources?: { catalog_revision?: string; program_revision?: string; policy_revision?: string; catalog_title?: string; program_title?: string; };
  policy?: CoursePolicy;
  timetable?: TimetableEntry[];
  examinations?: Examination[];
  _supporting_evidence?: Record<string, SupportingEvidenceReference[]>;
  version: string;
  course_info: CourseInfo;
  clos: CLO[];
  schedule: WeekTopic[];
  assessments: AssessmentMethod[];
  resources: Resources;
  teaching_method_headers: string[];
  assessment_topics: AssessmentTopic[];
  course_matrix: CourseMatrixRow[];
  teaching_matrix: TeachingMatrixTopic[];
  assessment_matrix: AssessmentMatrixTopic[];
  blueprint_written: BlueprintTopic[];
  course_report: CourseReport;
}

const boolMap = (keys: readonly string[]) => Object.fromEntries(keys.map((key) => [key, false]));
const strMap = (keys: readonly string[]) => Object.fromEntries(keys.map((key) => [key, ""]));

export function createDefaultState(): FullCourseData {
  return {
    version: "2",
    policy: { profile: "legacy", week_count: 15 },
    sources: {},
    timetable: [],
    examinations: [],
    course_info: {
      course_name: "",
      course_code: "",
      department: "",
      faculty: "",
      university: "Galala University",
      academic_program: "",
      semester: "",
      academic_year: "",
      course_type: "",
      academic_level: "",
      coordinator_name: "",
      approval_date: "",
      approval_attachment: "",
      credit_theoretical: "",
      credit_practical: "",
      credit_other: "",
      credit_total: "",
      course_overview: "",
    },
    clos: Array.from({ length: 13 }, () => ({
      po_code: "",
      po_text: "",
      clo_code: "",
      clo_text: "",
    })),
    schedule: Array.from({ length: 15 }, (_, index) => ({
      week: index + 1,
      topic: "",
      total_weekly_hours: "",
      theoretical_hours: "",
      training_hours: "",
      self_learning_hours: "",
      other_hours: "",
    })),
    assessments: DEFAULT_ASSESSMENT_METHODS.map((item) => ({
      ...item,
      marks: item.percentage,
      percentage: item.percentage,
    })),
    resources: {
      main_reference: "",
      other_references: "",
      electronic_sources: "",
      learning_platform: "",
      other_resources: "",
      devices: "",
      supplies: "",
      electronic_programs: "",
      skill_labs: "",
      virtual_labs: "",
      other_facilities: "",
    },
    teaching_method_headers: [
      "Traditional Lectures",
      "Blended",
      "e-learning",
      "Distance learning",
      "Practical training",
      "Clinical training",
      "",
      "",
      "",
      "",
      "",
      "",
    ],
    assessment_topics: Array.from({ length: ASSESSED_TOPIC_SLOTS }, (_, index) => ({
      slot: index + 1,
      source_week: null,
      title: "",
    })),
    course_matrix: Array.from({ length: 15 }, (_, index) => ({
      week: index + 1,
      topic: "",
      ilos: boolMap(ALL_ILO_CODES),
    })),
    teaching_matrix: Array.from({ length: 15 }, (_, index) => ({
      topic_index: index,
      topic_title: "",
      rows: Array.from({ length: 4 }, () => ({
        clo_index: null,
        methods: boolMap(TEACHING_METHOD_KEYS),
      })),
    })),
    assessment_matrix: Array.from({ length: ASSESSED_TOPIC_SLOTS }, (_, index) => ({
      topic_slot: index + 1,
      topic_title: "",
      source_week: null,
      rows: Array.from({ length: 4 }, () => ({
        clo_index: null,
        values: strMap(ASSESSMENT_COLUMN_KEYS),
      })),
    })),
    blueprint_written: Array.from({ length: ASSESSED_TOPIC_SLOTS }, (_, index) => ({
      topic_slot: index + 1,
      topic_title: "",
      source_week: null,
      rows: Array.from({ length: 4 }, () => ({
        clo_index: null,
        num_lectures: "",
        marks: strMap(["m", "q", "f"]),
        question_types: strMap(QUESTION_TYPE_KEYS),
      })),
    })),
    course_report: {
      ta_part_time: "",
      ta_full_time: "",
      staff_part_time: "",
      staff_full_time: "",
      instructors: Array.from({ length: 4 }, () => ({
        name: "",
        specialty: "",
        degree: "",
        department: "",
      })),
      teaching_hours: {
        theoretical: "",
        training: "",
        field: "",
        self_learning: "",
        other: "",
        weeks: "",
      },
      teaching_notes: "",
      teaching_hours_notes: "",
      assessments: [
        { key: "exam1", label: "Exam (1) Semester work", date: "", marks: "", questions: "", clo_indexes: [] },
        { key: "exam2", label: "Exam (2) Semester work", date: "", marks: "", questions: "", clo_indexes: [] },
        { key: "midterm", label: "Midterm exam", date: "", marks: "", questions: "", clo_indexes: [] },
        { key: "final_practical", label: "Final Practical Exam", date: "", marks: "", questions: "", clo_indexes: [] },
        { key: "final_oral", label: "Final Oral Exam", date: "", marks: "", questions: "", clo_indexes: [] },
        { key: "final_written", label: "Final written exam", date: "", marks: "", questions: "", clo_indexes: [] },
        { key: "field_training", label: "Field training", date: "", marks: "", questions: "", clo_indexes: [] },
        {
          key: "projects",
          label: "Projects / Assignments / Portfolio / Logbook",
          date: "",
          marks: "",
          questions: "",
          clo_indexes: [],
        },
        { key: "other", label: "Other", date: "", marks: "", questions: "", clo_indexes: [] },
      ],
      assessment_comment: "",
      students_started: "",
      students_completed: "",
      students_absent: "",
      students_passed: "",
      pct_success: "",
      students_failed: "",
      pct_failure: "",
      grade_counts: strMap(GRADE_KEYS),
      grade_pcts: strMap(GRADE_KEYS),
      student_results_comment: "",
      feedback_means: "",
      feedback_timing: "",
      feedback_count: "",
      feedback_percentage: "",
      satisfaction_points: "",
      dissatisfaction_points: "",
      instructors_reflection: "",
      course_enhancement: "",
      dev_plan: Array.from({ length: 4 }, () => ({
        points: "",
        actions: "",
        methods: "",
        notes: "",
      })),
    },
  };
}
