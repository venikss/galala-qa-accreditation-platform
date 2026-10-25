import { FullCourseData } from "../types/course";
import { NAV_ITEMS } from "./constants";
import {
  assessmentTotal,
  finalGroupTotal,
  gradeTotal,
  remainingAssessmentGroupTotal,
  midtermTotal,
  toNumber,
} from "./derive";
import { SupportingUploadMap, SUPPORTING_FOLDER_DEFINITIONS } from "./supportingDocuments";

export type TabPath = (typeof NAV_ITEMS)[number]["path"];
export type TabLabelKey = (typeof NAV_ITEMS)[number]["key"];
export type DocumentKey =
  | "course-spec"
  | "course-matrix"
  | "teaching-matrix"
  | "assessment-matrix"
  | "course-report"
  | "blueprint-written"
  | "all";

export interface ValidationIssue {
  key: string;
  message: string;
  tab: TabPath;
  labelKey: TabLabelKey;
  severity: "blocking";
  documentKeys: DocumentKey[];
}

export interface ValidationState {
  errors: Record<string, string>;
  warnings: Record<string, string>;
  issues: ValidationIssue[];
}

const ALL_DOCUMENTS: DocumentKey[] = [
  "course-spec",
  "course-matrix",
  "teaching-matrix",
  "assessment-matrix",
  "course-report",
  "blueprint-written",
  "all",
];
const SPEC_DOCUMENTS: DocumentKey[] = ["course-spec", "all"];
const SCHEDULE_DOCUMENTS: DocumentKey[] = [
  "course-spec",
  "course-matrix",
  "teaching-matrix",
  "assessment-matrix",
  "all",
];
const ASSESSMENT_TOPIC_DOCUMENTS: DocumentKey[] = ["assessment-matrix", "blueprint-written", "all"];

const TAB_LABELS = Object.fromEntries(NAV_ITEMS.map((item) => [item.path, item.key])) as Record<TabPath, TabLabelKey>;

function addError(state: ValidationState, key: string, message: string) {
  state.errors[key] = message;
}

function addWarning(state: ValidationState, key: string, message: string) {
  state.warnings[key] = message;
}

function addIssue(
  state: ValidationState,
  key: string,
  message: string,
  tab: TabPath,
  documentKeys: DocumentKey[],
) {
  if (state.issues.some((issue) => issue.key === key)) {
    return;
  }
  state.issues.push({
    key,
    message,
    tab,
    labelKey: TAB_LABELS[tab],
    severity: "blocking",
    documentKeys,
  });
}

function isValidFilledClo(data: FullCourseData, cloIndex: number | null | undefined) {
  if (cloIndex === null || cloIndex === undefined) {
    return false;
  }
  const clo = data.clos[cloIndex];
  return Boolean(clo && clo.clo_code.trim() && clo.clo_text.trim());
}

function hasCourseMatrixLinks(data: FullCourseData) {
  return data.course_matrix.some((row) => row.topic.trim() && (Object.values(row.ilos).some(Boolean) || row.clo_ids?.length));
}

function hasTeachingMatrixLinks(data: FullCourseData) {
  return data.teaching_matrix.some((topic) => topic.topic_title.trim() &&
    topic.rows.some((row) => isValidFilledClo(data, row.clo_index) && Object.values(row.methods).some(Boolean)),
  );
}

function hasAssessmentTopics(data: FullCourseData) {
  return data.assessment_topics.some((row) => row.source_week || row.title.trim());
}

function hasAssessmentMatrixRows(data: FullCourseData) {
  return data.assessment_matrix.some((topic) => topic.topic_title.trim() &&
    topic.rows.some(
      (row) => isValidFilledClo(data, row.clo_index) && Object.values(row.values).some((value) => value.trim()),
    ),
  );
}

function hasBlueprintRows(data: FullCourseData) {
  return data.blueprint_written.some((topic) => topic.topic_title.trim() &&
    topic.rows.some(
      (row) =>
        isValidFilledClo(data, row.clo_index) &&
        (row.num_lectures.trim() ||
          Object.values(row.marks).some((value) => value.trim()) ||
          Object.values(row.question_types).some((value) => value.trim())),
    ),
  );
}

