import {
  ASSESSMENT_COLUMN_KEYS,
  BlueprintRow,
  createDefaultState,
  DEFAULT_ASSESSMENT_METHODS,
  FullCourseData,
  GRADE_KEYS,
  QUESTION_TYPE_KEYS,
  ReportAssessment,
  TEACHING_METHOD_KEYS,
} from "../types/course";
import { parseLegacyCloIndexes, findLegacyCloIndex } from "./outcomes";

const REPORT_ASSESSMENT_SOURCE_KEYS: Record<string, string> = {
  exam1: "exam1",
  exam2: "exam2",
  midterm: "midterm",
  final_practical: "final_practical",
  final_oral: "final_oral",
  final_written: "final_written",
  field_training: "field_training",
  projects: "assignments",
  other: "other",
};
const ASSESSMENT_TIMING_BY_KEY = Object.fromEntries(
  DEFAULT_ASSESSMENT_METHODS.map((item) => [item.key, item.timing]),
) as Record<string, string>;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function toStringValue(value: unknown): string {
  if (typeof value === "string") {
    return value;
  }
  if (typeof value === "number") {
    return String(value);
  }
  return "";
}

function toNumberIndex(value: unknown): number | null {
  if (typeof value === "number" && Number.isInteger(value) && value >= 0) {
    return value;
  }
  if (typeof value === "string" && value.trim() && Number.isInteger(Number(value))) {
    return Number(value);
  }
  return null;
}

function toNullableWeek(value: unknown): number | null {
  if (typeof value === "number" && Number.isInteger(value) && value > 0) {
    return value;
  }
  if (typeof value === "string" && value.trim() && Number.isInteger(Number(value)) && Number(value) > 0) {
    return Number(value);
  }
  return null;
}

function toBooleanMap(source: unknown, keys: readonly string[]) {
  const record = isRecord(source) ? source : {};
  return Object.fromEntries(keys.map((key) => [key, Boolean(record[key])]));
}

function toStringMap(source: unknown, keys: readonly string[]) {
  const record = isRecord(source) ? source : {};
  return Object.fromEntries(keys.map((key) => [key, toStringValue(record[key])]));
}

function toSelectionValue(value: unknown): string {
  if (typeof value === "boolean") {
    return value ? "1" : "";
  }
  if (typeof value === "number") {
    return value > 0 ? "1" : "";
  }
  if (typeof value === "string") {
    const normalized = value.trim().toLowerCase();
    if (!normalized || normalized === "0" || normalized === "false" || normalized === "no") {
      return "";
    }
    return "1";
  }
  return "";
}

function toSelectionMap(source: unknown, keys: readonly string[]) {
  const record = isRecord(source) ? source : {};
  return Object.fromEntries(keys.map((key) => [key, toSelectionValue(record[key])]));
}

function normalizeCourseInfo(source: unknown) {
  return {
    ...createDefaultState().course_info,
    ...(isRecord(source)
      ? Object.fromEntries(
          Object.entries(createDefaultState().course_info).map(([key]) => [key, toStringValue(source[key])]),
        )
      : {}),
  };
}

function normalizeClos(source: unknown) {
  const base = createDefaultState().clos;
  const rows = Array.isArray(source) ? source : [];
  return Array.from({ length: Math.max(base.length, rows.length) }, (_, index) => {
    const row = base[index] ?? base[0];
    const current = isRecord(rows[index]) ? rows[index] : {};
    return {
      ...row,
      ...current,
      id: toStringValue(current.id) || `clo-${index + 1}`,
      plo_links: Array.isArray(current.plo_links) ? current.plo_links.filter(isRecord).map((link) => ({code:toStringValue(link.code),text:toStringValue(link.text),source_revision:toStringValue(link.source_revision)})) : [],
      po_code: toStringValue(current.po_code),
      po_text: toStringValue(current.po_text),
      clo_code: toStringValue(current.clo_code),
      clo_text: toStringValue(current.clo_text),
    };
  });
}

