import { uiText, useLocale, sourceText } from '../i18n/ui';
import { ChangeEvent, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";

import QAPageHeader from "../components/qa/QAPageHeader";
import QAStatusBadge from "../components/qa/QAStatusBadge";
import { useQAWorkspace } from "../context/QAWorkspaceContext";
import { findQAIndicator, indicatorStatus } from "../types/quality";
import { formatFileSize } from "../utils/supportingDocuments";

const MODE_LABELS = {
  form: "Structured response",
  upload: "Document upload",
  hybrid: "Response and evidence",
  generated: "Generated module evidence",
  link: "Linked evidence",
};

function QAIndicatorPage() {useLocale();
  const { indicatorId = "" } = useParams();
  const {
    frameworkType,
    framework,
    workspace,
    loading,
    error,
    updateNarrative,
    updateRequirement,
    addEvidence,
    removeEvidence,
    verifyIndicator,
    clearVerification,
  } = useQAWorkspace();
  const [verificationNote, setVerificationNote] = useState("");
  const [uploading, setUploading] = useState("");

  if (loading) {
    return <div className="rounded-[2rem] bg-white p-8 shadow-panel">{uiText("Loading indicator...")}</div>;
  }
  if (error || !framework || !workspace) {
    return <div className="rounded-[2rem] border border-red-200 bg-red-50 p-8 text-red-700">{uiText(error) || uiText("QA workspace unavailable.")}</div>;
  }
  const found = findQAIndicator(framework, indicatorId);
  if (!found) {
    return <Navigate to="/qa" replace />;
  }

  const { standard, indicator } = found;
  const response = workspace.indicatorResponses[indicator.id];
  const status = indicatorStatus(framework, workspace, indicator.id);
  const subjectLabel = frameworkType === "program" ? "programme" : "institution";

  async function handleUpload(requirementId: string, event: ChangeEvent<HTMLInputElement>) {
    const files = event.target.files;
    if (!files?.length) {
      return;
    }
    setUploading(requirementId);
    try {
      await addEvidence(indicator.id, requirementId, files);
    } finally {
      setUploading("");
      event.target.value = "";
    }
  }

  return (
    <section className="space-y-5">
      <QAPageHeader
        eyebrow={uiText("Indicator {{value0}}", {value0: indicator.code})}
        title={sourceText(indicator.titleEn,indicator.titleAr)}
        
        backTo={`/qa/standards/${standard.id}`}
        backLabel={uiText("Back to Standard {{value0}}",{value0:standard.code})}
        action={<QAStatusBadge status={status} />}
      />

      {indicator.linkedModules.includes("course-file") ? (
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-[2rem] border border-blue-200 bg-blue-50 p-6">
          <div>
            <div className="text-sm font-bold text-galala-blue">{uiText("Course File module connected")}</div>
            <p className="mt-1 text-sm text-slate-600">
              {uiText("Existing course specifications, matrices, blueprints and reports can satisfy evidence in this indicator.")}</p>
          </div>
          <Link to="/qa/course-files" className="rounded-full bg-galala-blue px-5 py-2.5 text-sm font-semibold text-white">
            {uiText("Open Course Files")}</Link>
        </div>
      ) : null}

      {indicator.guidanceAr.length ? (
        <div className="rounded-[2rem] border border-amber-200 bg-amber-50/70 p-7 shadow-panel">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="text-xs font-bold uppercase tracking-[0.2em] text-amber-700">{uiText("Approved source guidance")}</div>
              <h2 className="mt-2 font-display text-2xl text-galala-blue">{uiText("Evaluation guidance")}</h2>
              <p className="mt-1 text-sm text-slate-600">
                {uiText("Review every point below before writing the narrative or attaching evidence.")}</p>
            </div>
            <div className="rounded-full border border-amber-200 bg-white px-3 py-1.5 text-xs font-semibold text-amber-800">
              {indicator.sourceReference}
            </div>
          </div>
          <ol className="mt-5 space-y-3">
            {(indicator.guidanceEn.length?indicator.guidanceEn:indicator.guidanceAr).map((guidance, index) => (
              <li key={`${indicator.id}-guidance-${index}`} className="flex items-start gap-3">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-white text-xs font-bold text-amber-800 shadow-sm">
                  {index + 1}
                </span>
                <p className="flex-1 text-start text-sm leading-8 text-slate-800" dir="auto">
                  {sourceText(guidance,indicator.guidanceAr[index])}
                </p>
              </li>
            ))}
          </ol>
        </div>
      ) : null}

      <div className="rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
        <div className="max-w-4xl">
          <h2 className="font-display text-2xl text-galala-blue">{uiText("Indicator narrative")}</h2>
          <p className="mt-1 text-sm text-slate-500">
            {uiText("Explain how the ")}{uiText(subjectLabel)} {uiText(" satisfies this indicator and reference the evidence attached below.")}</p>
          <textarea
            value={response.narrative}
            onChange={(event) => updateNarrative(indicator.id, event.target.value)}
            rows={6}
            className="mt-4 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm leading-6 outline-none focus:border-galala-blue"
            placeholder={uiText("Write the evidence-based account for this indicator...")}
          />
        </div>
      </div>

      <div className="space-y-4 rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
        <div>
          <div className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">{uiText("Required evidence")}</div>
          <h2 className="mt-2 font-display text-2xl text-galala-blue">{uiText("Evidence requirements")}</h2>
          <p className="mt-1 text-sm text-slate-500">{uiText("Complete every required item or mark it not applicable with a reason.")}</p>
        </div>

        {indicator.requirements.map((requirement, index) => {
          const value = response.requirements[requirement.id];
          const files = value.evidenceIds.flatMap((evidenceId) => {
            const record = workspace.evidence[evidenceId];
            return record ? [record] : [];
          });
          return (
            <article key={requirement.id} className="rounded-3xl border border-slate-200 bg-slate-50 p-5">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="flex min-w-0 flex-1 items-start gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-white text-sm font-bold text-galala-blue shadow-sm">
                    {index + 1}
                  </div>
                  <div className="min-w-0">
                    <p className="font-arabic text-sm font-semibold leading-7 text-slate-800" dir="auto">
                      {sourceText(requirement.labelEn,requirement.labelAr).replace(/^[•*-]\s*/, "")}
                    </p>
                    <div className="mt-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                      {uiText(MODE_LABELS[requirement.inputMode])}
                    </div>
                  </div>
                </div>
                <label className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600">
                  <input
                    type="checkbox"
                    checked={value.notApplicable}
                    onChange={(event) =>
                      updateRequirement(indicator.id, requirement.id, { notApplicable: event.target.checked })
                    }
                  />
                  {uiText("Not applicable")}</label>
              </div>

              {value.notApplicable ? (
                <textarea
                  value={value.notApplicableReason}
                  onChange={(event) =>
                    updateRequirement(indicator.id, requirement.id, { notApplicableReason: event.target.value })
                  }
                  rows={2}
                  className="mt-4 w-full rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm outline-none focus:border-amber-400"
                  placeholder={uiText("Explain why this requirement does not apply...")}
                />
              ) : (
                <>
                  <textarea
                    value={value.notes}
                    onChange={(event) => updateRequirement(indicator.id, requirement.id, { notes: event.target.value })}
                    rows={3}
                    className="mt-4 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-galala-blue"
                    placeholder={uiText("Add a short explanation, document reference, date, or responsible unit...")}
                  />

                  <div className="mt-4 flex flex-wrap items-center gap-3">
                    <label className="cursor-pointer rounded-full border border-galala-blue/20 bg-white px-4 py-2 text-sm font-semibold text-galala-blue hover:bg-blue-50">
                      {uploading === requirement.id ? uiText("Adding files...") : uiText("Add evidence files")}
                      <input
                        className="hidden"
                        type="file"
                        multiple
                        accept={requirement.allowedFileTypes?.join(",")}
                        disabled={uploading === requirement.id}
                        onChange={(event) => void handleUpload(requirement.id, event)}
                      />
                    </label>
                    <span className="text-xs text-slate-500">{uiText("Multiple files are supported and stored in this browser.")}</span>
                  </div>

                  {files.length ? (
                    <div className="mt-4 space-y-2">
                      {files.map((file) => (
                        <div key={file.id} className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3">
                          <div className="min-w-0">
                            <div className="truncate text-sm font-semibold text-slate-700">{file.fileName}</div>
                            <div className="mt-0.5 text-xs text-slate-400">{uiText(formatFileSize(file.size))} {uiText(" · version ")}{file.version}</div>
                          </div>
                          <button
                            type="button"
                            className="text-xs font-semibold text-red-600"
                            onClick={() => void removeEvidence(indicator.id, requirement.id, file.id)}
                          >
                            {uiText("Remove")}</button>
                        </div>
                      ))}
                    </div>
                  ) : null}
                </>
              )}
            </article>
          );
        })}
      </div>

      <div className="rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
        <div className="grid gap-5 lg:grid-cols-[1fr_auto] lg:items-end">
          <div>
            <h2 className="font-display text-2xl text-galala-blue">{uiText("Self-verification")}</h2>
            <p className="mt-1 text-sm text-slate-500">
              {uiText("Verify only after reviewing the narrative and every required evidence item. Later edits automatically clear verification.")}</p>
            <input
              value={verificationNote}
              onChange={(event) => setVerificationNote(event.target.value)}
              className="mt-4 w-full rounded-2xl border border-slate-200 px-4 py-3 text-sm outline-none focus:border-galala-blue"
              placeholder={uiText("Optional verification note")}
            />
          </div>
          {status === "verified" ? (
            <button
              type="button"
              onClick={() => clearVerification(indicator.id)}
              className="rounded-full border border-slate-300 px-5 py-3 text-sm font-semibold text-slate-700"
            >
              {uiText("Clear verification")}</button>
          ) : (
            <button
              type="button"
              disabled={status !== "ready"}
              onClick={() => verifyIndicator(indicator.id, verificationNote)}
              className="rounded-full bg-galala-blue px-5 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              {uiText("Confirm indicator")}</button>
          )}
        </div>
        {status !== "ready" && status !== "verified" ? (
          <p className="mt-4 text-xs font-semibold text-amber-700">{uiText("Complete all required evidence before self-verification.")}</p>
        ) : null}
      </div>
    </section>
  );
}

export default QAIndicatorPage;
