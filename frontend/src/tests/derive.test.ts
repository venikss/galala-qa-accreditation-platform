import { describe, expect, it } from "vitest";

import { createDefaultState } from "../types/course";
import { loadImportedState, syncComputedState } from "../utils/derive";

describe("syncComputedState", () => {
  it("computes totals and derived report percentages", () => {
    const state = createDefaultState();
    state.course_info.credit_theoretical = "2";
    state.course_info.credit_practical = "1";
    state.course_report.students_started = "20";
    state.course_report.students_completed = "20";
    state.course_report.students_passed = "15";
    state.course_report.feedback_count = "10";
    state.course_report.grade_counts.aplus = "5";

    const result = syncComputedState(state);

    expect(result.course_info.credit_total).toBe("3");
    expect(result.course_report.students_failed).toBe("5");
    expect(result.course_report.pct_success).toBe("75");
    expect(result.course_report.feedback_percentage).toBe("50");
    expect(result.course_report.grade_pcts.aplus).toBe("25");
  });

  it("supports export-import round trips", () => {
    const state = createDefaultState();
    state.course_info.course_name = "Algorithms";
    state.schedule[0].topic = "Algorithm analysis";
    state.assessment_topics[0].source_week = 1;

    const exported = JSON.stringify(syncComputedState(state));
    const imported = loadImportedState(exported);

    expect(imported.course_info.course_name).toBe("Algorithms");
    expect(imported.assessment_matrix[0].topic_title).toBe("Algorithm analysis");
  });

  it("keeps course report assessment timing and marks aligned with Assessment Methods", () => {
    const state = createDefaultState();
    state.assessments.find((row) => row.key === "exam1")!.percentage = "10";
    state.assessments.find((row) => row.key === "field_training")!.timing = "Week 12";
    state.assessments.find((row) => row.key === "field_training")!.percentage = "10";
    state.assessments.find((row) => row.key === "assignments")!.percentage = "20";
    state.course_report.assessments[0].date = "Wrong date";
    state.course_report.assessments[0].marks = "999";
    state.course_report.assessments[6].date = "Wrong field training date";
    state.course_report.assessments[6].marks = "999";
    state.course_report.assessments[7].date = "Wrong project date";
    state.course_report.assessments[7].marks = "999";

    const result = syncComputedState(state);

    expect(result.course_report.assessments[0].date).toBe("Week 5");
    expect(result.course_report.assessments[0].marks).toBe("10");
    expect(result.course_report.assessments[6].date).toBe("Week 12");
    expect(result.course_report.assessments[6].marks).toBe("10");
    expect(result.course_report.assessments[7].date).toBe("Throughout semester");
    expect(result.course_report.assessments[7].marks).toBe("20");
  });

  it("prefills default assessment timing and derives marks from percentage", () => {
    const state = createDefaultState();
    state.assessments.find((row) => row.key === "midterm")!.percentage = "10";
    state.assessments.find((row) => row.key === "other")!.percentage = "7.5";

    const result = syncComputedState(state);

    expect(result.assessments.find((row) => row.key === "exam1")!.timing).toBe("Week 5");
    expect(result.assessments.find((row) => row.key === "midterm")!.timing).toBe("Week 10");
    expect(result.assessments.find((row) => row.key === "midterm")!.marks).toBe("10");
    expect(result.assessments.find((row) => row.key === "other")!.marks).toBe("7.5");
  });

  it("prefills the first course report instructor name from the course coordinator when blank", () => {
    const state = createDefaultState();
    state.course_info.coordinator_name = "Dr. Rana";

    const result = syncComputedState(state);

    expect(result.course_report.instructors[0].name).toBe("Dr. Rana");
  });

  it("upgrades legacy manual ILO fields and missing midterm rows from older JSON", () => {
    const imported = loadImportedState(
      JSON.stringify({
        version: "1",
        clos: [{ clo_code: "CLO1", clo_text: "Explain asymptotic analysis." }],
        assessments: [
          { key: "exam1", percentage: "5" },
          { key: "exam2", percentage: "5" },
          { key: "final_written", percentage: "40" },
          { key: "assignments", percentage: "50" },
        ],
        teaching_matrix: [
          {
            rows: [{ ilo_code: "CLO1", methods: { m1: true } }],
          },
        ],
        assessment_matrix: [
          {
            rows: [{ ilo_text: "Explain asymptotic analysis.", values: { mcq: "2" } }],
          },
        ],
        blueprint_written: [
          {
            rows: [{ ilo_text: "Explain asymptotic analysis.", num_lectures: "2" }],
          },
        ],
        course_report: {
          assessments: [{ key: "exam1", clos: "CLO1" }],
        },
      }),
    );

    expect(imported.assessments.find((row) => row.key === "midterm")?.percentage).toBe("");
    expect(imported.teaching_matrix[0].rows[0].clo_index).toBe(0);
    expect(imported.assessment_matrix[0].rows[0].clo_index).toBe(0);
    expect(imported.blueprint_written[0].rows[0].clo_index).toBe(0);
    expect(imported.course_report.assessments[0].clo_indexes).toEqual([0]);
  });
});
