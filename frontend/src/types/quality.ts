export type QAInputMode = "form" | "upload" | "hybrid" | "generated" | "link";
export type QAIndicatorStatus = "missing" | "in-progress" | "ready" | "verified";

export interface QARequirementDefinition {
  id: string;
  labelAr: string;
  labelEn: string;
  inputMode: QAInputMode;
  required: boolean;
  repeatable: boolean;
  timeScope?: "current-year" | "three-years" | "five-years";
  allowedFileTypes?: string[];
}

export interface QAIndicatorDefinition {
  id: string;
  code: string;
  order: number;
  titleAr: string;
  titleEn: string;
  guidanceAr: string[];
  guidanceEn: string[];
  requirements: QARequirementDefinition[];
  linkedModules: string[];
  sourceReference: string;
}

export interface QAStandardDefinition {
  id: string;
  code: string;
  order: number;
  titleAr: string;
  titleEn: string;
  indicators: QAIndicatorDefinition[];
}

export interface QAFramework {
  id: string;
  type: "program" | "institutional";
  version: string;
  titleAr: string;
  titleEn: string;
  source: string;
  verificationSources?: string[];
  standardCount: number;
  indicatorCount: number;
  requirementCount?: number;
  standards: QAStandardDefinition[];
}

export interface QARequirementResponse {
  notes: string;
  evidenceIds: string[];
  notApplicable: boolean;
  notApplicableReason: string;
}

export interface QAIndicatorResponse {
  indicatorId: string;
  narrative: string;
  requirements: Record<string, QARequirementResponse>;
  verifiedAt: string;
  verificationNote: string;
}

export interface QAEvidenceRecord {
  id: string;
  blobId: string;
  source: "upload" | "generated" | "course-module" | "linked";
  fileName: string;
  mimeType: string;
  size: number;
  sha256: string;
  academicYear: string;
  requirementIds: string[];
  createdAt: string;
  version: number;
}

export interface QAWorkspace {
  id: string;
  version: string;
  frameworkId: string;
  faculty: string;
  program: string;
  academicYear: string;
  verifierName: string;
  indicatorResponses: Record<string, QAIndicatorResponse>;
  evidence: Record<string, QAEvidenceRecord>;
  createdAt: string;
  updatedAt: string;
}

export function createRequirementResponse(): QARequirementResponse {
  return {
    notes: "",
    evidenceIds: [],
    notApplicable: false,
    notApplicableReason: "",
  };
}

export function createIndicatorResponse(indicator: QAIndicatorDefinition): QAIndicatorResponse {
  return {
    indicatorId: indicator.id,
    narrative: "",
    requirements: Object.fromEntries(
      indicator.requirements.map((requirement) => [requirement.id, createRequirementResponse()]),
    ),
    verifiedAt: "",
    verificationNote: "",
  };
}

export function createQAWorkspace(framework: QAFramework): QAWorkspace {
  const now = new Date().toISOString();
  return {
    id: `default-${framework.type}-workspace`,
    version: "1",
    frameworkId: framework.id,
    faculty: "Faculty of Computer Science and Engineering",
    program: "",
    academicYear: "",
    verifierName: "",
    indicatorResponses: Object.fromEntries(
      framework.standards.flatMap((standard) =>
        standard.indicators.map((indicator) => [indicator.id, createIndicatorResponse(indicator)]),
      ),
    ),
    evidence: {},
    createdAt: now,
    updatedAt: now,
  };
}

export function findQAIndicator(framework: QAFramework, indicatorId: string) {
  for (const standard of framework.standards) {
    const indicator = standard.indicators.find((item) => item.id === indicatorId);
    if (indicator) {
      return { standard, indicator };
    }
  }
  return undefined;
}

export function indicatorStatus(
  framework: QAFramework,
  workspace: QAWorkspace,
  indicatorId: string,
): QAIndicatorStatus {
  const found = findQAIndicator(framework, indicatorId);
  const response = workspace.indicatorResponses[indicatorId];
  if (!found || !response) {
    return "missing";
  }

  const required = found.indicator.requirements.filter((requirement) => requirement.required);
  const satisfied = required.filter((requirement) => {
    const value = response.requirements[requirement.id];
    if (!value) {
      return false;
    }
    if (value.notApplicable) {
      return Boolean(value.notApplicableReason.trim());
    }
    if (value.evidenceIds.length > 0) {
      return true;
    }
    return requirement.inputMode !== "generated" && Boolean(value.notes.trim());
  }).length;

  const hasAnyContent =
    Boolean(response.narrative.trim()) ||
    Object.values(response.requirements).some(
      (value) =>
        Boolean(value.notes.trim()) ||
        value.evidenceIds.length > 0 ||
        value.notApplicable ||
        Boolean(value.notApplicableReason.trim()),
    );

  if (required.length > 0 && satisfied === required.length) {
    return response.verifiedAt ? "verified" : "ready";
  }
  return hasAnyContent ? "in-progress" : "missing";
}

export function standardProgress(
  framework: QAFramework,
  workspace: QAWorkspace,
  standard: QAStandardDefinition,
) {
  if (!standard.indicators.length) {
    return 0;
  }
  const completed = standard.indicators.filter((indicator) => {
    const status = indicatorStatus(framework, workspace, indicator.id);
    return status === "ready" || status === "verified";
  }).length;
  return completed / standard.indicators.length;
}