function normalizeSchedule(source: unknown) {
  const base = createDefaultState().schedule;
  const rows = Array.isArray(source) ? source : [];
  return Array.from({ length: Math.max(base.length, rows.length) }, (_, index) => {
    const row = base[index] ?? base[0];
    const current = isRecord(rows[index]) ? rows[index] : {};
    return {
      ...row,
      ...current,
      id: toStringValue(current.id) || `topic-${index + 1}`,
      activities: toStringValue(current.activities),
      clo_ids: Array.isArray(current.clo_ids) ? current.clo_ids.filter((id): id is string => typeof id === "string") : [],
      week: index + 1,
      topic: toStringValue(current.topic),
      total_weekly_hours: toStringValue(current.total_weekly_hours),
      theoretical_hours: toStringValue(current.theoretical_hours),
      training_hours: toStringValue(current.training_hours),
      self_learning_hours: toStringValue(current.self_learning_hours),
      other_hours: toStringValue(current.other_hours),
    };
  });
}

function normalizeAssessments(source: unknown) {
  const base = createDefaultState().assessments;
  const rows = Array.isArray(source) ? source : [];
  const byKey = new Map<string, Record<string, unknown>>();
  rows.forEach((row) => {
    if (isRecord(row) && typeof row.key === "string") {
      byKey.set(row.key, row);
    }
  });

  const input = rows.length ? rows.filter(isRecord) : base;
  return input.map((current, index) => ({
    ...base.find((item) => item.key === current.key), ...current,
    id: toStringValue(current.id) || `assessment-${toStringValue(current.key) || index + 1}`,
    key: toStringValue(current.key) || `activity-${index + 1}`,
    label: toStringValue(current.label),
    category: toStringValue(current.category) || toStringValue(current.key),
    other_description: toStringValue(current.other_description),
    clo_ids: Array.isArray(current.clo_ids) ? current.clo_ids.filter((id): id is string => typeof id === "string") : [],
    timing: toStringValue(current.timing),
    marks: current.max_marks !== undefined ? toStringValue(current.max_marks) : toStringValue(current.marks),
    ...(current.max_marks !== undefined ? {max_marks:toStringValue(current.max_marks)} : {}),
    percentage: toStringValue(current.percentage),
  }));
}

function normalizeResources(source: unknown) {
  const base = createDefaultState().resources;
  if (!isRecord(source)) {
    return base;
  }
  return {
    ...base,
    ...Object.fromEntries(Object.keys(base).map((key) => [key, toStringValue(source[key])])),
  };
}

function normalizeTeachingMethodHeaders(source: unknown) {
  const base = createDefaultState().teaching_method_headers;
  const values = Array.isArray(source) ? source : [];
  return base.map((value, index) => toStringValue(values[index]) || value);
}

function normalizeAssessmentTopics(source: unknown) {
  const base = createDefaultState().assessment_topics;
  const rows = Array.isArray(source) ? source : [];
  return Array.from({ length: Math.max(base.length, rows.length) }, (_, index) => {
    const row = base[index] ?? base[0];
    const current = isRecord(rows[index]) ? rows[index] : {};
    return {
      ...row,
      ...current,
      id: toStringValue(current.id) || `assessed-topic-${index + 1}`,
      slot: index + 1,
      source_week: toNullableWeek(current.source_week),
      title: toStringValue(current.title),
    };
  });
}

