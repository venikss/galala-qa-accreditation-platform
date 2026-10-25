import * as XLSX from "xlsx";

import { FullCourseData, GRADE_KEYS } from "../types/course";
import { syncComputedState } from "./derive";

const NAME_OR_ID_KEYS = ["id", "studentid", "name", "studentname"] as const;
const SCORE_COLUMN_KEYS = ["coursemark", "mark", "grade"] as const;
const STATUS_COLUMN_KEYS = ["rootstatus", "status"] as const;
const OUTCOME_COLUMN_KEYS = ["outcome"] as const;
const COMPONENT_COLUMNS = [
  { key: "midt", label: "Midterm", max: 10 },
  { key: "cwrk", label: "Coursework", max: 20 },
  { key: "prac", label: "Practical", max: 30 },
  { key: "finl", label: "Final Exam", max: 40 },
] as const;
const LINE_COMPONENT_COLUMNS = [
  { key: "midt", label: "Midterm", max: 10, color: "#18b84f" },
  { key: "cwrk", label: "Coursework", max: 20, color: "#1f3b64" },
  { key: "finl", label: "Final Exam", max: 40, color: "#d97706" },
] as const;
const MARK_BANDS = [
  { label: "Fail", min: Number.NEGATIVE_INFINITY, max: 60 },
  { label: "60-69", min: 60, max: 70 },
  { label: "70-79", min: 70, max: 80 },
  { label: "80-89", min: 80, max: 90 },
  { label: "90+", min: 90, max: Number.POSITIVE_INFINITY },
] as const;

export interface SisImportSummary {
  studentsStarted: number;
  studentsCompleted: number;
  studentsAbsent: number;
  studentsPassed: number;
  gradeCounts: Record<(typeof GRADE_KEYS)[number], string>;
  overallAverage: number | null;
  studentMarks: number[];
  componentLineSeries: Array<{
    key: string;
    label: string;
    max: number;
    color: string;
    values: number[];
  }>;
  markBands: Array<{ label: string; count: number }>;
  componentAverages: Array<{ key: string; label: string; average: number; max: number }>;
}

export class SisImportError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SisImportError";
  }
}

