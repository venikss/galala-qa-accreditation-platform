import { FullCourseData } from "../types/course";
import { syncComputedState } from "./derive";

export interface CatalogOption {
  value: string;
  label: string;
}

export interface CatalogCourseRecord {
  id: string;
  label: string;
  program_id: string;
  course_code: string;
  course_name: string;
  faculty?: string;
  department?: string;
  university?: string;
  academic_program?: string;
  academic_level?: string;
  semester?: string;
  course_type?: string;
  requirement_category?: string;
  credit_hours?: string;
  weekly_theoretical_hours?: string;
  weekly_practical_hours?: string;
  weekly_other_hours?: string;
  weekly_total_hours?: string;
  prerequisites?: string;
  qualification_outcomes?: string[];
  qualification_outcome_source_codes?: string[];
  source?: string;
  plan_sections?: string[];
  tracks?: string[];
}

export interface CatalogProgramStandardCode {
  key: string;
  label: string;
  description?: string;
  sourceCode?: string;
}

export interface CatalogProgramStandardGroup {
  key: string;
  label: string;
  codes: CatalogProgramStandardCode[];
}

export interface CatalogProgramRecord {
  id: string;
  name: string;
  faculty: string;
  department: string;
  university: string;
  totalCreditHours?: string;
  academicLevelsCount?: string;
  trackNames?: string[];
  standards: CatalogProgramStandardGroup[];
  missingStandardDescriptions?: string[];
}

export interface CatalogProgramOutcomeOption {
  value: string;
  label: string;
  description: string;
  groupLabel: string;
  sourceCode: string;
}

export interface CatalogData {
  version: number;
  sources: string[];
  supplementalSources?: string[];
  faculties: CatalogOption[];
  departments: CatalogOption[];
  academicPrograms: CatalogOption[];
  programs: CatalogProgramRecord[];
  courses: CatalogCourseRecord[];
}

const EMPTY_CATALOGS: CatalogData = {
  version: 3,
  sources: [],
  faculties: [],
  departments: [],
  academicPrograms: [],
  programs: [],
  courses: [],
};

let catalogRequest: Promise<CatalogData> | null = null;

export function emptyCatalogData(): CatalogData {
  return structuredClone(EMPTY_CATALOGS);
}

export async function loadCatalogData(): Promise<CatalogData> {
  if (!catalogRequest) {
    catalogRequest = fetch("/catalogs.json")
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`Catalog request failed with status ${response.status}`);
        }
        return (await response.json()) as CatalogData;
      })
      .then((catalogs) => ({
        ...EMPTY_CATALOGS,
        ...catalogs,
        faculties: catalogs.faculties ?? [],
        departments: catalogs.departments ?? [],
        academicPrograms: catalogs.academicPrograms ?? [],
        programs: catalogs.programs ?? [],
        courses: catalogs.courses ?? [],
      }));
  }
  return catalogRequest;
}

export function resetCatalogCache() {
  catalogRequest = null;
}

export function applyCatalogCourseSelection(
  state: FullCourseData,
  course: CatalogCourseRecord,
): FullCourseData {
  const next = structuredClone(state);
  next.course_info.course_name = course.course_name;
  next.course_info.course_code = course.course_code;
  next.course_info.department = course.department || next.course_info.department;
  next.course_info.faculty = course.faculty || next.course_info.faculty;
  next.course_info.university = course.university || next.course_info.university;
  next.course_info.academic_program = course.academic_program || next.course_info.academic_program;
  next.course_info.academic_level = course.academic_level || next.course_info.academic_level;
  next.course_info.semester = next.course_info.semester || course.semester || "";
  next.course_info.course_type = course.course_type || next.course_info.course_type;
  return syncComputedState(next);
}

export function findCatalogCourse(catalogs: CatalogData, state: FullCourseData): CatalogCourseRecord | undefined {
  return catalogs.courses.find(
    (course) =>
      course.course_code === state.course_info.course_code &&
      course.academic_program === state.course_info.academic_program &&
      (!state.course_info.course_name || course.course_name === state.course_info.course_name),
  );
}

export function findCatalogProgram(catalogs: CatalogData, programName: string): CatalogProgramRecord | undefined {
  return catalogs.programs.find((program) => program.name === programName);
}

export function programOutcomeOptions(program?: CatalogProgramRecord): CatalogProgramOutcomeOption[] {
  if (!program) {
    return [];
  }
  return program.standards.flatMap((group) =>
    group.codes.map((code) => ({
      value: code.label,
      label: `${code.label}${code.sourceCode ? ` (${code.sourceCode})` : ""} - ${code.description || group.label}`,
      description: code.description || "",
      groupLabel: group.label,
      sourceCode: code.sourceCode || "",
    })),
  );
}

export function programOutcomeDescription(program: CatalogProgramRecord | undefined, poCode: string): string {
  if (!program || !poCode) {
    return "";
  }
  for (const group of program.standards) {
    const match = group.codes.find((code) => code.label === poCode);
    if (match) {
      return match.description || "";
    }
  }
  return "";
}

export function filterProgramStandardsByCodes(
  program: CatalogProgramRecord | undefined,
  selectedCodes: string[],
): CatalogProgramStandardGroup[] {
  if (!program) {
    return [];
  }

  const normalizedCodes = new Set(selectedCodes.map((code) => code.trim().toUpperCase()).filter(Boolean));
  if (!normalizedCodes.size) {
    return [];
  }

  return program.standards
    .map((group) => ({
      ...group,
      codes: group.codes.filter((code) => normalizedCodes.has(code.label.trim().toUpperCase())),
    }))
    .filter((group) => group.codes.length > 0);
}

export function applyProgramOutcomeSelection(
  state: FullCourseData,
  rowIndex: number,
  program: CatalogProgramRecord | undefined,
  poCode: string,
): FullCourseData {
  const next = structuredClone(state);
  const oldPrimary = next.clos[rowIndex].po_code;
  next.clos[rowIndex].po_code = poCode;
  next.clos[rowIndex].po_text = programOutcomeDescription(program, poCode);
  const links = (next.clos[rowIndex].plo_links || []).filter((link) => link.code !== oldPrimary && link.code !== poCode);
  next.clos[rowIndex].plo_links = poCode ? [{code: poCode, text: next.clos[rowIndex].po_text, source_revision: next.sources?.program_revision}, ...links] : links;
  return syncComputedState(next);
}

/** Compatibility API: opening a page must not rewrite pinned academic wording. */
export function syncProgramOutcomeTexts(state: FullCourseData, _program: CatalogProgramRecord | undefined): FullCourseData { return state; }