function normalizeCourseMatrix(source: unknown) {
  const base = createDefaultState().course_matrix;
  const rows = Array.isArray(source) ? source : [];
  return Array.from({ length: Math.max(base.length, rows.length) }, (_, index) => {
    const row = base[index] ?? base[0];
    const current = isRecord(rows[index]) ? rows[index] : {};
    return {
      ...row,
      ...current,
      id: toStringValue(current.id) || `topic-${index + 1}`,
      activities: toStringValue(current.activities),
      clo_ids: Array.isArray(current.clo_ids) ? current.clo_ids.filter((id): id is string => typeof id === "string") : [],
      week: index + 1,
      topic: toStringValue(current.topic),
      ilos: { ...row.ilos, ...(isRecord(current.ilos) ? Object.fromEntries(Object.entries(current.ilos).map(([key,value]) => [key,Boolean(value)])) : {}) },
    };
  });
}

function normalizeTeachingMatrix(source: unknown, clos: FullCourseData["clos"]) {
  const base = createDefaultState().teaching_matrix;
  const topics = Array.isArray(source) ? source : [];
  return Array.from({ length: Math.max(base.length, topics.length) }, (_, index) => {
    const topic = base[index] ?? base[0];
    const currentTopic = isRecord(topics[index]) ? topics[index] : {};
    const rows = Array.isArray(currentTopic.rows) ? currentTopic.rows : [];
    return {
      ...topic,
      ...currentTopic,
      topic_index: index,
      topic_title: toStringValue(currentTopic.topic_title),
      rows: Array.from({length:Math.max(topic.rows.length, rows.length)}, (_, rowIndex) => { const row = topic.rows[rowIndex] || topic.rows[0];
        const currentRow = isRecord(rows[rowIndex]) ? rows[rowIndex] : {};
        return {
          ...row,
          ...currentRow,
          clo_index:
            toNumberIndex(currentRow.clo_index) ??
            findLegacyCloIndex(clos, toStringValue(currentRow.ilo_code), toStringValue(currentRow.ilo_text)),
          methods: { ...row.methods, ...toBooleanMap(currentRow.methods, TEACHING_METHOD_KEYS) },
        };
      }),
    };
  });
}

function normalizeAssessmentMatrix(source: unknown, clos: FullCourseData["clos"]) {
  const base = createDefaultState().assessment_matrix;
  const topics = Array.isArray(source) ? source : [];
  return Array.from({ length: Math.max(base.length, topics.length) }, (_, index) => {
    const topic = base[index] ?? base[0];
    const currentTopic = isRecord(topics[index]) ? topics[index] : {};
    const rows = Array.isArray(currentTopic.rows) ? currentTopic.rows : [];
    return {
      ...topic,
      ...currentTopic,
      topic_slot: index + 1,
      topic_title: toStringValue(currentTopic.topic_title),
      source_week: toNullableWeek(currentTopic.source_week),
      rows: Array.from({length:Math.max(topic.rows.length, rows.length)}, (_, rowIndex) => { const row = topic.rows[rowIndex] || topic.rows[0];
        const currentRow = isRecord(rows[rowIndex]) ? rows[rowIndex] : {};
        return {
          ...row,
          ...currentRow,
          clo_index:
            toNumberIndex(currentRow.clo_index) ??
            findLegacyCloIndex(clos, toStringValue(currentRow.ilo_code), toStringValue(currentRow.ilo_text)),
          values: { ...row.values, ...toSelectionMap(currentRow.values, ASSESSMENT_COLUMN_KEYS) },
        };
      }),
    };
  });
}

