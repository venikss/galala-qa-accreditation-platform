import { uiText, useLocale, formatDate } from '../i18n/ui';
import { useEffect, useState } from "react";

import QAPageHeader from "../components/qa/QAPageHeader";
import { useQAWorkspace } from "../context/QAWorkspaceContext";
import { browserStorageEstimate, evidenceRecords, loadEvidenceBlob } from "../utils/qaStorage";
import { formatFileSize } from "../utils/supportingDocuments";

function QAEvidencePage() {useLocale();
  const { workspace, loading, error } = useQAWorkspace();
  const [storage, setStorage] = useState({ usage: 0, quota: 0 });

  useEffect(() => {
    browserStorageEstimate().then(setStorage).catch(() => setStorage({ usage: 0, quota: 0 }));
  }, [workspace]);

  if (loading) {
    return <div className="rounded-[2rem] bg-white p-8 shadow-panel">{uiText("Loading evidence library...")}</div>;
  }
  if (error || !workspace) {
    return <div className="rounded-[2rem] border border-red-200 bg-red-50 p-8 text-red-700">{uiText(error) || uiText("QA workspace unavailable.")}</div>;
  }
  const records = evidenceRecords(workspace);

  async function downloadEvidence(blobId: string, fileName: string) {
    const blob = await loadEvidenceBlob(blobId);
    if (!blob) {
      return;
    }
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = fileName;
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section className="space-y-5">
      <QAPageHeader
        eyebrow={uiText("Reusable evidence")}
        title={uiText("Evidence Library")}
        description={uiText("Every uploaded document is stored once and can be connected to several accreditation indicators.")}
      />
      <div className="grid gap-5 md:grid-cols-3">
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-panel">
          <div className="text-3xl font-bold text-galala-blue">{records.length}</div>
          <div className="mt-1 text-sm text-slate-500">{uiText("Evidence records")}</div>
        </div>
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-panel">
          <div className="text-3xl font-bold text-galala-blue">{uiText(formatFileSize(records.reduce((sum, item) => sum + item.size, 0)))}</div>
          <div className="mt-1 text-sm text-slate-500">{uiText("Evidence file size")}</div>
        </div>
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-panel">
          <div className="text-3xl font-bold text-galala-blue">{storage.quota ? Math.round((storage.usage / storage.quota) * 100) : 0}%</div>
          <div className="mt-1 text-sm text-slate-500">{uiText("Browser storage used")}</div>
        </div>
      </div>

      <div className="rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
        {records.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] border-separate border-spacing-0 text-sm">
              <thead>
                <tr className="text-left text-xs uppercase tracking-wider text-slate-500">
                  <th className="border-b border-slate-200 px-4 py-3">{uiText("Document")}</th>
                  <th className="border-b border-slate-200 px-4 py-3">{uiText("Year")}</th>
                  <th className="border-b border-slate-200 px-4 py-3">{uiText("Linked requirements")}</th>
                  <th className="border-b border-slate-200 px-4 py-3">{uiText("Added")}</th>
                  <th className="border-b border-slate-200 px-4 py-3 text-right">{uiText("Action")}</th>
                </tr>
              </thead>
              <tbody>
                {records.map((record) => (
                  <tr key={record.id}>
                    <td className="border-b border-slate-100 px-4 py-4">
                      <div className="font-semibold text-slate-800">{record.fileName}</div>
                      <div className="mt-1 text-xs text-slate-400">{uiText(formatFileSize(record.size))} · {uiText(record.source)}</div>
                    </td>
                    <td className="border-b border-slate-100 px-4 py-4 text-slate-600">{record.academicYear || uiText("Not set")}</td>
                    <td className="border-b border-slate-100 px-4 py-4 text-slate-600">{record.requirementIds.length}</td>
                    <td className="border-b border-slate-100 px-4 py-4 text-slate-600">{formatDate(record.createdAt, true)}</td>
                    <td className="border-b border-slate-100 px-4 py-4 text-right">
                      <button
                        type="button"
                        className="font-semibold text-galala-blue hover:underline"
                        onClick={() => void downloadEvidence(record.blobId, record.fileName)}
                      >
                        {uiText("Download")}</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="py-14 text-center">
            <div className="font-display text-2xl text-galala-blue">{uiText("No evidence uploaded yet")}</div>
            <p className="mt-2 text-sm text-slate-500">{uiText("Open an indicator and attach its first supporting document.")}</p>
          </div>
        )}
      </div>
    </section>
  );
}

export default QAEvidencePage;