function blueprintMarkTotal(data: FullCourseData, key: "m" | "f") {
  return data.blueprint_written.reduce(
    (topicTotal, topic) =>
      topicTotal +
      topic.rows.reduce((rowTotal, row) => rowTotal + toNumber(row.marks[key]), 0),
    0,
  );
}

function hasBrokenTeachingSelections(data: FullCourseData) {
  return data.teaching_matrix.some((topic) => topic.topic_title.trim() &&
    topic.rows.some((row) => row.clo_index !== null && !isValidFilledClo(data, row.clo_index)),
  );
}

function hasBrokenAssessmentSelections(data: FullCourseData) {
  return data.assessment_matrix.some((topic) => topic.topic_title.trim() &&
    topic.rows.some((row) => row.clo_index !== null && !isValidFilledClo(data, row.clo_index)),
  );
}

function hasBrokenBlueprintSelections(data: FullCourseData) {
  return data.blueprint_written.some((topic) => topic.topic_title.trim() &&
    topic.rows.some((row) => row.clo_index !== null && !isValidFilledClo(data, row.clo_index)),
  );
}

function hasBrokenReportSelections(data: FullCourseData) {
  return data.course_report.assessments.some((assessment) =>
    assessment.clo_indexes.some((cloIndex) => !isValidFilledClo(data, cloIndex)),
  );
}