function normalizeBlueprintRows(source: unknown, clos: FullCourseData["clos"]) {
  const base = createDefaultState().blueprint_written;
  const topics = Array.isArray(source) ? source : [];
  return Array.from({ length: Math.max(base.length, topics.length) }, (_, index) => {
    const topic = base[index] ?? base[0];
    const currentTopic = isRecord(topics[index]) ? topics[index] : {};
    const rows = Array.isArray(currentTopic.rows) ? currentTopic.rows : [];
    return {
      ...topic,
      ...currentTopic,
      topic_slot: index + 1,
      topic_title: toStringValue(currentTopic.topic_title),
      source_week: toNullableWeek(currentTopic.source_week),
      rows: Array.from({length:Math.max(topic.rows.length, rows.length)}, (_, rowIndex) => { const row: BlueprintRow = topic.rows[rowIndex] || topic.rows[0];
        const currentRow = isRecord(rows[rowIndex]) ? rows[rowIndex] : {};
        return {
          ...row,
          ...currentRow,
          clo_index:
            toNumberIndex(currentRow.clo_index) ??
            findLegacyCloIndex(clos, toStringValue(currentRow.ilo_code), toStringValue(currentRow.ilo_text)),
          num_lectures: toStringValue(currentRow.num_lectures),
          marks: { ...row.marks, ...toStringMap(currentRow.marks, ["m", "q", "f"]) },
          question_types: { ...row.question_types, ...toSelectionMap(currentRow.question_types, QUESTION_TYPE_KEYS) },
        };
      }),
    };
  });
}

function normalizeReportAssessmentRows(source: unknown, clos: FullCourseData["clos"]): ReportAssessment[] {
  const base = createDefaultState().course_report.assessments;
  const rows = Array.isArray(source) ? source : [];
  const byKey = new Map<string, Record<string, unknown>>();
  rows.forEach((row) => {
    if (isRecord(row) && typeof row.key === "string") {
      byKey.set(row.key, row);
    }
  });

  return (rows.length ? rows.filter(isRecord) : base).map((source, index) => {
    const row = base.find((item) => item.key === source.key) ?? {key: toStringValue(source.key) || `activity-${index + 1}`, label: toStringValue(source.label),date:"",marks:"",questions:"",clo_indexes:[]};
    const current = byKey.get(row.key);
    const cloIndexes = Array.isArray(current?.clo_indexes)
      ? current.clo_indexes
          .map((value) => toNumberIndex(value))
          .filter((value): value is number => value !== null)
      : parseLegacyCloIndexes(toStringValue(current?.clos), clos);
    return {
      ...row,
      ...current,
      label: toStringValue(current?.label) || row.label,
      date: toStringValue(current?.date),
      marks: toStringValue(current?.marks),
      questions: toStringValue(current?.questions),
      clo_indexes: Array.from(new Set(cloIndexes)),
    };
  });
}

function normalizeCourseReport(source: unknown, clos: FullCourseData["clos"]) {
  const base = createDefaultState().course_report;
  const record = isRecord(source) ? source : {};
  const instructors = Array.isArray(record.instructors) ? record.instructors : [];
  const devPlan = Array.isArray(record.dev_plan) ? record.dev_plan : [];
  const teachingHours = isRecord(record.teaching_hours) ? record.teaching_hours : {};
  const gradeCounts = isRecord(record.grade_counts) ? record.grade_counts : {};
  const gradePcts = isRecord(record.grade_pcts) ? record.grade_pcts : {};

  return {
    ...base,
    ...record,
    ta_part_time: toStringValue(record.ta_part_time),
    ta_full_time: toStringValue(record.ta_full_time),
    staff_part_time: toStringValue(record.staff_part_time),
    staff_full_time: toStringValue(record.staff_full_time),
    instructors: base.instructors.map((row, index) => {
      const current = isRecord(instructors[index]) ? instructors[index] : {};
      return {
        ...row,
        name: toStringValue(current.name),
        specialty: toStringValue(current.specialty),
        degree: toStringValue(current.degree),
        department: toStringValue(current.department),
      };
    }),
    teaching_hours: {
      ...base.teaching_hours,
      theoretical: toStringValue(teachingHours.theoretical),
      training: toStringValue(teachingHours.training),
      field: toStringValue(teachingHours.field),
      self_learning: toStringValue(teachingHours.self_learning),
      other: toStringValue(teachingHours.other),
      weeks: toStringValue(teachingHours.weeks),
    },
    teaching_notes: toStringValue(record.teaching_notes),
    teaching_hours_notes: toStringValue(record.teaching_hours_notes),
    assessments: normalizeReportAssessmentRows(record.assessments, clos),
    assessment_comment: toStringValue(record.assessment_comment),
    students_started: toStringValue(record.students_started),
    students_completed: toStringValue(record.students_completed),
    students_absent: toStringValue(record.students_absent),
    students_passed: toStringValue(record.students_passed),
    pct_success: toStringValue(record.pct_success),
    students_failed: toStringValue(record.students_failed),
    pct_failure: toStringValue(record.pct_failure),
    grade_counts: {
      ...base.grade_counts,
      ...Object.fromEntries(GRADE_KEYS.map((key) => [key, toStringValue(gradeCounts[key])])),
    },
    grade_pcts: {
      ...base.grade_pcts,
      ...Object.fromEntries(GRADE_KEYS.map((key) => [key, toStringValue(gradePcts[key])])),
    },
    student_results_comment: toStringValue(record.student_results_comment),
    feedback_means: toStringValue(record.feedback_means),
    feedback_timing: toStringValue(record.feedback_timing),
    feedback_count: toStringValue(record.feedback_count),
    feedback_percentage: toStringValue(record.feedback_percentage),
    satisfaction_points: toStringValue(record.satisfaction_points),
    dissatisfaction_points: toStringValue(record.dissatisfaction_points),
    instructors_reflection: toStringValue(record.instructors_reflection),
    course_enhancement: toStringValue(record.course_enhancement),
    dev_plan: base.dev_plan.map((row, index) => {
      const current = isRecord(devPlan[index]) ? devPlan[index] : {};
      return {
        ...row,
        points: toStringValue(current.points),
        actions: toStringValue(current.actions),
        methods: toStringValue(current.methods),
        notes: toStringValue(current.notes),
      };
    }),
  };
}

