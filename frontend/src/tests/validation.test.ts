import { describe, expect, it } from "vitest";

import { createDefaultState } from "../types/course";
import { syncComputedState } from "../utils/derive";
import { createEmptySupportingUploadMap } from "../utils/supportingDocuments";
import { issuesForDocument, sectionProgress, validateState } from "../utils/validation";

function minimalCourseSpecState() {
  const state = createDefaultState();
  state.course_info.course_name = "Algorithms";
  state.course_info.course_code = "CS-301";
  state.course_info.department = "Computer Science";
  state.course_info.faculty = "Engineering";
  state.course_info.semester = "Fall";
  state.course_info.academic_year = "2026/2027";
  state.course_info.course_type = "Compulsory";
  state.course_info.academic_level = "Level 3";
  state.course_info.coordinator_name = "Dr. Rana";
  state.course_info.credit_theoretical = "2";
  state.course_info.credit_practical = "1";
  state.clos[0].clo_code = "CLO1";
  state.clos[0].clo_text = "Explain asymptotic analysis.";
  state.schedule[0].topic = "Algorithm analysis";
  state.assessments[2].percentage = "10";
  state.assessments[3].percentage = "40";
  state.assessments[6].percentage = "50";
  state.resources.main_reference = "CLRS";
  return syncComputedState(state);
}

describe("validateState", () => {
  it("returns tab-aware issues for missing required fields", () => {
    const result = validateState(createDefaultState());
    const courseSpecIssues = issuesForDocument(result, "course-spec");

    expect(courseSpecIssues.length).toBeGreaterThan(0);
    expect(courseSpecIssues.some((issue) => issue.tab === "/course-info")).toBe(true);
    expect(courseSpecIssues.some((issue) => issue.tab === "/clos")).toBe(true);
    expect(result.errors["assessments.total"]).toContain("100%");
  });

  it("accepts a minimal valid course specification payload but still blocks other documents", () => {
    const result = validateState(minimalCourseSpecState());

    expect(issuesForDocument(result, "course-spec")).toHaveLength(0);
    expect(issuesForDocument(result, "course-report")).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          key: "course-report.students_started",
          tab: "/course-report",
        }),
      ]),
    );
    expect(issuesForDocument(result, "course-matrix")).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          key: "course-matrix.required",
          tab: "/course-matrix",
        }),
      ]),
    );
  });

  it("blocks generation when the required assessment split is not 10/40/50", () => {
    const state = minimalCourseSpecState();
    state.assessments[2].percentage = "8";
    state.assessments[6].percentage = "52";

    const result = validateState(syncComputedState(state));

    expect(result.errors["assessments.midterm_total"]).toContain("must equal 10%");
    expect(result.errors["assessments.remaining_group_total"]).toContain("must equal 50%");
    expect(issuesForDocument(result, "course-report")).toEqual(
      expect.arrayContaining([
        expect.objectContaining({
          key: "assessment.midterm_total",
          tab: "/assessment",
        }),
        expect.objectContaining({
          key: "assessment.remaining_group_total",
          tab: "/assessment",
        }),
      ]),
    );
  });

  it("treats only Final Written Exam as the 40% bucket", () => {
    const state = minimalCourseSpecState();
    state.assessments[3].percentage = "35";
    state.assessments[4].percentage = "5";
    state.assessments[6].percentage = "40";

    const result = validateState(syncComputedState(state));

    expect(result.errors["assessments.final_group_total"]).toContain("Final Written Exam must equal 40%");
    expect(result.errors["assessments.remaining_group_total"]).toContain("must equal 50%");
  });

  it("blocks blueprint generation when M and F totals do not match 10 and 40", () => {
    const state = minimalCourseSpecState();
    state.assessment_topics[0].source_week = 1;
    state.assessment_matrix[0].rows[0].clo_index = 0;
    state.assessment_matrix[0].rows[0].values.mcq = "1";
    state.blueprint_written[0].rows[0].clo_index = 0;
    state.blueprint_written[0].rows[0].marks.m = "8";
    state.blueprint_written[0].rows[0].marks.f = "35";

    const result = validateState(syncComputedState(state));

    expect(result.errors["blueprint.midterm_total"]).toContain("M total must equal 10");
    expect(result.errors["blueprint.final_total"]).toContain("F total must equal 40");
    expect(issuesForDocument(result, "blueprint-written")).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ key: "blueprint.midterm_total", tab: "/blueprint" }),
        expect.objectContaining({ key: "blueprint.final_total", tab: "/blueprint" }),
      ]),
    );
  });

  it("makes supporting-documents progress depend on actual uploads instead of always staying at 100%", () => {
    const uploads = createEmptySupportingUploadMap();
    const baseline = sectionProgress(createDefaultState(), uploads);

    expect(baseline["/supporting-documents"]).toBeCloseTo(4 / 13);

    uploads.curriculum_vitae = [new File(["cv"], "cv.pdf", { type: "application/pdf" })];
    uploads.past_exams = [new File(["exam"], "exam.docx")];

    const updated = sectionProgress(createDefaultState(), uploads);
    expect(updated["/supporting-documents"]).toBeCloseTo(6 / 13);
  });
});
