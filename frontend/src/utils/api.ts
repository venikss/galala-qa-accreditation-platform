import axios from "axios";

import { FullCourseData } from "../types/course";
import { QAWorkspace } from "../types/quality";
import { syncComputedState } from "./derive";
import { loadEvidenceBlob } from "./qaStorage";
import { supportingUploadFieldName, SupportingUploadMap } from "./supportingDocuments";
import { ValidationIssue } from "./validation";

const client = axios.create({
  baseURL: "/api",
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});

export class ApiValidationError extends Error {
  issues: ValidationIssue[];

  constructor(message: string, issues: ValidationIssue[]) {
    super(message);
    this.name = "ApiValidationError";
    this.issues = issues;
  }
}

function fileNameFromDisposition(disposition?: string) {
  const match = disposition?.match(/filename="([^"]+)"/);
  return match?.[1] ?? "download.docx";
}

function normalizeIssue(raw: unknown): ValidationIssue | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const issue = raw as Partial<ValidationIssue>;
  if (
    typeof issue.key !== "string" ||
    typeof issue.message !== "string" ||
    typeof issue.tab !== "string" ||
    typeof issue.labelKey !== "string" ||
    !Array.isArray(issue.documentKeys)
  ) {
    return null;
  }
  return {
    key: issue.key,
    message: issue.message,
    tab: issue.tab,
    labelKey: issue.labelKey,
    severity: issue.severity === "blocking" ? "blocking" : "blocking",
    documentKeys: issue.documentKeys.filter((value): value is ValidationIssue["documentKeys"][number] => typeof value === "string"),
  };
}

async function parseBlobJson(blob: Blob) {
  try {
    return JSON.parse(await blob.text()) as unknown;
  } catch {
    return null;
  }
}

function isBlobLike(value: unknown): value is Blob {
  return Boolean(value) && typeof value === "object" && typeof (value as { text?: unknown }).text === "function";
}

async function extractValidationError(error: unknown): Promise<ApiValidationError | null> {
  if (!axios.isAxiosError(error) || error.response?.status !== 422) {
    return null;
  }

  let payload = error.response.data as unknown;
  if (isBlobLike(payload)) {
    payload = await parseBlobJson(payload);
  }
  if (!payload || typeof payload !== "object") {
    return null;
  }

  const detail = (payload as { detail?: unknown }).detail;
  if (!detail || typeof detail !== "object") {
    return null;
  }

  const rawIssues = Array.isArray((detail as { issues?: unknown }).issues) ? (detail as { issues: unknown[] }).issues : [];
  const issues = rawIssues.map(normalizeIssue).filter((issue): issue is ValidationIssue => Boolean(issue));
  const rawErrors = Array.isArray((detail as { errors?: unknown }).errors) ? (detail as { errors: unknown[] }).errors : [];
  const messages = rawErrors.filter((value): value is string => typeof value === "string");

  if (!issues.length && !messages.length) {
    return null;
  }

  return new ApiValidationError(messages[0] ?? issues[0].message, issues);
}

export async function generateDocument(
  endpoint: string,
  state: FullCourseData,
  logo?: File | null,
  supportingUploads?: SupportingUploadMap,
): Promise<{ blob: Blob; filename: string }> {
  const formData = new FormData();
  formData.append("payload", JSON.stringify(syncComputedState(state)));
  if (logo) {
    formData.append("logo", logo);
  }
  if (supportingUploads) {
    Object.entries(supportingUploads).forEach(([folderId, files]) => {
      files?.forEach((file) => {
        formData.append(supportingUploadFieldName(folderId as keyof SupportingUploadMap), file, file.name);
      });
    });
  }
  try {
    const response = await client.post(endpoint, formData, { responseType: "blob" });
    return {
      blob: response.data,
      filename: fileNameFromDisposition(response.headers["content-disposition"]),
    };
  } catch (error) {
    const validationError = await extractValidationError(error);
    if (validationError) {
      throw validationError;
    }
    throw error;
  }
}

export async function healthCheck() {
  const response = await client.get("/health");
  return response.data as { status: string; templates_ready: boolean };
}

export async function generateQAPackage(
  frameworkType: "program" | "institutional",
  workspace: QAWorkspace,
  selectionType: "indicator" | "standard" | "all",
  selectionId = "",
): Promise<{ blob: Blob; filename: string }> {
  const formData = new FormData();
  formData.append("framework_type", frameworkType);
  formData.append("selection_type", selectionType);
  formData.append("selection_id", selectionId);
  formData.append("workspace", JSON.stringify(workspace));

  for (const record of Object.values(workspace.evidence)) {
    const blob = await loadEvidenceBlob(record.blobId);
    if (blob) {
      formData.append(`evidence_${record.id}`, blob, record.fileName);
    }
  }

  const response = await client.post("/qa/generate", formData, { responseType: "blob" });
  return {
    blob: response.data,
    filename: fileNameFromDisposition(response.headers["content-disposition"]),
  };
}

export function downloadBlob(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  anchor.click();
  URL.revokeObjectURL(url);
}