function normalizeState(source: unknown): FullCourseData {
  const record = isRecord(source) ? source : {};
  const clos = normalizeClos(record.clos);
  return {
    ...record,
    policy: isRecord(record.policy) ? record.policy as unknown as FullCourseData["policy"] : {profile: "legacy", week_count: 15},
    sources: isRecord(record.sources) ? record.sources as FullCourseData["sources"] : {},
    timetable: Array.isArray(record.timetable) ? record.timetable as FullCourseData["timetable"] : [],
    examinations: Array.isArray(record.examinations) ? record.examinations as FullCourseData["examinations"] : [],
    _supporting_evidence: isRecord(record._supporting_evidence) ? structuredClone(record._supporting_evidence) as FullCourseData["_supporting_evidence"] : undefined,
    version: "2",
    course_info: normalizeCourseInfo(record.course_info),
    clos,
    schedule: normalizeSchedule(record.schedule),
    assessments: normalizeAssessments(record.version === "1" && Array.isArray(record.assessments) ? [...record.assessments, ...createDefaultState().assessments.filter((item) => !(record.assessments as unknown[]).some((row: unknown) => isRecord(row) && row.key === item.key)).map((item) => ({...item, percentage:"", marks:""}))] : record.assessments),
    resources: normalizeResources(record.resources),
    teaching_method_headers: normalizeTeachingMethodHeaders(record.teaching_method_headers),
    assessment_topics: normalizeAssessmentTopics(record.assessment_topics),
    course_matrix: normalizeCourseMatrix(record.course_matrix),
    teaching_matrix: normalizeTeachingMatrix(record.teaching_matrix, clos),
    assessment_matrix: normalizeAssessmentMatrix(record.assessment_matrix, clos),
    blueprint_written: normalizeBlueprintRows(record.blueprint_written, clos),
    course_report: normalizeCourseReport(record.course_report, clos),
  };
}

