import {
  createContext,
  ReactNode,
  useContext,
  useEffect,
  useState,
} from "react";

import {
  createIndicatorResponse,
  createQAWorkspace,
  findQAIndicator,
  QAEvidenceRecord,
  QAFramework,
  QARequirementResponse,
  QAWorkspace,
} from "../types/quality";
import {
  deleteEvidenceBlob,
  loadQAWorkspace,
  saveEvidenceBlob,
  saveQAWorkspace,
} from "../utils/qaStorage";

type QAFrameworkType = "program" | "institutional";

const FRAMEWORK_TYPE_STORAGE_KEY = "galala-qa-framework-type";

function workspaceId(frameworkType: QAFrameworkType) {
  return `default-${frameworkType}-workspace`;
}

interface QAWorkspaceContextValue {
  frameworkType: QAFrameworkType;
  framework: QAFramework | null;
  workspace: QAWorkspace | null;
  loading: boolean;
  error: string;
  switchFramework: (frameworkType: QAFrameworkType) => void;
  updateMetadata: (field: "faculty" | "program" | "academicYear" | "verifierName", value: string) => void;
  updateNarrative: (indicatorId: string, value: string) => void;
  updateRequirement: (
    indicatorId: string,
    requirementId: string,
    patch: Partial<QARequirementResponse>,
  ) => void;
  addEvidence: (indicatorId: string, requirementId: string, files: FileList | File[]) => Promise<void>;
  removeEvidence: (indicatorId: string, requirementId: string, evidenceId: string) => Promise<void>;
  verifyIndicator: (indicatorId: string, note: string) => void;
  clearVerification: (indicatorId: string) => void;
}

const QAWorkspaceContext = createContext<QAWorkspaceContextValue | null>(null);

function normalizeWorkspace(framework: QAFramework, source: QAWorkspace): QAWorkspace {
  const base = createQAWorkspace(framework);
  const indicatorResponses = { ...source.indicatorResponses };
  framework.standards.forEach((standard) => {
    standard.indicators.forEach((indicator) => {
      const existing = indicatorResponses[indicator.id];
      if (!existing) {
        indicatorResponses[indicator.id] = createIndicatorResponse(indicator);
        return;
      }
      indicator.requirements.forEach((requirement) => {
        existing.requirements[requirement.id] ??= {
          notes: "",
          evidenceIds: [],
          notApplicable: false,
          notApplicableReason: "",
        };
      });
    });
  });
  return {
    ...base,
    ...source,
    indicatorResponses,
    evidence: source.evidence ?? {},
    frameworkId: framework.id,
  };
}