export function validateState(data: FullCourseData): ValidationState {
  const result: ValidationState = { errors: {}, warnings: {}, issues: [] };

  const creditMaximum=Number.isFinite(data.policy?.credit_maximum)&&Number(data.policy?.credit_maximum)>0?Number(data.policy?.credit_maximum):4;
  const hourMaximum=Number.isFinite(data.policy?.max_weekly_hours)&&Number(data.policy?.max_weekly_hours)>0?Number(data.policy?.max_weekly_hours):40;
  const fractionalCredits=data.policy?.fractional_credits===true;
  ["credit_theoretical", "credit_practical", "credit_other"].forEach((field) => {
    const rawValue = data.course_info[field as keyof typeof data.course_info] as string;
    const value = Number(rawValue);
    if ((rawValue.trim() && !Number.isFinite(value)) || (!fractionalCredits && !Number.isInteger(value)) || value < 0 || value > creditMaximum) {
      addError(result, `course_info.${field}`, fractionalCredits ? `Must be between 0 and ${creditMaximum}` : `Must be a whole number between 0 and ${creditMaximum}`);
      addIssue(result, `course-info.${field}`, "Credit hours must match the numeric limits of the selected academic policy.", "/course-info", ALL_DOCUMENTS);
    }
  });

  data.schedule.forEach((row, index) => {
    const total = toNumber(row.total_weekly_hours);
    const breakdown =
      toNumber(row.theoretical_hours) +
      toNumber(row.training_hours) +
      toNumber(row.self_learning_hours) +
      toNumber(row.other_hours);
    (["total_weekly_hours", "theoretical_hours", "training_hours", "self_learning_hours", "other_hours"] as const).forEach((field) => {
      const raw = row[field];
      if (raw.trim() && (!Number.isFinite(Number(raw)) || Number(raw) < 0 || Number(raw) > hourMaximum)) {
        addError(result, `schedule.${index}.${field}`, `Must be between 0 and ${hourMaximum}`);
        addIssue(result, `schedule.${index}.${field}`, "Weekly hours must match the numeric limits of the selected academic policy.", "/schedule", SCHEDULE_DOCUMENTS);
      }
    });
    if (total !== 0 && breakdown !== 0 && Math.abs(total - breakdown) > 0.01) {
      addWarning(result, `schedule.${index}.total_weekly_hours`, "Hours breakdown does not match total");
      addIssue(result, `schedule.${index}.hours_breakdown`, "Hours breakdown must match the recorded total.", "/schedule", SCHEDULE_DOCUMENTS);
    }
  });

  data.timetable?.forEach((row,index) => {
    const populated=[row.day,row.start_time,row.end_time,row.room,row.section,row.instructor].some((value)=>value.trim());
    if (populated && (!row.day.trim() || !/^\d{2}:\d{2}$/.test(row.start_time) || !/^\d{2}:\d{2}$/.test(row.end_time) || row.end_time<=row.start_time || Number(row.start_time.slice(0,2))>23 || Number(row.end_time.slice(0,2))>23 || Number(row.start_time.slice(3))>59 || Number(row.end_time.slice(3))>59)) addIssue(result, `timetable.${index}.time`, "Semester Schedule sessions require a day and valid start/end times, with end after start.", "/schedule", ["all"]);
  });
  const seenCodes = new Set<string>();
  data.clos.forEach((clo, index) => {
    const code = clo.clo_code.trim().toUpperCase();
    if (code && seenCodes.has(code)) addIssue(result, `clos.${index}.duplicate`, "CLO codes must be unique.", "/clos", ALL_DOCUMENTS);
    if (code) seenCodes.add(code);
    if (Boolean(clo.clo_code.trim()) !== Boolean(clo.clo_text.trim())) addIssue(result, `clos.${index}.incomplete`, "Each CLO requires both a code and description.", "/clos", SPEC_DOCUMENTS);
  });
  const activityKeys=new Set<string>(); const activityIds=new Set<string>();
  data.assessments.forEach((activity,index)=>{
    if(activityKeys.has(activity.key)||(activity.id&&activityIds.has(activity.id)))addIssue(result,`assessment.${index}.duplicate`,"Assessment identifiers must be unique.","/assessment",ALL_DOCUMENTS);
    activityKeys.add(activity.key);if(activity.id)activityIds.add(activity.id);
  });
  const topicIds=new Set<string>();data.schedule.forEach((topic,index)=>{if(topic.id&&topicIds.has(topic.id))addIssue(result,`schedule.${index}.duplicate`,"Topic identifiers must be unique.","/schedule",SCHEDULE_DOCUMENTS);if(topic.id)topicIds.add(topic.id);});
  data.assessments.filter((row) => !row.archived).forEach((row, index) => {
    const raw = row.percentage;
    if (raw.trim() && (!Number.isFinite(Number(raw)) || Number(raw) < 0 || Number(raw) > 100)) {
      addError(result, `assessments.${index}.percentage`, "Each assessment weight must be between 0 and 100%.");
      addIssue(result, `assessments.${index}.percentage`, "Each assessment weight must be between 0 and 100%.", "/assessment", ALL_DOCUMENTS);
    }
    if (Number(raw) > 0 && !row.label.trim()) addIssue(result, `assessments.${index}.label`, "An active weighted assessment requires a name.", "/assessment", SPEC_DOCUMENTS);
    if (row.category === "other" && Number(raw) > 0 && !row.other_description?.trim()) addIssue(result, `assessments.${index}.other_description`, "Describe the Other assessment method.", "/assessment", SPEC_DOCUMENTS);
    if ((Number(row.percentage) > 0 || (row.max_marks ?? row.marks).trim()) && (!(row.max_marks ?? row.marks).trim() || !Number.isFinite(Number(row.max_marks ?? row.marks)) || Number(row.max_marks ?? row.marks) <= 0)) addIssue(result, `assessments.${index}.max_marks`, "Assessment maximum marks must be greater than zero.", "/assessment", ALL_DOCUMENTS);
  });
  const blueprintNotApplicable = ["not_delivered","zero_enrollment"].includes(data.course_report.delivery_status || "delivered") && Boolean(data.course_report.not_applicable_reason?.trim()) && !data.examinations?.length && !hasBlueprintRows(data);
  const assessmentSum = assessmentTotal(data);
  const midtermSum = midtermTotal(data);
  const finalSum = finalGroupTotal(data);
  const remainingSum = remainingAssessmentGroupTotal(data);
  const hasAssessmentInput = data.assessments.some((item) => item.percentage.trim());
  const blueprintMidtermSum = blueprintMarkTotal(data, "m");
  const blueprintFinalSum = blueprintMarkTotal(data, "f");

  if (Math.abs(assessmentSum - 100) > 0.01) {
    addError(result, "assessments.total", `Total must equal 100% (currently ${assessmentSum}%)`);
  }
  if ((data.policy?.profile ?? "legacy") === "legacy" && hasAssessmentInput && Math.abs(midtermSum - 10) > 0.01) {
    addError(result, "assessments.midterm_total", `Midterm exam must equal 10% (currently ${midtermSum}%).`);
    addIssue(result, "assessment.midterm_total", "Midterm exam must equal 10%.", "/assessment", ALL_DOCUMENTS);
  }
  if ((data.policy?.profile ?? "legacy") === "legacy" && hasAssessmentInput && Math.abs(finalSum - 40) > 0.01) {
    addError(
      result,
      "assessments.final_group_total",
      `Final Written Exam must equal 40% (currently ${finalSum}%).`,
    );
    addIssue(
      result,
      "assessment.final_group_total",
      "Final Written Exam must equal 40%.",
      "/assessment",
      ALL_DOCUMENTS,
    );
  }
  if ((data.policy?.profile ?? "legacy") === "legacy" && hasAssessmentInput && Math.abs(remainingSum - 50) > 0.01) {
    addError(
      result,
      "assessments.remaining_group_total",
      `Remaining assessments must equal 50% (currently ${remainingSum}%).`,
    );
    addIssue(
      result,
      "assessment.remaining_group_total",
      "Remaining assessments must equal 50%.",
      "/assessment",
      ALL_DOCUMENTS,
    );
  }
  const midtermMaximum = toNumber(data.assessments.find((row) => row.key === "midterm")?.max_marks || data.assessments.find((row) => row.key === "midterm")?.marks) || midtermSum;
  const finalMaximum = toNumber(data.assessments.find((row) => row.key === "final_written")?.max_marks || data.assessments.find((row) => row.key === "final_written")?.marks) || finalSum;
  if (!blueprintNotApplicable && !data.examinations?.length && Math.abs(blueprintMidtermSum - midtermMaximum) > 0.01) {
    addError(result, "blueprint.midterm_total", `M total must equal ${midtermMaximum} (currently ${blueprintMidtermSum}).`);
    addIssue(
      result,
      "blueprint.midterm_total",
      `Blueprint M total must equal ${midtermMaximum}.`,
      "/blueprint",
      ["blueprint-written", "all"],
    );
  }
  if (!blueprintNotApplicable && !data.examinations?.length && Math.abs(blueprintFinalSum - finalMaximum) > 0.01) {
    addError(result, "blueprint.final_total", `F total must equal ${finalMaximum} (currently ${blueprintFinalSum}).`);
    addIssue(
      result,
      "blueprint.final_total",
      `Blueprint F total must equal ${finalMaximum}.`,
      "/blueprint",
      ["blueprint-written", "all"],
    );
  }

  if (toNumber(data.course_report.students_completed) > toNumber(data.course_report.students_started)) {
    addError(result, "course_report.students_completed", "Cannot exceed number of students who started");
    addIssue(result, "course-report.students_completed", "Completed students cannot exceed students who started.", "/course-report", ["course-report", "all"]);
  }
  if (toNumber(data.course_report.students_passed) > toNumber(data.course_report.students_completed)) {
    addError(result, "course_report.students_passed", "Cannot exceed number of students who completed");
    addIssue(result, "course-report.students_passed", "Passed students cannot exceed completed students.", "/course-report", ["course-report", "all"]);
  }
  const reportFields = ["students_started", "students_completed", "students_absent", "students_passed", "feedback_count"] as const;
  reportFields.forEach((field) => {
    const raw = data.course_report[field];
    if (raw.trim() && (!Number.isInteger(Number(raw)) || Number(raw) < 0)) addIssue(result, `course-report.${field}.count`, "Student counts must be non-negative whole numbers.", "/course-report", ["course-report", "all"]);
  });
  if (toNumber(data.course_report.feedback_count) > toNumber(data.course_report.students_started)) addIssue(result, "course-report.feedback_count", "Feedback responses cannot exceed the enrolled population.", "/course-report", ["course-report", "all"]);
  if (toNumber(data.course_report.students_absent) > toNumber(data.course_report.students_started)) addIssue(result, "course-report.students_absent", "Absent students cannot exceed students who started.", "/course-report", ["course-report", "all"]);
  Object.entries(data.course_report.grade_counts).forEach(([key,raw]) => {
    if (raw.trim() && (!Number.isInteger(Number(raw)) || Number(raw) < 0)) addIssue(result, `course-report.grade_counts.${key}`, "Grade counts must be non-negative whole numbers.", "/course-report", ["course-report", "all"]);
  });
  const gradeSum = gradeTotal(data);
  if (Object.values(data.course_report.grade_counts).some((value) => value.trim()) && gradeSum !== toNumber(data.course_report.students_passed)) {
    addWarning(
      result,
      "course_report.grade_counts",
      `Grade total (${gradeSum}) does not match passed students (${data.course_report.students_passed || "0"})`,
    );
    addIssue(result, "course-report.grade_counts", "Passing-grade counts must reconcile with passed students.", "/course-report", ["course-report", "all"]);
  }

  const ids = new Set<string>();
  data.clos.forEach((clo,index) => {if(clo.id&&ids.has(clo.id))addIssue(result, `clos.${index}.id`, "CLO identifiers must be unique.", "/clos", ALL_DOCUMENTS);if(clo.id)ids.add(clo.id);});
  data.course_matrix.forEach((topic,index) => {if(topic.clo_ids?.some((id)=>!data.clos.some((clo)=>clo.id===id&&clo.clo_code.trim()&&clo.clo_text.trim())))addIssue(result,`course-matrix.${index}.clo`,"A mapping must reference an existing CLO.","/course-matrix",["course-matrix","all"]);});
  data.schedule.forEach((topic,index)=>{if(topic.clo_ids?.some((id)=>!data.clos.some((clo)=>clo.id===id&&clo.clo_code.trim()&&clo.clo_text.trim())))addIssue(result,`schedule.${index}.clo`,"A mapping must reference an existing CLO.","/schedule",SCHEDULE_DOCUMENTS);});
  data.assessments.forEach((activity,index)=>{if(!activity.archived&&activity.clo_ids?.some((id)=>!data.clos.some((clo)=>clo.id===id&&clo.clo_code.trim()&&clo.clo_text.trim())))addIssue(result,`assessment.${index}.clo`,"A mapping must reference an existing CLO.","/assessment",ALL_DOCUMENTS);});
  if (data.policy?.assessment_groups?.length) data.policy.assessment_groups.forEach((group,index)=>{const total=data.assessments.filter((row)=>!row.archived&&(row.category||row.key)===group.category).reduce((sum,row)=>sum+toNumber(row.percentage),0);if(Math.abs(total-group.percentage)>0.01)addIssue(result,`assessment.policy_group.${index}`,"Assessment category weights must match the selected academic policy.","/assessment",ALL_DOCUMENTS);});
  const matrixGroups = [
    {topics: data.teaching_matrix, path: "/teaching-matrix" as TabPath, docs: ["teaching-matrix", "all"] as DocumentKey[], name: "teaching-matrix"},
    {topics: data.assessment_matrix, path: "/assessment-matrix" as TabPath, docs: ["assessment-matrix", "all"] as DocumentKey[], name: "assessment-matrix"},
    {topics: data.blueprint_written, path: "/blueprint" as TabPath, docs: ["blueprint-written", "all"] as DocumentKey[], name: "blueprint"},
  ];
  data.course_matrix.forEach((row, index) => {
    if (!row.topic.trim() && (Object.values(row.ilos).some(Boolean) || row.clo_ids?.length)) addIssue(result, `course-matrix.${index}.topic`, "A mapping must reference a named topic.", "/course-matrix", ["course-matrix", "all"]);
  });
  matrixGroups.forEach(({topics, path, docs, name}) => topics.forEach((topic, topicIndex) => {
    topic.rows.forEach((row, rowIndex) => {
      const record = row as unknown as Record<string, unknown>;
      if(row.clo_id && !data.clos.some((clo)=>clo.id===row.clo_id&&clo.clo_code.trim()&&clo.clo_text.trim())) addIssue(result, `${name}.${topicIndex}.${rowIndex}.missing_clo_id`, "A saved outcome reference is no longer available. Select the intended CLO explicitly.", path, docs);
      const active = row.clo_index !== null || ["methods", "values", "marks", "question_types"].some((field) => Object.values((record[field] || {}) as Record<string, unknown>).some(Boolean)) || Boolean(record.num_lectures);
      if (active && !topic.topic_title.trim()) addIssue(result, `${name}.${topicIndex}.${rowIndex}.topic`, "A mapping must reference a named topic.", path, docs);
      if (active && !isValidFilledClo(data, row.clo_index)) addIssue(result, `${name}.${topicIndex}.${rowIndex}.clo`, "A mapping must reference an existing CLO.", path, docs);
      if (name === "blueprint" && record.num_lectures && (!Number.isInteger(Number(record.num_lectures)) || Number(record.num_lectures)<0)) addIssue(result, `${name}.${topicIndex}.${rowIndex}.num_lectures`, "Lecture counts must be non-negative whole numbers.", path, docs);
      if (name === "blueprint") Object.entries((record.marks || {}) as Record<string, string>).forEach(([key, raw]) => { if (raw && (!Number.isFinite(Number(raw)) || Number(raw) < 0)) addIssue(result, `${name}.${topicIndex}.${rowIndex}.${key}`, "Blueprint marks must be non-negative numbers.", path, docs); });
    });
  }));
  data.examinations?.forEach((exam, index) => {
    const activity = data.assessments.find((item) => item.key === exam.assessment_key && !item.archived);
    const issue = (key: string, text: string) => addIssue(result, `examinations.${index}.${key}`, text, "/blueprint", ["blueprint-written", "all"]);
    if (!exam.title.trim()) issue("title", "Enter an examination title.");
    const parsedDate=new Date(`${exam.date}T00:00:00Z`);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(exam.date) || Number.isNaN(parsedDate.getTime()) || parsedDate.toISOString().slice(0,10)!==exam.date) issue("date", "Enter a valid examination date.");
    if (!Number.isInteger(Number(exam.duration_minutes)) || Number(exam.duration_minutes) <= 0) issue("duration", "Enter a positive examination duration.");
    if (!activity) issue("activity", "Select an active assessment for the examination.");
    if (!exam.policy_reference.trim()) issue("policy", "An examination requires an academic policy reference.");
    if (!exam.questions.length) issue("questions", "An examination requires blueprint questions.");
    const questionIds = new Set<string>();
    exam.questions.forEach((question, qi) => {
      if (!question.identifier.trim() || questionIds.has(question.identifier.trim())) issue(`questions.${qi}.identifier`, "Question identifiers are required and must be unique.");
      questionIds.add(question.identifier.trim());
      if (!data.schedule.some((topic) => topic.id === question.topic_id && topic.topic.trim())) issue(`questions.${qi}.topic`, "Select a named topic for each question.");
      if (!question.clo_ids.length || question.clo_ids.some((id) => !data.clos.some((clo) => clo.id === id && clo.clo_code.trim() && clo.clo_text.trim()))) issue(`questions.${qi}.clos`, "Select existing CLOs for each question.");
      if (!question.marks.trim() || !Number.isFinite(Number(question.marks)) || Number(question.marks) <= 0) issue(`questions.${qi}.marks`, "Each question requires positive marks.");
      if (!question.cognitive_level.trim() || (data.policy?.cognitive_levels?.length && !data.policy.cognitive_levels.includes(question.cognitive_level))) issue(`questions.${qi}.cognitive`, "Select a cognitive level from the examination policy.");
      if (!question.format.trim()) issue(`questions.${qi}.format`, "Specify each question format.");
    });
    const maximum = toNumber(activity?.max_marks || activity?.marks);
    const total = exam.questions.reduce((sum, question) => sum + toNumber(question.marks), 0);
    if (maximum <= 0 || Math.abs(total - maximum) > 0.01) issue("total", "Blueprint question marks must equal the assessment maximum marks.");
  });
    const blockingChecks: Array<[string, string, string]> = [
    ["course_name", data.course_info.course_name, "Course Name is required."],
    ["course_code", data.course_info.course_code, "Course Code is required."],
    ["department", data.course_info.department, "Department is required."],
    ["faculty", data.course_info.faculty, "Faculty is required."],
    ["semester", data.course_info.semester, "Semester is required."],
    ["academic_year", data.course_info.academic_year, "Academic Year is required."],
    ["course_type", data.course_info.course_type, "Course Type is required."],
    ["academic_level", data.course_info.academic_level, "Academic Level is required."],
    ["coordinator_name", data.course_info.coordinator_name, "Course Coordinator is required."],
  ];
  blockingChecks.forEach(([field, value, message]) => {
    if (!value.trim()) {
      addIssue(result, `course-info.${field}`, message, "/course-info", ALL_DOCUMENTS);
    }
  });

  if (!data.clos.some((row) => row.clo_code.trim() && row.clo_text.trim())) {
    addIssue(result, "clos.required", "At least one CLO must be filled in.", "/clos", SPEC_DOCUMENTS);
  }
  if (!data.schedule.some((row) => row.topic.trim())) {
    addIssue(result, "schedule.required", "At least one week topic must be filled in.", "/schedule", SCHEDULE_DOCUMENTS);
  }
  if (toNumber(data.course_info.credit_total) <= 0) {
    addIssue(
      result,
      "course-info.credit_total",
      "Credit hours total must be greater than zero.",
      "/course-info",
      ALL_DOCUMENTS,
    );
  }
  if (Math.abs(assessmentSum - 100) > 0.01) {
    addIssue(
      result,
      "assessment.total",
      "Assessment percentages must sum to exactly 100%.",
      "/assessment",
      SPEC_DOCUMENTS,
    );
  }
  if (!data.resources.main_reference.trim()) {
    addIssue(
      result,
      "resources.main_reference",
      "Main Reference is required for Course Specification.",
      "/resources",
      SPEC_DOCUMENTS,
    );
  }
  if (!hasCourseMatrixLinks(data)) {
    addIssue(
      result,
      "course-matrix.required",
      "At least one course matrix mapping must be selected.",
      "/course-matrix",
      ["course-matrix", "all"],
    );
  }
  if (hasBrokenTeachingSelections(data)) {
    addIssue(
      result,
      "teaching-matrix.invalid_clo",
      "Teaching Matrix contains a CLO reference that no longer matches the Course Learning Outcomes page.",
      "/teaching-matrix",
      ["teaching-matrix", "all"],
    );
  }
  if (!hasTeachingMatrixLinks(data)) {
    addIssue(
      result,
      "teaching-matrix.required",
      "At least one teaching matrix row must include a CLO and a teaching method.",
      "/teaching-matrix",
      ["teaching-matrix", "all"],
    );
  }
  if (!hasAssessmentTopics(data)) {
    addIssue(
      result,
      "assessment-topics.required",
      "Select or name at least one assessed topic.",
      "/assessment-matrix",
      (data.examinations?.length || blueprintNotApplicable) ? ["assessment-matrix", "all"] : ASSESSMENT_TOPIC_DOCUMENTS,
    );
  }
  if (hasBrokenAssessmentSelections(data)) {
    addIssue(
      result,
      "assessment-matrix.invalid_clo",
      "Assessment Matrix contains a CLO reference that no longer matches the Course Learning Outcomes page.",
      "/assessment-matrix",
      ["assessment-matrix", "all"],
    );
  }
  if (!hasAssessmentMatrixRows(data)) {
    addIssue(
      result,
      "assessment-matrix.required",
      "At least one assessment matrix row must include a CLO and an assessment value.",
      "/assessment-matrix",
      ["assessment-matrix", "all"],
    );
  }
  if (hasBrokenBlueprintSelections(data)) {
    addIssue(
      result,
      "blueprint.invalid_clo",
      "Blueprint rows contain a CLO reference that no longer matches the Course Learning Outcomes page.",
      "/blueprint",
      ["blueprint-written", "all"],
    );
  }
  if (!blueprintNotApplicable && !data.examinations?.length && !hasBlueprintRows(data)) {
    addIssue(
      result,
      "blueprint.required",
      "At least one blueprint row must include a CLO and exam data.",
      "/blueprint",
      ["blueprint-written", "all"],
    );
  }
  if (hasBrokenReportSelections(data) || data.course_report.assessments.some((row)=>row.clo_ids?.some((id)=>!data.clos.some((clo)=>clo.id===id&&clo.clo_code.trim()&&clo.clo_text.trim())))) {
    addIssue(
      result,
      "course-report.invalid_clo",
      "Course Report assessment rows contain a CLO reference that no longer matches the Course Learning Outcomes page.",
      "/course-report",
      ["course-report", "all"],
    );
  }
  const notDelivered = data.course_report.delivery_status === "not_delivered" || data.course_report.delivery_status === "zero_enrollment";
  if (notDelivered && [data.course_report.students_started,data.course_report.students_completed,data.course_report.students_passed,data.course_report.students_absent,data.course_report.feedback_count].some((value)=>Number(value)>0)) addIssue(result, "course-report.delivery_counts", "A non-delivered or zero-enrollment course cannot claim student results.", "/course-report", ["course-report", "all"]);
  if (notDelivered && !data.course_report.not_applicable_reason?.trim()) addIssue(result, "course-report.not_applicable_reason", "Provide a reason for a course that was not delivered or had zero enrollment.", "/course-report", ["course-report", "all"]);
  if (!notDelivered && toNumber(data.course_report.students_started) <= 0) {
    addIssue(
      result,
      "course-report.students_started",
      "Course report generation requires Students Started to be greater than zero.",
      "/course-report",
      ["course-report", "all"],
    );
  }

  return result;
}

