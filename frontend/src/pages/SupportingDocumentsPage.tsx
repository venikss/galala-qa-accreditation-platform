import { uiText, useLocale } from '../i18n/ui';
import {useCourseData} from "../context/CourseDataContext";
import PageFrame from "../components/PageFrame";
import { useSupportingDocuments } from "../context/SupportingDocumentsContext";
import {
  formatFileSize,
  GENERATED_SUPPORTING_FOLDERS,
  supportingUploadFieldName,
  UPLOADABLE_SUPPORTING_FOLDERS,
} from "../utils/supportingDocuments";

function SupportingDocumentsPage() {useLocale();
  const { error, uploading, uploads,fileStates,failures,retryFiles, addFiles, removeFile, clearFolder, totalFiles, populatedFolders } = useSupportingDocuments();

  const {remoteCourse,state,canWrite}=useCourseData();
  return (
    <PageFrame
      title={uiText("Supporting Documents")}
      description={uiText("Upload the additional evidence files that should be packaged with the generated documents. Generate All will download one ZIP with all 13 numbered folders.")}
    >
      {error && <div role="alert" className="rounded-xl border border-red-200 bg-red-50 p-4 text-red-700">{uiText(error)}</div>}
      {failures.length>0&&<div role="alert"><ul>{failures.map((item,index)=><li key={index}>{item.file.name}: {item.message}</li>)}</ul><button disabled={!canWrite||uploading} onClick={retryFiles}>{uiText("Retry next failed attachment")}</button></div>}
      {uploading && <div role="status" className="rounded-xl bg-blue-50 p-4">{uiText("Uploading and registering evidence…")}</div>}
      <div className="grid gap-5 xl:grid-cols-[1.2fr_0.8fr]">
        <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5 text-sm text-slate-600">
          <div className="font-semibold text-slate-700">{uiText("How this package works")}</div>
          <div className="mt-2">
            {uiText("The generated documents are included automatically in their numbered folders. Use the upload cards below only for the remaining supporting files. In a saved course record, uploads are retained as private versioned evidence. Generation requires their scans to pass. A JSON export contains references; original files remain in evidence storage.")}</div>
        </div>
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="text-sm font-semibold text-slate-700">{uiText("Package summary")}</div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div className="rounded-2xl bg-slate-50 p-4">
              <div className="text-xs uppercase tracking-[0.18em] text-slate-500">{uiText("Auto-included folders")}</div>
              <div className="mt-2 text-2xl font-display text-galala-blue">{GENERATED_SUPPORTING_FOLDERS.length}</div>
            </div>
            <div className="rounded-2xl bg-slate-50 p-4">
              <div className="text-xs uppercase tracking-[0.18em] text-slate-500">{uiText("Uploaded files")}</div>
              <div className="mt-2 text-2xl font-display text-galala-blue">{totalFiles}</div>
              <div className="mt-1 text-xs text-slate-500">{uiText("Across ")}{populatedFolders} {uiText(" folder(s)")}</div>
            </div>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        <div>
          <h2 className="font-display text-2xl text-galala-blue">{uiText("Automatically Included")}</h2>
          <div className="mt-2 text-sm text-slate-500">
            {uiText("These folders are filled automatically during Generate All. No upload is needed for them.")}</div>
        </div>
        <div className="grid gap-4 xl:grid-cols-2">
          {GENERATED_SUPPORTING_FOLDERS.map((folder) => (
            <div key={folder.id} data-course-path={`_supporting_evidence.${folder.id}`} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="text-base font-semibold text-slate-800">{uiText(folder.folderName)}</div>
                  <div className="mt-2 text-sm text-slate-500">{uiText("Included automatically during Generate All.")}</div>
                </div>
                <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-700">
                  {uiText("Included automatically")}</span>
              </div>
              {folder.id==="blueprint_written"&&<label className="mt-4 block">{uiText("Attach an original blueprint (does not replace structured validation)")}<input type="file" multiple disabled={!canWrite||uploading} onChange={event=>{addFiles(folder.id,event.target.files??[]);event.target.value="";}}/>{state._supporting_evidence?.[folder.id]?.map(ref=><div key={ref.version_id}>{ref.name} · {uiText(fileStates[ref.version_id]||"pending")}<button disabled={!canWrite} onClick={()=>removeFile(folder.id,ref.version_id)}>{uiText("Remove")}</button>{fileStates[ref.version_id]==="accepted"&&<a href={`/api/v1/evidence/${ref.evidence_id}/download/?version=${ref.version_id}`}>{uiText("Download original")}</a>}</div>)}</label>}
              <div className="mt-4 flex flex-wrap gap-2">
                {folder.generatedDocuments?.map((documentLabel) => (
                  <span
                    key={uiText(documentLabel)}
                    className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-semibold text-slate-600"
                  >
                    {uiText(documentLabel)}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        <div>
          <h2 className="font-display text-2xl text-galala-blue">{uiText("Upload Supporting Files")}</h2>
          <div className="mt-2 text-sm text-slate-500">
            {uiText("Each folder accepts multiple files. You can add files in multiple passes and remove any file before generating the final package.")}</div>
        </div>
        <div className="grid gap-4 xl:grid-cols-2">
          {UPLOADABLE_SUPPORTING_FOLDERS.map((folder) => {
            const files = uploads[folder.id] ?? [];

            return (
              <div key={folder.id} data-course-path={`_supporting_evidence.${folder.id}`} className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-base font-semibold text-slate-800">{uiText(folder.folderName)}</div>
                    <div className="mt-2 text-sm text-slate-500">{uiText(folder.uploadHint)}</div>
                  </div>
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-600">
                    {files.length} {uiText(" file")}{files.length === 1 ? "" : uiText("s")}
                  </span>
                </div>

                <div className="mt-4 flex flex-wrap items-center gap-3">
                  <label
                    htmlFor={supportingUploadFieldName(folder.id)}
                    className="inline-flex cursor-pointer items-center rounded-full bg-galala-blue px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-galala-blue/90"
                  >
                    {uiText("Add files")}</label>
                  <input
                    id={supportingUploadFieldName(folder.id)}
                    className="hidden"
                    disabled={!canWrite||uploading}
                    type="file"
                    multiple
                    onChange={(event) => {
                      addFiles(folder.id, event.target.files ?? []);
                      event.target.value = "";
                    }}
                  />
                  {files.length ? (
                    <button
                      type="button"
                      className="rounded-full border border-red-200 px-4 py-2 text-sm font-semibold text-red-600"
                      onClick={() => clearFolder(folder.id)}
                    >
                      {uiText("Clear folder")}</button>
                  ) : null}
                </div>

                <div className="mt-4 rounded-2xl border border-dashed border-slate-200 bg-slate-50 p-4">
                  {remoteCourse ? <div className="space-y-2">{(state._supporting_evidence?.[folder.id]??[]).map(ref=><div key={ref.version_id} className="rounded-xl border bg-white p-3"><span>{ref.name} · {uiText(fileStates[ref.version_id]||"pending")}</span>{fileStates[ref.version_id]==="accepted"&&<a className="mx-3 underline" href={`/api/v1/evidence/${ref.evidence_id}/download/?version=${ref.version_id}`}>{uiText("Download original")}</a>}<button disabled={!canWrite} className="mx-3 underline" onClick={()=>removeFile(folder.id,ref.version_id)}>{uiText("Remove")}</button></div>)}</div> : files.length ? (
                    <div className="space-y-2">
                      {files.map((file, index) => (
                        <div
                          key={`${file.name}-${file.size}-${index}`}
                          className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-3 py-3"
                        >
                          <div className="min-w-0 flex-1">
                            <div className="truncate text-sm font-semibold text-slate-700">{file.name}</div>
                            <div className="mt-1 text-xs text-slate-500">{uiText(formatFileSize(file.size))}</div>
                          </div>
                          <button
                            type="button"
                            className="rounded-full border border-slate-200 px-3 py-1 text-xs font-semibold text-slate-600"
                            onClick={() => removeFile(folder.id, index)}
                          >
                            {uiText("Remove")}</button>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-sm text-slate-500">{uiText("No files added to this folder yet.")}</div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </PageFrame>
  );
}

export default SupportingDocumentsPage;
