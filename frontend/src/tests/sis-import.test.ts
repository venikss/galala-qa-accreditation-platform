import * as XLSX from "xlsx";
import { describe, expect, it } from "vitest";

import { createDefaultState } from "../types/course";
import { applySisImport, parseSisWorkbook } from "../utils/sisImport";

function workbookBuffer(rows: Array<Record<string, string | number>>) {
  const sheet = XLSX.utils.json_to_sheet(rows);
  const workbook = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(workbook, sheet, "Grades");
  return XLSX.write(workbook, { type: "array", bookType: "xlsx" }) as ArrayBuffer;
}

describe("parseSisWorkbook", () => {
  it("maps SIS grade exports into report totals and compressed grade buckets", () => {
    const summary = parseSisWorkbook(
      workbookBuffer([
        { ID: "2231", Name: "Student A", Mark: 98, Grade: 98, Outcome: "Pass" },
        { ID: "2232", Name: "Student B", Mark: 90, Grade: 90, Outcome: "Pass" },
        { ID: "2233", Name: "Student C", Mark: 82, Grade: 82, Outcome: "Pass" },
        { ID: "2234", Name: "Student D", Mark: 58, Grade: 58, Outcome: "Fail" },
        { ID: "2235", Name: "Student E", Mark: "", Grade: "", Outcome: "" },
      ]),
    );

    expect(summary.studentsStarted).toBe(5);
    expect(summary.studentsCompleted).toBe(4);
    expect(summary.studentsAbsent).toBe(1);
    expect(summary.studentsPassed).toBe(3);
    expect(summary.gradeCounts.aplus).toBe("1");
    expect(summary.gradeCounts.a).toBe("1");
    expect(summary.gradeCounts.b).toBe("1");
    expect(summary.gradeCounts.d).toBe("0");
    expect(summary.overallAverage).toBe(82);
    expect(summary.studentMarks).toEqual([98, 90, 82, 58]);
    expect(summary.markBands.find((band) => band.label === "90+")?.count).toBe(2);
    expect(summary.componentAverages).toEqual([]);

    const state = applySisImport(createDefaultState(), summary);

    expect(state.course_report.students_failed).toBe("1");
    expect(state.course_report.pct_success).toBe("75");
    expect(state.course_report.grade_pcts.aplus).toBe("25");
  });

  it("supports the real SIS .xls column layout with course mark and completed failures", () => {
    const summary = parseSisWorkbook(
      workbookBuffer([
        {
          Select: "",
          Name: "Student A",
          ID: "2231",
          "Root Status": "Completed",
          "Course Mark": 72,
          Grade: 72,
          Outcome: "Pass",
          TWRK: 41,
          MIDT: 4,
          CWRK: 17,
          PRAC: 20,
          FINL: 31,
          FINX: 31,
        },
        {
          Select: "",
          Name: "Student B",
          ID: "2232",
          "Root Status": "Completed",
          "Course Mark": 0,
          Grade: "FA",
          Outcome: "Fail",
          TWRK: 0,
          MIDT: 0,
          CWRK: 0,
          PRAC: 0,
          FINL: 0,
          FINX: 0,
        },
        {
          Select: "",
          Name: "Student C",
          ID: "2233",
          "Root Status": "",
          "Course Mark": "",
          Grade: "",
          Outcome: "",
          TWRK: "",
          MIDT: "",
          CWRK: "",
          PRAC: "",
          FINL: "",
          FINX: "",
        },
      ]),
    );

    expect(summary.studentsStarted).toBe(3);
    expect(summary.studentsCompleted).toBe(2);
    expect(summary.studentsAbsent).toBe(1);
    expect(summary.studentsPassed).toBe(1);
    expect(summary.gradeCounts.c).toBe("1");
    expect(summary.gradeCounts.aplus).toBe("0");
    expect(summary.overallAverage).toBe(36);
    expect(summary.studentMarks).toEqual([72, 0]);
    expect(summary.markBands.find((band) => band.label === "70-79")?.count).toBe(1);
    expect(summary.componentAverages.find((component) => component.key === "midt")?.average).toBe(2);
    expect(summary.componentAverages.find((component) => component.key === "finl")?.average).toBe(15.5);
  });
});