function normalizeHeader(value: unknown): string {
  return String(value ?? "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "");
}

function toFiniteNumber(value: unknown): number | null {
  if (value === null || value === undefined || value === "") {
    return null;
  }
  const number = Number(String(value).trim());
  return Number.isFinite(number) ? number : null;
}

function pickRowValue(row: Record<string, unknown>, keys: readonly string[]): unknown {
  for (const key of keys) {
    if (key in row) {
      return row[key];
    }
  }
  return undefined;
}

function gradeBucket(value: number): (typeof GRADE_KEYS)[number] | null {
  if (value >= 97) {
    return "aplus";
  }
  if (value >= 89) {
    return "a";
  }
  if (value >= 84) {
    return "bplus";
  }
  if (value >= 76) {
    return "b";
  }
  if (value >= 73) {
    return "cplus";
  }
  if (value >= 67) {
    return "c";
  }
  if (value >= 64) {
    return "dplus";
  }
  if (value >= 60) {
    return "d";
  }
  return null;
}

function extractStudentRows(sheet: XLSX.WorkSheet) {
  const rows = XLSX.utils.sheet_to_json<Record<string, unknown>>(sheet, {
    defval: "",
    raw: true,
  });
  if (!rows.length) {
    throw new SisImportError("The SIS workbook is empty.");
  }

  return rows
    .map((row) => {
      const normalizedEntries = Object.entries(row).map(([key, value]) => [normalizeHeader(key), value]);
      return Object.fromEntries(normalizedEntries);
    })
    .filter(
      (row) =>
        NAME_OR_ID_KEYS.some((key) => row[key]) ||
        SCORE_COLUMN_KEYS.some((key) => row[key] !== undefined && row[key] !== "") ||
        STATUS_COLUMN_KEYS.some((key) => row[key]) ||
        OUTCOME_COLUMN_KEYS.some((key) => row[key]),
    );
}

export function parseSisWorkbook(buffer: ArrayBuffer): SisImportSummary {
  const workbook = XLSX.read(buffer, { type: "array" });
  const firstSheetName = workbook.SheetNames[0];
  if (!firstSheetName) {
    throw new SisImportError("The SIS workbook does not contain any worksheets.");
  }

  const sheet = workbook.Sheets[firstSheetName];
  const rows = extractStudentRows(sheet);
  if (!rows.length) {
    throw new SisImportError("No student rows were found in the SIS workbook.");
  }

  const sampleRow = rows[0];
  const hasNameOrId = NAME_OR_ID_KEYS.some((key) => Boolean(sampleRow[key]));
  const hasGradeColumn = SCORE_COLUMN_KEYS.some((key) => key in sampleRow);
  if (!hasNameOrId || !hasGradeColumn) {
    throw new SisImportError("The SIS workbook columns do not match the expected export format.");
  }

  const counts = Object.fromEntries(GRADE_KEYS.map((key) => [key, 0])) as Record<
    (typeof GRADE_KEYS)[number],
    number
  >;
  const markBandCounts = Object.fromEntries(MARK_BANDS.map((band) => [band.label, 0])) as Record<string, number>;
  const componentValues = Object.fromEntries(
    COMPONENT_COLUMNS.map((column) => [column.key, [] as number[]]),
  ) as Record<(typeof COMPONENT_COLUMNS)[number]["key"], number[]>;
  const studentProfiles: Array<Record<string, number>> = [];
  const scoreValues: number[] = [];
  let studentsCompleted = 0;
  let studentsPassed = 0;

  rows.forEach((row) => {
    const scoreValue =
      SCORE_COLUMN_KEYS.map((key) => toFiniteNumber(row[key])).find((value) => value !== null) ?? null;
    const outcome = String(pickRowValue(row, OUTCOME_COLUMN_KEYS) ?? "")
      .trim()
      .toLowerCase();
    const status = String(pickRowValue(row, STATUS_COLUMN_KEYS) ?? "")
      .trim()
      .toLowerCase();
    const isCompleted =
      status === "completed" || outcome === "pass" || outcome === "fail" || scoreValue !== null;

    if (isCompleted) {
      studentsCompleted += 1;
    }

    if (scoreValue !== null) {
      scoreValues.push(scoreValue);
      const bucket = gradeBucket(scoreValue);
      if (bucket) {
        counts[bucket] += 1;
      }
      const markBand = MARK_BANDS.find((band) => scoreValue >= band.min && scoreValue < band.max);
      if (markBand) {
        markBandCounts[markBand.label] += 1;
      }
    }

    if (scoreValue !== null) {
      const profile: Record<string, number> = { coursemark: scoreValue };
      LINE_COMPONENT_COLUMNS.forEach((column) => {
        profile[column.key] = toFiniteNumber(row[column.key]) ?? 0;
      });
      studentProfiles.push(profile);
    }

    COMPONENT_COLUMNS.forEach((column) => {
      const componentValue = toFiniteNumber(row[column.key]);
      if (componentValue !== null) {
        componentValues[column.key].push(componentValue);
      }
    });

    if (outcome === "pass" || (!outcome && scoreValue !== null && scoreValue >= 60)) {
      studentsPassed += 1;
    }
  });

  const rankedProfiles = [...studentProfiles].sort((left, right) => (right.coursemark ?? 0) - (left.coursemark ?? 0));

  return {
    studentsStarted: rows.length,
    studentsCompleted,
    studentsAbsent: Math.max(rows.length - studentsCompleted, 0),
    studentsPassed,
    gradeCounts: Object.fromEntries(
      Object.entries(counts).map(([key, value]) => [key, String(value)]),
    ) as Record<(typeof GRADE_KEYS)[number], string>,
    overallAverage: scoreValues.length
      ? Math.round((scoreValues.reduce((sum, value) => sum + value, 0) / scoreValues.length) * 10) / 10
      : null,
    studentMarks: [...scoreValues].sort((left, right) => right - left),
    componentLineSeries: LINE_COMPONENT_COLUMNS.map((column) => ({
      key: column.key,
      label: column.label,
      max: column.max,
      color: column.color,
      values: rankedProfiles.map((profile) => profile[column.key] ?? 0),
    })),
    markBands: MARK_BANDS.map((band) => ({ label: band.label, count: markBandCounts[band.label] ?? 0 })),
    componentAverages: COMPONENT_COLUMNS.map((column) => {
      const values = componentValues[column.key];
      const average = values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0;
      return {
        key: column.key,
        label: column.label,
        average: Math.round(average * 10) / 10,
        max: column.max,
      };
    }).filter((column) => column.average > 0),
  };
}

export function applySisImport(state: FullCourseData, summary: SisImportSummary): FullCourseData {
  const next = structuredClone(state);
  next.course_report.students_started = String(summary.studentsStarted);
  next.course_report.students_completed = String(summary.studentsCompleted);
  next.course_report.students_absent = String(summary.studentsAbsent);
  next.course_report.students_passed = String(summary.studentsPassed);
  next.course_report.grade_counts = { ...summary.gradeCounts };
  return syncComputedState(next);
}
