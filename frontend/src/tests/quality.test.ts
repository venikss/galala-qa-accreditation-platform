import { describe, expect, it } from "vitest";

import {
  createQAWorkspace,
  indicatorStatus,
  QAFramework,
  standardProgress,
} from "../types/quality";

const framework: QAFramework = {
  id: "framework",
  type: "program",
  version: "1",
  titleAr: "معايير الاعتماد البرامجي",
  titleEn: "Program Accreditation Standards",
  source: "test",
  standardCount: 1,
  indicatorCount: 1,
  standards: [
    {
      id: "PROG-01",
      code: "1",
      order: 1,
      titleAr: "رسالة وإدارة البرنامج",
      titleEn: "Program Mission and Management",
      indicators: [
        {
          id: "PROG-01-01",
          code: "1.1",
          order: 1,
          titleAr: "رسالة البرنامج",
          titleEn: "Program mission",
          guidanceAr: [],
          guidanceEn: [],
          linkedModules: [],
          sourceReference: "test",
          requirements: [
            {
              id: "PROG-01-01-R01",
              labelAr: "دليل",
              labelEn: "Evidence",
              inputMode: "hybrid",
              required: true,
              repeatable: true,
            },
          ],
        },
      ],
    },
  ],
};

describe("quality assurance completion", () => {
  it("moves from missing to ready and verified based on evidence and self-verification", () => {
    const workspace = createQAWorkspace(framework);

    expect(indicatorStatus(framework, workspace, "PROG-01-01")).toBe("missing");

    workspace.indicatorResponses["PROG-01-01"].requirements["PROG-01-01-R01"].notes =
      "Approved council record attached.";
    expect(indicatorStatus(framework, workspace, "PROG-01-01")).toBe("ready");
    expect(standardProgress(framework, workspace, framework.standards[0])).toBe(1);

    workspace.indicatorResponses["PROG-01-01"].verifiedAt = "2026-07-19T10:00:00Z";
    expect(indicatorStatus(framework, workspace, "PROG-01-01")).toBe("verified");
  });

  it("requires a reason when a requirement is marked not applicable", () => {
    const workspace = createQAWorkspace(framework);
    const response = workspace.indicatorResponses["PROG-01-01"].requirements["PROG-01-01-R01"];
    response.notApplicable = true;

    expect(indicatorStatus(framework, workspace, "PROG-01-01")).toBe("in-progress");
    response.notApplicableReason = "The program has no international partnership.";
    expect(indicatorStatus(framework, workspace, "PROG-01-01")).toBe("ready");
  });
});
