import { describe, expect, it } from "vitest";

import {
  applyCatalogCourseSelection,
  applyProgramOutcomeSelection,
  filterProgramStandardsByCodes,
  findCatalogProgram,
  programOutcomeDescription,
  programOutcomeOptions,
  syncProgramOutcomeTexts,
  type CatalogData,
} from "../utils/catalogs";
import { createDefaultState } from "../types/course";

const catalogs: CatalogData = {
  version: 2,
  sources: ["AIE Program Specification 2026.pdf"],
  faculties: [],
  departments: [],
  academicPrograms: [],
  programs: [
    {
      id: "aie",
      name: "Artificial Intelligence Engineering Program",
      faculty: "Faculty of Computer Science & Engineering",
      department: "Department of Artificial Intelligence Science & Engineering",
      university: "Galala University",
      standards: [
        {
          key: "a",
          label: "Knowledge & Understanding",
          codes: [{ key: "a1", label: "A1", description: "Explain AI concepts." }],
        },
      ],
    },
  ],
  courses: [
    {
      id: "AIE111::aie",
      label: "AIE111 - Artificial Intelligence (Artificial Intelligence Engineering Program)",
      program_id: "aie",
      course_code: "AIE111",
      course_name: "Artificial Intelligence",
      faculty: "Faculty of Computer Science & Engineering",
      department: "Department of Artificial Intelligence Science & Engineering",
      university: "Galala University",
      academic_program: "Artificial Intelligence Engineering Program",
      academic_level: "Level 2",
      semester: "Fall",
      course_type: "Compulsory",
    },
  ],
};

describe("catalog helpers", () => {
  it("applies course selection to the shared course info state", () => {
    const next = applyCatalogCourseSelection(createDefaultState(), catalogs.courses[0]);

    expect(next.course_info.course_code).toBe("AIE111");
    expect(next.course_info.course_name).toBe("Artificial Intelligence");
    expect(next.course_info.academic_program).toBe("Artificial Intelligence Engineering Program");
    expect(next.course_info.academic_level).toBe("Level 2");
    expect(next.course_info.semester).toBe("Fall");
    expect(next.course_info.course_type).toBe("Compulsory");
  });

  it("finds the embedded program record for standards lookup", () => {
    const program = findCatalogProgram(catalogs, "Artificial Intelligence Engineering Program");

    expect(program?.standards[0].codes[0].label).toBe("A1");
  });

  it("builds program outcome options and auto-fills the matching PO text", () => {
    const program = findCatalogProgram(catalogs, "Artificial Intelligence Engineering Program");
    const options = programOutcomeOptions(program);

    expect(options[0].value).toBe("A1");
    expect(programOutcomeDescription(program, "A1")).toBe("Explain AI concepts.");

    const next = applyProgramOutcomeSelection(createDefaultState(), 0, program, "A1");
    expect(next.clos[0].po_code).toBe("A1");
    expect(next.clos[0].po_text).toBe("Explain AI concepts.");
  });

  it("preserves pinned PO wording until an explicit source selection", () => {
    const program = findCatalogProgram(catalogs, "Artificial Intelligence Engineering Program");
    const state = createDefaultState();
    state.clos[0].po_code = "A1";
    state.clos[0].po_text = "";

    const next = syncProgramOutcomeTexts(state, program);

    expect(next.clos[0].po_text).toBe("");
    expect(applyProgramOutcomeSelection(state, 0, program, "A1").clos[0].po_text).toBe("Explain AI concepts.");
  });

  it("filters program standards down to the selected PO codes", () => {
    const program = findCatalogProgram(catalogs, "Artificial Intelligence Engineering Program");

    const groups = filterProgramStandardsByCodes(program, ["A1", "B1"]);

    expect(groups).toHaveLength(1);
    expect(groups[0].codes.map((code) => code.label)).toEqual(["A1"]);
  });
});

it("keeps a primary outcome in the unified link list when adding other outcomes",()=>{const state=createDefaultState();state.clos[0].po_code="P0";state.clos[0].po_text="Prior primary";state.clos[0].plo_links=[{code:"P0",text:"Prior primary"},{code:"P2",text:"Secondary"}];const next=applyProgramOutcomeSelection(state,0,catalogs.programs[0],"A1");expect(next.clos[0].plo_links?.map((link)=>link.code)).toEqual(["A1","P2"]);expect(next.clos[0].po_text).toBe("Explain AI concepts.");});