function randomId(prefix: string) {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `${prefix}-${crypto.randomUUID()}`;
  }
  return `${prefix}-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

async function sha256(file: File) {
  if (typeof crypto === "undefined" || !crypto.subtle) {
    return `${file.name}:${file.size}:${file.lastModified}`;
  }
  const bytes = await file.arrayBuffer();
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), (value) => value.toString(16).padStart(2, "0")).join("");
}

export function QAWorkspaceProvider({ children }: { children: ReactNode }) {
  const [frameworkType, setFrameworkType] = useState<QAFrameworkType>(() => {
    const saved = window.localStorage.getItem(FRAMEWORK_TYPE_STORAGE_KEY);
    return saved === "institutional" ? "institutional" : "program";
  });
  const [framework, setFramework] = useState<QAFramework | null>(null);
  const [workspace, setWorkspace] = useState<QAWorkspace | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    setFramework(null);
    setWorkspace(null);
    fetch(`/api/qa/frameworks/${frameworkType}`)
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`Framework request failed with status ${response.status}.`);
        }
        return (await response.json()) as QAFramework;
      })
      .then(async (loadedFramework) => {
        const saved = await loadQAWorkspace(workspaceId(frameworkType));
        if (!active) {
          return;
        }
        setFramework(loadedFramework);
        setWorkspace(saved ? normalizeWorkspace(loadedFramework, saved) : createQAWorkspace(loadedFramework));
      })
      .catch((reason: unknown) => {
        if (active) {
          setError(reason instanceof Error ? reason.message : "Could not load the QA framework.");
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [frameworkType]);

  useEffect(() => {
    if (!workspace || !framework) {
      return;
    }
    const timer = window.setTimeout(() => {
      void saveQAWorkspace({ ...workspace, updatedAt: new Date().toISOString() });
    }, 500);
    return () => window.clearTimeout(timer);
  }, [framework, workspace]);

  function mutateWorkspace(update: (current: QAWorkspace) => QAWorkspace) {
    setWorkspace((current) => {
      if (!current) {
        return current;
      }
      return { ...update(current), updatedAt: new Date().toISOString() };
    });
  }

  function invalidateIndicator(current: QAWorkspace, indicatorId: string) {
    const response = current.indicatorResponses[indicatorId];
    if (response?.verifiedAt) {
      response.verifiedAt = "";
      response.verificationNote = "";
    }
  }

  const value: QAWorkspaceContextValue = {
    frameworkType,
    framework,
    workspace,
    loading,
    error,
    switchFramework: (nextFrameworkType) => {
      window.localStorage.setItem(FRAMEWORK_TYPE_STORAGE_KEY, nextFrameworkType);
      setFrameworkType(nextFrameworkType);
    },
    updateMetadata: (field, fieldValue) => {
      mutateWorkspace((current) => ({ ...current, [field]: fieldValue }));
    },
    updateNarrative: (indicatorId, narrative) => {
      mutateWorkspace((current) => {
        const next = structuredClone(current);
        next.indicatorResponses[indicatorId].narrative = narrative;
        invalidateIndicator(next, indicatorId);
        return next;
      });
    },
    updateRequirement: (indicatorId, requirementId, patch) => {
      mutateWorkspace((current) => {
        const next = structuredClone(current);
        const response = next.indicatorResponses[indicatorId].requirements[requirementId];
        next.indicatorResponses[indicatorId].requirements[requirementId] = { ...response, ...patch };
        invalidateIndicator(next, indicatorId);
        return next;
      });
    },
    addEvidence: async (indicatorId, requirementId, fileValues) => {
      if (!framework || !workspace || !findQAIndicator(framework, indicatorId)) {
        return;
      }
      const files = Array.from(fileValues);
      const additions: QAEvidenceRecord[] = [];
      for (const file of files) {
        const digest = await sha256(file);
        const duplicate = Object.values(workspace.evidence).find((item) => item.sha256 === digest);
        if (duplicate) {
          additions.push({ ...duplicate, requirementIds: Array.from(new Set([...duplicate.requirementIds, requirementId])) });
          continue;
        }
        const id = randomId("evidence");
        const blobId = randomId("blob");
        await saveEvidenceBlob(blobId, file);
        additions.push({
          id,
          blobId,
          source: "upload",
          fileName: file.name,
          mimeType: file.type || "application/octet-stream",
          size: file.size,
          sha256: digest,
          academicYear: workspace.academicYear,
          requirementIds: [requirementId],
          createdAt: new Date().toISOString(),
          version: 1,
        });
      }
      mutateWorkspace((current) => {
        const next = structuredClone(current);
        const requirement = next.indicatorResponses[indicatorId].requirements[requirementId];
        additions.forEach((record) => {
          next.evidence[record.id] = record;
          if (!requirement.evidenceIds.includes(record.id)) {
            requirement.evidenceIds.push(record.id);
          }
        });
        invalidateIndicator(next, indicatorId);
        return next;
      });
    },
    removeEvidence: async (indicatorId, requirementId, evidenceId) => {
      const record = workspace?.evidence[evidenceId];
      const linkCount = workspace
        ? Object.values(workspace.indicatorResponses).reduce(
            (total, indicator) =>
              total +
              Object.values(indicator.requirements).filter((value) => value.evidenceIds.includes(evidenceId)).length,
            0,
          )
        : 0;
      mutateWorkspace((current) => {
        const next = structuredClone(current);
        const requirement = next.indicatorResponses[indicatorId].requirements[requirementId];
        requirement.evidenceIds = requirement.evidenceIds.filter((id) => id !== evidenceId);
        const linkedElsewhere = Object.values(next.indicatorResponses).some((indicator) =>
          Object.values(indicator.requirements).some((value) => value.evidenceIds.includes(evidenceId)),
        );
        if (!linkedElsewhere) {
          delete next.evidence[evidenceId];
        } else if (next.evidence[evidenceId]) {
          next.evidence[evidenceId].requirementIds = next.evidence[evidenceId].requirementIds.filter(
            (id) => id !== requirementId,
          );
        }
        invalidateIndicator(next, indicatorId);
        return next;
      });
      if (record?.blobId && linkCount <= 1) {
        await deleteEvidenceBlob(record.blobId);
      }
    },
    verifyIndicator: (indicatorId, note) => {
      mutateWorkspace((current) => {
        const next = structuredClone(current);
        next.indicatorResponses[indicatorId].verifiedAt = new Date().toISOString();
        next.indicatorResponses[indicatorId].verificationNote = note;
        return next;
      });
    },
    clearVerification: (indicatorId) => {
      mutateWorkspace((current) => {
        const next = structuredClone(current);
        next.indicatorResponses[indicatorId].verifiedAt = "";
        next.indicatorResponses[indicatorId].verificationNote = "";
        return next;
      });
    },
  };

  return <QAWorkspaceContext.Provider value={value}>{children}</QAWorkspaceContext.Provider>;
}

export function useQAWorkspace() {
  const value = useContext(QAWorkspaceContext);
  if (!value) {
    throw new Error("useQAWorkspace must be used within QAWorkspaceProvider");
  }
  return value;
}