export function toNumber(value: string | number | null | undefined): number {
  if (value === null || value === undefined || value === "") {
    return 0;
  }
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

export function formatNumber(value: number, decimals = 0): string {
  if (decimals === 0 && Number.isInteger(value)) {
    return String(value);
  }
  return value.toFixed(decimals).replace(/\.0+$/, "").replace(/(\.\d*?)0+$/, "$1");
}

export function syncComputedState(source: FullCourseData): FullCourseData {
  const state = normalizeState(source);
  const credit_total =
    toNumber(state.course_info.credit_theoretical) +
    toNumber(state.course_info.credit_practical) +
    toNumber(state.course_info.credit_other);
  state.course_info.credit_total = formatNumber(credit_total);
  state.course_info.course_code = state.course_info.course_code.toUpperCase();

  const weeks = Number(state.policy?.week_count) || state.schedule.length;
  if (weeks >= 1 && weeks <= 52 && Number.isInteger(weeks)) {
    // Never silently discard populated legacy rows when a profile shrinks.
    while (state.schedule.length > weeks) {
      const tail = state.schedule[state.schedule.length-1];
      const referenced = state.assessment_topics.some((topic) => topic.source_week === tail.week) || state.examinations?.some((exam) => exam.questions.some((question) => question.topic_id === tail.id));
      const content = [tail.topic,tail.total_weekly_hours,tail.theoretical_hours,tail.training_hours,tail.self_learning_hours,tail.other_hours,tail.activities].some((value) => value?.trim()) || tail.clo_ids?.length;
      const mapped = state.course_matrix[state.schedule.length-1] && (Object.values(state.course_matrix[state.schedule.length-1].ilos).some(Boolean) || state.course_matrix[state.schedule.length-1].clo_ids?.length);
      if (content || referenced || mapped) break;
      state.schedule.pop();
    }
    while (state.schedule.length < weeks) state.schedule.push({...createDefaultState().schedule[0], week: state.schedule.length + 1, id: `topic-${state.schedule.length + 1}`});
  }
  while (state.course_matrix.length < state.schedule.length) state.course_matrix.push(structuredClone(createDefaultState().course_matrix[0]));
  while (state.teaching_matrix.length < state.schedule.length) state.teaching_matrix.push(structuredClone(createDefaultState().teaching_matrix[0]));
  state.schedule.forEach((row, index) => {
    row.week = index + 1;
    state.course_matrix[index].week = index + 1;
    state.course_matrix[index].topic = row.topic;
    state.teaching_matrix[index].topic_index = index;
    state.teaching_matrix[index].topic_title = row.topic;
  });

  while (state.assessment_matrix.length < state.assessment_topics.length) state.assessment_matrix.push(structuredClone(createDefaultState().assessment_matrix[0]));
  while (state.blueprint_written.length < state.assessment_topics.length) state.blueprint_written.push(structuredClone(createDefaultState().blueprint_written[0]));
  state.assessment_topics.forEach((topic, index) => {
    topic.slot = index + 1;
    if (topic.source_week) {
      const scheduleRow = state.schedule[topic.source_week - 1];
      if (scheduleRow) {
        // Explicit overrides survive source edits; inherited titles always track their source.
        const oldSourceTitle = topic.derived_title;
        if (topic.title_override !== undefined) topic.title = topic.title_override || scheduleRow.topic;
        else if (!topic.title || !oldSourceTitle || topic.title === oldSourceTitle) topic.title = scheduleRow.topic;
        topic.derived_title = scheduleRow.topic;
      }
    }
    state.assessment_matrix[index].topic_slot = index + 1;
    state.assessment_matrix[index].source_week = topic.source_week;
    state.assessment_matrix[index].topic_title = topic.title;
    state.blueprint_written[index].topic_slot = index + 1;
    state.blueprint_written[index].source_week = topic.source_week;
    state.blueprint_written[index].topic_title = topic.title;
  });

  if (state.course_info.coordinator_name.trim() && !state.course_report.instructors[0].name.trim()) {
    state.course_report.instructors[0].name = state.course_info.coordinator_name;
  }

  state.assessments = state.assessments.map((row) => ({
    ...row,
    timing: row.timing || ASSESSMENT_TIMING_BY_KEY[row.key] || "",
    marks: row.max_marks !== undefined ? row.max_marks : row.marks || (row.percentage.trim() ? formatNumber(toNumber(row.percentage), 1) : ""),
  }));
  const syncedAssessmentsByKey = new Map(state.assessments.map((row) => [row.key, row]));
  const previousReports = state.course_report.assessments;
  const activeActivities = state.assessments.filter((row) => !row.archived);
  const orderedActivities = [...previousReports.flatMap((row) => {const activity = activeActivities.find((item) => item.key === (REPORT_ASSESSMENT_SOURCE_KEYS[row.key] ?? row.key)); return activity ? [activity] : [];}), ...activeActivities.filter((activity) => !previousReports.some((row) => (REPORT_ASSESSMENT_SOURCE_KEYS[row.key] ?? row.key) === activity.key))];
  state.course_report.assessments = orderedActivities.map((activity) => {
    const row = previousReports.find((item) => (REPORT_ASSESSMENT_SOURCE_KEYS[item.key] ?? item.key) === activity.key) ?? {key: activity.key, label: activity.label, date: "", marks: "", questions: "", clo_indexes: []};
    const sourceKey = REPORT_ASSESSMENT_SOURCE_KEYS[row.key] ?? row.key;
    const sourceAssessment = syncedAssessmentsByKey.get(sourceKey);
    if (!sourceAssessment) {
      return row;
    }
    return {
      ...row,
      label: sourceAssessment.label,
      date: sourceAssessment.timing,
      marks: sourceAssessment.marks,
    };
  });

  // Stable IDs are authoritative once present. Indices remain a legacy/template projection.
  const cloIndexById=new Map(state.clos.map((clo,index)=>[clo.id,index]));
  for(const topics of [state.teaching_matrix,state.assessment_matrix,state.blueprint_written]) for(const topic of topics) for(const row of topic.rows){
    if(typeof row.clo_id === "string" && row.clo_id){
      row.clo_index=cloIndexById.get(row.clo_id) ?? null;
    } else if(row.clo_index!==null && state.clos[row.clo_index]?.id){
      row.clo_id=state.clos[row.clo_index].id;
    }
  }
  state.course_report.assessments.forEach((row)=>{
    if(Array.isArray(row.clo_ids)) row.clo_indexes=row.clo_ids.flatMap((id)=>{const index=cloIndexById.get(id);return index===undefined?[]:[index];});
    else if(row.clo_indexes.length) row.clo_ids=row.clo_indexes.flatMap((index)=>state.clos[index]?.id?[state.clos[index].id!]:[]);
  });

  const completed = toNumber(state.course_report.students_completed);
  const passed = toNumber(state.course_report.students_passed);
  const started = toNumber(state.course_report.students_started);
  const feedback_count = toNumber(state.course_report.feedback_count);

  state.course_report.students_failed = state.course_report.students_completed.trim() && state.course_report.students_passed.trim() ? formatNumber(Math.max(completed - passed, 0)) : "";
  const pct_success = completed > 0 ? (passed / completed) * 100 : 0;
  state.course_report.pct_success = completed > 0 ? formatNumber(pct_success, 1) : "";
  state.course_report.pct_failure = completed > 0 ? formatNumber(Math.max(100 - pct_success, 0), 1) : "";
  state.course_report.feedback_percentage = formatNumber(
    started > 0 ? (feedback_count / started) * 100 : 0,
    1,
  );

  GRADE_KEYS.forEach((key) => {
    const count = toNumber(state.course_report.grade_counts[key]);
    // Preserve invalid draft input for correction instead of rounding or erasing it.
    state.course_report.grade_pcts[key] = formatNumber(completed > 0 ? (count / completed) * 100 : 0, 1);
  });

  return state;
}

export function assessmentTotal(state: FullCourseData): number {
  return state.assessments.filter((row) => !row.archived).reduce((total, row) => total + toNumber(row.percentage), 0);
}

export function assessmentGroupTotal(state: FullCourseData, keys: string[]): number {
  return state.assessments.reduce((total, row) => {
    if (row.archived || !keys.includes(row.category || row.key)) {
      return total;
    }
    return total + toNumber(row.percentage);
  }, 0);
}

export function midtermTotal(state: FullCourseData): number {
  return assessmentGroupTotal(state, ["midterm"]);
}

export function finalGroupTotal(state: FullCourseData): number {
  return assessmentGroupTotal(state, ["final_written"]);
}

export function remainingAssessmentGroupTotal(state: FullCourseData): number {
  return assessmentGroupTotal(state, [
    "exam1",
    "exam2",
    "final_practical",
    "final_oral",
    "assignments",
    "field_training",
    "other", "coursework", "practical", "oral",
  ]);
}

export function gradeTotal(state: FullCourseData): number {
  return GRADE_KEYS.reduce((total, key) => total + toNumber(state.course_report.grade_counts[key]), 0);
}

export function academicYearOptions(saved = ""): string[] {
  const current = new Date().getFullYear();
  return Array.from(new Set([saved, ...Array.from({ length: 4 }, (_, index) => {
    const start = current - 2 + index;
    return `${start}/${start + 1}`;
  })].filter(Boolean)));
}

export function loadImportedState(raw: string): FullCourseData {
  if (new TextEncoder().encode(raw).length > 2 * 1024 * 1024) throw new Error("Course import exceeds the 2 MB limit.");
  const parsed: unknown = JSON.parse(raw);
  const legacyCourse = isRecord(parsed) && String(parsed.version) === "1" && Array.isArray(parsed.clos) && parsed.clos.some((row) => isRecord(row) && typeof row.clo_code === "string") && Array.isArray(parsed.assessments) && ["teaching_matrix", "assessment_matrix", "blueprint_written"].some((key) => Array.isArray(parsed[key]));
  if (!isRecord(parsed) || (!legacyCourse && (!isRecord(parsed.course_info) || !Array.isArray(parsed.clos) || !Array.isArray(parsed.schedule) || !Array.isArray(parsed.assessments)))) throw new Error("Invalid course file: course_info, clos, schedule and assessments are required.");
  if (parsed.version && !["1", "2"].includes(String(parsed.version))) throw new Error("Unsupported course file version.");
  for (const field of ["clos", "schedule", "assessments", "course_matrix", "teaching_matrix", "assessment_matrix", "blueprint_written", "assessment_topics"]) {
    if (parsed[field] !== undefined && (!Array.isArray(parsed[field]) || !(parsed[field] as unknown[]).every(isRecord))) throw new Error(`Invalid course section: ${field}.`);
  }
  if (parsed.examinations !== undefined) {
    if (!Array.isArray(parsed.examinations) || !parsed.examinations.every((exam) => isRecord(exam) && ["id", "assessment_key", "title", "date", "duration_minutes", "policy_reference"].every((key) => typeof exam[key] === "string") && Array.isArray(exam.questions) && exam.questions.every((question: unknown) => isRecord(question) && ["id", "topic_id", "identifier", "marks", "format", "cognitive_level"].every((key) => typeof question[key] === "string") && Array.isArray(question.clo_ids) && question.clo_ids.every((id: unknown) => typeof id === "string")))) throw new Error("Invalid examination blueprint structure.");
  }
  if (parsed.timetable !== undefined && (!Array.isArray(parsed.timetable) || !parsed.timetable.every((row) => isRecord(row) && ["id", "day", "start_time", "end_time", "room", "section", "instructor"].every((key) => typeof row[key] === "string")))) throw new Error("Invalid Semester Schedule structure.");
  return syncComputedState(parsed as unknown as FullCourseData);
}
