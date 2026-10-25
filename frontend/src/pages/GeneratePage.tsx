import { uiText, useLocale } from '../i18n/ui';
import { ChangeEvent, useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";

import { api, download, post } from "../shared/api/client";
import { ExportJob } from "../shared/api/types";
import PageFrame from "../components/PageFrame";
import { useCourseData } from "../context/CourseDataContext";
import { useSupportingDocuments } from "../context/SupportingDocumentsContext";
import { ApiValidationError, downloadBlob, generateDocument, healthCheck } from "../utils/api";
import { loadImportedState, syncComputedState } from "../utils/derive";
import {courseFieldRoute} from "../utils/courseFieldNavigation";
import { DocumentKey, ValidationIssue, issuesForDocument, validateState } from "../utils/validation";

const buttons = [
  { label: "Course Specification", documentKey: "course-spec", endpoint: "/generate/course-spec" },
  { label: "Course Matrix", documentKey: "course-matrix", endpoint: "/generate/course-matrix" },
  { label: "Teaching Matrix", documentKey: "teaching-matrix", endpoint: "/generate/teaching-matrix" },
  { label: "Assessment Matrix", documentKey: "assessment-matrix", endpoint: "/generate/assessment-matrix" },
  { label: "Course Report", documentKey: "course-report", endpoint: "/generate/course-report" },
  { label: "Blueprint Written", documentKey: "blueprint-written", endpoint: "/generate/blueprint-written" },
  { label: "All Documents", documentKey: "all", endpoint: "/generate/all" },
] as const satisfies ReadonlyArray<{
  label: string;
  documentKey: DocumentKey;
  endpoint: string;
}>;

function GeneratePage() {useLocale();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { state, replaceState, resetState,remoteCourse,saveRemoteCourse,canWrite } = useCourseData();
  const { uploads, totalFiles, populatedFolders,uploading,pendingFiles,failures } = useSupportingDocuments();
  const validation = validateState(state);
  const importInputRef = useRef<HTMLInputElement | null>(null);
  const generationRun=useRef(0);
  useEffect(()=>{generationRun.current++;setImportPreview(null);setQueuedExport(null);setMessage("");setBusy(null);return()=>{generationRun.current++;};},[remoteCourse?.id]);
  const [approvedOnly,setApprovedOnly]=useState(false);
  const [importPreview,setImportPreview]=useState<ReturnType<typeof loadImportedState>|null>(null);
  const [queuedExport,setQueuedExport]=useState<string|null>(null);
  const [message, setMessage] = useState("");
  const [apiReady, setApiReady] = useState<boolean | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [selectedDocument, setSelectedDocument] = useState<DocumentKey>("all");
  const [serverIssues, setServerIssues] = useState<ValidationIssue[]>([]);

  useEffect(() => {
    healthCheck()
      .then(() => setApiReady(true))
      .catch(() => setApiReady(false));
  }, []);

  useEffect(() => {
    setServerIssues([]);
  }, [state]);

  const selectedConfig = useMemo(
    () => buttons.find((button) => button.documentKey === selectedDocument) ?? buttons[buttons.length - 1],
    [selectedDocument],
  );
  const selectedIssues = useMemo(
    () => (serverIssues.length ? serverIssues : issuesForDocument(validation, selectedDocument)),
    [selectedDocument, serverIssues, validation],
  );

  async function handleGenerate(button: (typeof buttons)[number]) {
    const run=++generationRun.current;
    if(uploading||pendingFiles||failures.length){setMessage("Wait for uploads and accepted scans; resolve failed attachments before generating.");return;}
    const localIssues = issuesForDocument(validation, button.documentKey);
    setSelectedDocument(button.documentKey);
    setServerIssues([]);
    if (localIssues.length) {
      setMessage(`Fix the listed issues before generating ${button.label}.`);
      return;
    }

    const { label, endpoint } = button;
      setBusy(label);
    setMessage("");
    try {
      if(remoteCourse){
        await saveRemoteCourse();
        if(run!==generationRun.current)return;
        const job=await post<ExportJob>("/exports/",{...(remoteCourse.workspace?{workspace_id:remoteCourse.workspace}:{study_id:remoteCourse.study}),course_id:remoteCourse.id,scope:remoteCourse.workspace?"course":"study",kind:button.documentKey==="all"?"course-package":button.documentKey,format:button.documentKey==="all"?"zip":"docx",approved_only:approvedOnly});
        if(run!==generationRun.current)return;
        setQueuedExport(job.id);
        setMessage(`Export queued (${job.id}). The saved course revision is being processed.`);
        for(let attempt=0;attempt<30;attempt++){
          if(run!==generationRun.current)return;
          const current=await api<ExportJob>(`/exports/${job.id}/`);
          if(run!==generationRun.current)return;
          if(current.status==="cancelled"){setQueuedExport(null);setMessage("Export cancelled.");return;}
          if(current.status==="failed"){setQueuedExport(null);throw new Error(current.error_message||"Document generation failed.");}
          if(current.status==="succeeded"){
            setQueuedExport(null);
            await download(current.download_url||`/exports/${job.id}/download/`,button.documentKey==="all"?"course-file.zip":"course-document.docx");
            setMessage(`${label} generated from the saved course revision.`);return;
          }
          await new Promise(resolve=>window.setTimeout(resolve,2000));
        }
        setMessage("The export is still processing. Open Record exports to download when ready.");
        return;
      }
      const { blob, filename } = await generateDocument(
        endpoint,
        state,
        null,
        button.documentKey === "all" ? uploads : undefined,
      );
      if(run!==generationRun.current)return;
      downloadBlob(blob, filename);
      if (button.documentKey === "all" && totalFiles > 0) {
        setMessage(`${label} generated successfully with ${totalFiles} supporting file(s) across ${populatedFolders} folder(s).`);
      } else {
        setMessage(`${label} generated successfully.`);
      }
    } catch (error) {
      if(run!==generationRun.current)return;
      if (error instanceof ApiValidationError) {
        setServerIssues(error.issues);
        setMessage(`Fix the listed issues before generating ${label}.`);
      } else {
        setMessage(`Failed to generate ${label}: ${error instanceof Error?error.message:"Unknown error"}`);
      }
    } finally {
      if(run===generationRun.current)setBusy(null);
    }
  }

  async function cancelQueuedExport(){
    if(!queuedExport)return;
    const job=queuedExport;const run=generationRun.current;
    try{await post(`/exports/${job}/cancel/`,{});if(run===generationRun.current)setMessage("Cancellation requested.");}
    catch(error){if(run===generationRun.current)setMessage(error instanceof Error?error.message:String(error));}
  }

  function handleExport() {
    const blob = new Blob([JSON.stringify(syncComputedState(state), null, 2)], {
      type: "application/json",
    });
    downloadBlob(blob, "galala-course-spec-data.json");
  }

  async function handleImport(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    try {
      const raw = await file.text();
      const parsed=JSON.parse(raw);
      if(!parsed||typeof parsed!=="object"||!parsed.course_info||typeof parsed.course_info!=="object"||!Array.isArray(parsed.clos)||!Array.isArray(parsed.schedule)||!Array.isArray(parsed.assessments))throw new Error("Invalid course schema");
      if(parsed.schema_version!==undefined&&![1,2].includes(parsed.schema_version))throw new Error("Unsupported schema version");
      if(remoteCourse&&(parsed.course_info.course_code!==state.course_info.course_code||parsed.course_info.academic_year!==state.course_info.academic_year))throw new Error("Import identity must match the active course offering");
      setImportPreview(loadImportedState(raw));
      setMessage("Review the replacement preview before applying imported data.");
    } catch {
      setMessage("Could not import the selected JSON file.");
    } finally {
      event.target.value = "";
    }
  }

  return (
    <PageFrame
      title={uiText("Generate Documents")}
      description={uiText("Export or import the browser-side JSON state and generate any document individually or as a ZIP bundle.")}
    >
      <div className="grid gap-5 md:grid-cols-2">
        <div className="rounded-3xl border border-slate-200 p-5">
          <div className="text-sm font-semibold text-slate-700">{uiText("API Status")}</div>
          <div className="mt-3 text-sm">
            {apiReady === null ? uiText("Checking...") : apiReady ? t("messages.healthOk") : t("messages.healthFail")}
          </div>
        </div>
        <div className="rounded-3xl border border-slate-200 p-5">
          <div className="text-sm font-semibold text-slate-700">{uiText("State Tools")}</div>
          <div className="mt-4 flex flex-wrap gap-3">
            <button
              type="button"
              className="rounded-full border border-slate-200 px-4 py-2 text-sm font-semibold"
              onClick={handleExport}
            >
              {t("actions.export")}
            </button>
            <button
              type="button"
              className="rounded-full border border-slate-200 px-4 py-2 text-sm font-semibold"
              disabled={!canWrite}
              onClick={() => importInputRef.current?.click()}
            >
              {t("actions.import")}
            </button>
            <input
              ref={importInputRef}
              className="hidden"
              type="file"
              accept="application/json"
              disabled={!canWrite}
              onChange={handleImport}
            />
            <button
              type="button"
              className="rounded-full border border-red-200 px-4 py-2 text-sm font-semibold text-red-600"
              disabled={!canWrite||!!remoteCourse}
              onClick={() => {
                if(!window.confirm(uiText("Reset this local draft? Export a copy first to preserve it.")))return;
                resetState();
                setMessage("State reset.");
              }}
            >
              {t("actions.reset")}
            </button>
          </div>
        </div>
      </div>

      {importPreview&&<div role="dialog" aria-label={uiText("Import replacement preview")} className="rounded-2xl border border-amber-300 p-5"><h2>{uiText("Import replacement preview")}</h2><p>{uiText("Applying replaces the editable content. Export your current draft first.")}</p><p>{state.course_info.course_code} · {state.course_info.course_name} → {importPreview.course_info.course_code} · {importPreview.course_info.course_name}</p><ul>{Object.keys(importPreview).filter(key=>JSON.stringify(state[key as keyof typeof state])!==JSON.stringify(importPreview[key as keyof typeof importPreview])).map(key=><li key={key}>{key}</li>)}</ul><button className="platform-button" onClick={()=>{replaceState(importPreview);setImportPreview(null);setMessage("Data imported successfully.");}}>{uiText("Apply replacement")}</button><button className="platform-button secondary" onClick={()=>setImportPreview(null)}>{uiText("Cancel")}</button></div>}
      {remoteCourse&&<div className="rounded-2xl border p-5"><label><input type="checkbox" checked={approvedOnly} onChange={event=>setApprovedOnly(event.target.checked)}/>{uiText("Generate approved version only")}</label><p>{approvedOnly?uiText("Approved exports require the relevant reviewed snapshot."):uiText("Preview draft: this output is not a final approved course file.")}</p><p>{remoteCourse.course_code} · {state.course_info.academic_year} · {uiText("Revision ")}{remoteCourse.revision}</p><Link className="underline" to={remoteCourse.workspace?`/records/exports?workspace=${remoteCourse.workspace}`:`/studies/${remoteCourse.study}/publishing`}>{uiText("Open Record exports")}</Link>{queuedExport&&<button className="platform-button secondary" onClick={()=>void cancelQueuedExport()}>{uiText("Cancel queued export")}</button>}</div>}
      <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="text-sm font-semibold text-slate-700">{uiText("Final package contents")}</div>
            <div className="mt-2 text-sm text-slate-600">
              {uiText("Generate All creates the full 13-folder submission package. The six generated documents are added automatically, and any supporting files from the Supporting Documents tab are placed into their matching numbered folders.")}</div>
          </div>
          <div className="rounded-2xl bg-white px-4 py-3 text-right shadow-sm">
            <div className="text-xs uppercase tracking-[0.18em] text-slate-500">{uiText("Supporting uploads")}</div>
            <div className="mt-1 text-2xl font-display text-galala-blue">{totalFiles}</div>
            <div className="text-xs text-slate-500">{populatedFolders} {uiText(" populated folder(s)")}</div>
          </div>
        </div>
      </div>

      {remoteCourse&&<details className="rounded-2xl border p-5"><summary>{uiText("Inspect package manifest before generation")}</summary><p>{uiText("Source revision references")}: {Object.entries(state.sources||{}).filter(([,value])=>value).map(([key,value])=>`${key}: ${value}`).join(" · ")||uiText("Unresolved source — draft only")}</p><p>{uiText("Template policy profile")}: {state.policy?.profile||"legacy"}</p><ul>{Object.entries(state._supporting_evidence||{}).flatMap(([folder,refs])=>refs.map(ref=><li key={`${folder}-${ref.version_id}`}>{folder}: {ref.name} · {uiText("Evidence version")}: {ref.version_id}</li>))}</ul><p>{uiText("Server validation rechecks exact evidence versions and approval before freezing this export.")}</p></details>}
      {selectedIssues.length ? (
        <div className="rounded-3xl border border-red-200 bg-red-50 p-5">
          <div className="text-sm font-semibold text-red-700">
            {uiText(selectedConfig.label)} {uiText(" is blocked until these issues are fixed.")}</div>
          <ul className="mt-3 space-y-2 text-sm text-red-700">
            {selectedIssues.map((issue) => (
              <li key={issue.key}>
                <button
                  type="button"
                  className="text-left underline decoration-red-400 underline-offset-2"
                  onClick={() => navigate(courseFieldRoute(issue.key,issue.tab))}
                >
                  {uiText(issue.message)} {uiText(" Go to ")}{t(`nav.${issue.labelKey}`)}.
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {message ? <div className="rounded-2xl bg-slate-100 px-4 py-3 text-sm">{uiText(message)}</div> : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {buttons.map((button) => {
          const documentIssues = issuesForDocument(validation, button.documentKey);
          const blocked = documentIssues.length > 0;
          return (
          <button
            key={button.endpoint}
            type="button"
            className="rounded-3xl bg-galala-blue px-5 py-5 text-left text-white shadow-panel disabled:opacity-50"
            disabled={busy !== null||uploading||pendingFiles>0||failures.length>0}
            onClick={() => void handleGenerate(button)}
          >
            <div className="flex items-center justify-between gap-3 text-xs uppercase tracking-[0.2em] text-white/60">
              <span>{uiText("Generate")}</span>
              <span>{blocked ? uiText("{{value0}} issue{{value1}}", {value0: documentIssues.length, value1: documentIssues.length === 1 ? "" : "s"}) : uiText("Ready")}</span>
            </div>
            <div className="mt-2 font-display text-2xl">{uiText(button.label)}</div>
            <div className="mt-3 text-sm text-white/80">
              {busy === button.label ? uiText("Working...") : blocked ? uiText("Click to see which tab to fix.") : uiText("Download as .docx or .zip")}
            </div>
          </button>
          );
        })}
      </div>
    </PageFrame>
  );
}

export default GeneratePage;
