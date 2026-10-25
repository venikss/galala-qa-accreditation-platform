import { ASSESSMENT_COLUMN_KEYS } from "../types/course";

export const NAV_ITEMS = [
  { path: "/course-info", key: "courseInfo" },
  { path: "/clos", key: "clos" },
  { path: "/schedule", key: "schedule" },
  { path: "/assessment", key: "assessment" },
  { path: "/resources", key: "resources" },
  { path: "/course-matrix", key: "courseMatrix" },
  { path: "/teaching-matrix", key: "teachingMatrix" },
  { path: "/assessment-matrix", key: "assessmentMatrix" },
  { path: "/supporting-documents", key: "supportingDocuments" },
  { path: "/blueprint", key: "blueprint" },
  { path: "/course-report", key: "courseReport" },
  { path: "/generate", key: "generate" },
] as const;

export const SEMESTERS = [
  { value: "Fall", label: "Fall", labelAr: "الخريف" },
  { value: "Spring", label: "Spring", labelAr: "الربيع" },
  { value: "Summer", label: "Summer", labelAr: "الصيف" },
];

export const COURSE_TYPES = [
  { value: "Compulsory", label: "Compulsory", labelAr: "إجباري" },
  { value: "Elective", label: "Elective", labelAr: "اختياري" },
];

export const ACADEMIC_LEVELS = [
  { value: "Level 1", label: "Level 1", labelAr: "المستوى الأول" },
  { value: "Level 2", label: "Level 2", labelAr: "المستوى الثاني" },
  { value: "Level 3", label: "Level 3", labelAr: "المستوى الثالث" },
  { value: "Level 4", label: "Level 4", labelAr: "المستوى الرابع" },
  { value: "Level 5", label: "Level 5", labelAr: "المستوى الخامس" },
  { value: "Level 6", label: "Level 6", labelAr: "المستوى السادس" },
];

export const ACADEMIC_DEGREES = [
  { value: "Professor", label: "Professor", labelAr: "أستاذ" },
  { value: "Associate Professor", label: "Associate Professor", labelAr: "أستاذ مشارك" },
  { value: "Assistant Professor", label: "Assistant Professor", labelAr: "أستاذ مساعد" },
  { value: "Lecturer", label: "Lecturer", labelAr: "مدرس" },
  { value: "Assistant Lecturer", label: "Assistant Lecturer", labelAr: "مدرس مساعد" },
  { value: "Teaching Assistant", label: "Teaching Assistant", labelAr: "معيد" },
];

export const FEEDBACK_MEANS = [
  { value: "Questionnaire", label: "Questionnaire", labelAr: "استبيان" },
  { value: "Interview", label: "Interview", labelAr: "مقابلة" },
  { value: "Focus Group", label: "Focus Group", labelAr: "مجموعة نقاش" },
  { value: "Online Survey", label: "Online Survey", labelAr: "استطلاع إلكتروني" },
  { value: "Other", label: "Other", labelAr: "أخرى" },
];

export const FEEDBACK_TIMING = [
  { value: "Mid-semester", label: "Mid-semester", labelAr: "منتصف الفصل" },
  { value: "End of semester", label: "End of semester", labelAr: "نهاية الفصل" },
  { value: "After final exams", label: "After final exams", labelAr: "بعد الامتحانات النهائية" },
  { value: "Other", label: "Other", labelAr: "أخرى" },
];

export const ASSESSMENT_TIMING_OPTIONS = [
  ...Array.from({ length: 15 }, (_, index) => ({
    value: `Week ${index + 1}`,
    label: `Week ${index + 1}`,
  })),
  { value: "Throughout semester", label: "Throughout semester" },
  { value: "Final exam period", label: "Final exam period" },
  { value: "Other", label: "Other" },
];

export interface CourseMatrixColumn {
  key: string | null;
  label: string;
}

export interface CourseMatrixGroup {
  label: string;
  columns: CourseMatrixColumn[];
}

export const COURSE_MATRIX_GROUPS: CourseMatrixGroup[] = [
  {
    label: "Knowledge & Understanding",
    columns: [
      { key: "a1", label: "A1" },
      { key: "a2", label: "A2" },
      { key: "a3", label: "A3" },
      { key: "a4", label: "A4" },
      { key: "a5", label: "A5" },
      { key: "a6", label: "A6" },
      { key: "a7", label: "A7" },
      { key: "a8", label: "A8" },
      { key: "a9", label: "A9" },
      { key: "a10", label: "A10" },
      { key: "a11", label: "A11" },
    ],
  },
  {
    label: "Intellectual Skills",
    columns: [
      { key: "b1", label: "B1" },
      { key: "b2", label: "B2" },
      { key: "b3", label: "B3" },
      { key: "b4", label: "B4" },
      { key: "b5", label: "B5" },
      { key: "b6", label: "B6" },
      { key: "b7", label: "B7" },
      { key: "b8", label: "B8" },
      { key: "b9", label: "B9" },
      { key: "b10", label: "B10" },
    ],
  },
  {
    label: "Professional & Practical Skills",
    columns: [
      { key: "c1", label: "C1" },
      { key: "c2", label: "C2" },
      { key: "c3", label: "C3" },
      { key: "c4", label: "C4" },
      { key: "c5", label: "C5" },
      { key: "c6", label: "C6" },
      { key: "c7", label: "C7" },
      { key: "c8", label: "C8" },
      { key: "c9", label: "C9" },
      { key: "c10", label: "C10" },
      { key: "c11", label: "C11" },
      { key: "c12", label: "C12" },
      { key: "c13", label: "C13" },
    ],
  },
  {
    label: "General & Transferable Skills",
    columns: [
      { key: "d1", label: "D1" },
      { key: "d2", label: "D2" },
      { key: "d3", label: "D3" },
      { key: "d4", label: "D4" },
      { key: "d5", label: "D5" },
    ],
  },
];

export const COURSE_MATRIX_COLUMNS = COURSE_MATRIX_GROUPS.flatMap((group) => group.columns);
export const COURSE_MATRIX_EDITABLE_KEYS = COURSE_MATRIX_COLUMNS.flatMap((column) =>
  column.key ? [column.key] : [],
);

export const ASSESSMENT_MATRIX_LABELS: Record<(typeof ASSESSMENT_COLUMN_KEYS)[number], string> = {
  mcq: "MCQ",
  short_essay: "Short Essay Q",
  long_essay: "Long Essay Q",
  true_false: "True & False",
  modified_true_false: "Modified True & False",
  short_answer: "Short Answer Q",
  match: "Match",
  complete: "Complete",
  problem_solving: "Problem Solving",
  practical_clinical: "Practical / Clinical",
  oral_exam: "Oral Exam",
  assignment_project: "Assignment / Project / Research",
  requirements: "Requirements",
};

export const QUESTION_TYPE_LABELS: Record<string, string> = {
  mcq: "MCQ",
  short_essay: "Short Essay Q",
  long_essay: "Long Essay Q",
  true_false: "True & False",
  modified_true_false: "Modified T/F",
  short_answer: "Short Answer",
  match: "Match",
  complete: "Complete",
  problem_solving: "Problem Solving",
};

export const STORAGE_KEY = "galala-course-spec-state-v1";
