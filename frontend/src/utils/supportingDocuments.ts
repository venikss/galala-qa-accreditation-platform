export interface SupportingFolderDefinition {
  id: string;
  folderName: string;
  generated: boolean;
  generatedDocuments?: string[];
  uploadHint?: string;
}

export const SUPPORTING_FOLDER_DEFINITIONS = [
  {
    id: "course_spec",
    folderName: "1-Course specification",
    generated: true,
    generatedDocuments: ["Course Specification"],
  },
  {
    id: "course_report",
    folderName: "2-Course report",
    generated: true,
    generatedDocuments: ["Course Report"],
  },
  {
    id: "curriculum_vitae",
    folderName: "3-Curriculum vitae (CV)",
    generated: false,
    uploadHint: "Upload one or more CV files for the teaching team.",
  },
  {
    id: "semester_schedule",
    folderName: "4-Semester schedule",
    generated: false,
    uploadHint: "Upload the official semester schedule or timetable files.",
  },
  {
    id: "office_hours",
    folderName: "5-Office hours",
    generated: false,
    uploadHint: "Upload office-hours sheets, schedules, or notices.",
  },
  {
    id: "matrices",
    folderName: "6-Matrices",
    generated: true,
    generatedDocuments: ["Course Matrix", "Teaching Matrix", "Assessment Matrix"],
  },
  {
    id: "student_assignments",
    folderName: "7-Samples from student's assignments",
    generated: false,
    uploadHint: "Upload sample assignment submissions or coursework evidence.",
  },
  {
    id: "blueprint_written",
    folderName: "8-Blueprint for written exams",
    generated: true,
    generatedDocuments: ["Blueprint for Written Exams"],
  },
  {
    id: "practical_exam_rubrics",
    folderName: "9-Rubrics for practical exam",
    generated: false,
    uploadHint: "Upload practical-exam rubrics, checklists, or marking guides.",
  },
  {
    id: "coursework_results",
    folderName: "10-Student's coursework results",
    generated: false,
    uploadHint: "Upload coursework result sheets or supporting result exports.",
  },
  {
    id: "student_feedback",
    folderName: "11-Student's feedback",
    generated: false,
    uploadHint: "Upload exported feedback files, summaries, or supporting evidence.",
  },
  {
    id: "past_exams",
    folderName: "12-Course exams (past 3 years)",
    generated: false,
    uploadHint: "Upload past exam papers for the last three years.",
  },
  {
    id: "model_answers",
    folderName: "13-Exam's model answers",
    generated: false,
    uploadHint: "Upload model answers or marking schemes for the uploaded exams.",
  },
] as const satisfies readonly SupportingFolderDefinition[];

export type SupportingFolderId = (typeof SUPPORTING_FOLDER_DEFINITIONS)[number]["id"];
export type SupportingUploadMap = Partial<Record<SupportingFolderId, File[]>>;

export const GENERATED_SUPPORTING_FOLDERS = SUPPORTING_FOLDER_DEFINITIONS.filter(
  (folder) => folder.generated,
);
export const UPLOADABLE_SUPPORTING_FOLDERS = SUPPORTING_FOLDER_DEFINITIONS.filter(
  (folder) => !folder.generated,
);

export function createEmptySupportingUploadMap(): SupportingUploadMap {
  return Object.fromEntries(
    UPLOADABLE_SUPPORTING_FOLDERS.map((folder) => [folder.id, []]),
  ) as SupportingUploadMap;
}

export function supportingUploadFieldName(folderId: SupportingFolderId) {
  return `supporting_${folderId}`;
}

export function formatFileSize(bytes: number) {
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