export function issuesForDocument(validation: ValidationState, documentKey: DocumentKey) {
  return validation.issues.filter((issue) => issue.documentKeys.includes(documentKey));
}

export function isDocumentBlocked(validation: ValidationState, documentKey: DocumentKey) {
  return issuesForDocument(validation, documentKey).length > 0;
}

export function sectionProgress(
  state: FullCourseData,
  supportingUploads?: SupportingUploadMap,
): Record<string, number> {
  const validation = validateState(state);
  const selectedAssessmentTopicCount = state.assessment_topics.filter((row) => row.source_week || row.title).length;
  const populatedAssessmentMatrixCount = state.assessment_matrix.filter((topic) =>
    topic.rows.some(
      (row) => row.clo_index !== null || Object.values(row.values).some((value) => value.trim()),
    ),
  ).length;
  const populatedBlueprintCount = state.blueprint_written.filter((topic) =>
    topic.rows.some(
      (row) =>
        row.clo_index !== null ||
        row.num_lectures ||
        Object.values(row.marks).some((value) => value.trim()) ||
        Object.values(row.question_types).some((value) => value.trim()),
    ),
  ).length;
  const generatedSupportingFolders = SUPPORTING_FOLDER_DEFINITIONS.filter((folder) => folder.generated).length;
  const uploadableSupportingFolders = SUPPORTING_FOLDER_DEFINITIONS.filter((folder) => !folder.generated).length;
  const populatedSupportingFolders = supportingUploads
    ? Object.values(supportingUploads).filter((files) => (files?.length ?? 0) > 0).length
    : 0;
  const supportingDocumentsProgress =
    (generatedSupportingFolders + populatedSupportingFolders) /
    (generatedSupportingFolders + uploadableSupportingFolders);

  return {
    "/course-info":
      [
        state.course_info.course_name,
        state.course_info.course_code,
        state.course_info.department,
        state.course_info.faculty,
        state.course_info.semester,
        state.course_info.academic_year,
        state.course_info.course_type,
        state.course_info.academic_level,
        state.course_info.coordinator_name,
      ].filter((value) => value.trim()).length / 9,
    "/clos": state.clos.some((row) => row.clo_code.trim() && row.clo_text.trim()) && !validation.issues.some((issue) => issue.tab === "/clos") ? 1 : 0,
    "/schedule": state.schedule.filter((row) => row.topic).length / state.schedule.length,
    "/assessment":
      state.assessments.filter((row) => row.percentage).length / state.assessments.length,
    "/resources": Object.values(state.resources).filter(Boolean).length / Object.keys(state.resources).length,
    "/course-matrix":
      state.course_matrix.filter((row) => Object.values(row.ilos).some(Boolean)).length / state.course_matrix.length,
    "/teaching-matrix":
      state.teaching_matrix.filter((topic) =>
        topic.rows.some((row) => row.clo_index !== null || Object.values(row.methods).some(Boolean)),
      ).length / state.teaching_matrix.length,
    "/assessment-matrix": selectedAssessmentTopicCount
      ? Math.min(populatedAssessmentMatrixCount, selectedAssessmentTopicCount) / selectedAssessmentTopicCount
      : 0,
    "/blueprint": selectedAssessmentTopicCount
      ? Math.min(populatedBlueprintCount, selectedAssessmentTopicCount) / selectedAssessmentTopicCount
      : 0,
    "/course-report":
      [
        state.course_report.students_started,
        state.course_report.students_completed,
        state.course_report.feedback_means,
        state.course_report.instructors_reflection,
      ].filter(Boolean).length / 4,
    "/supporting-documents": supportingDocumentsProgress,
    "/generate": isDocumentBlocked(validation, "all") ? 0 : 1,
  };
}

export const orderedPaths = NAV_ITEMS.map((item) => item.path);
