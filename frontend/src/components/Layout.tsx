import { uiText, useLocale } from '../i18n/ui';
import { ReactNode, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation } from "react-router-dom";

import { api } from "../shared/api/client";
import { CourseRecord } from "../shared/api/types";
import { downloadBlob } from "../utils/api";
import { useCourseData } from "../context/CourseDataContext";
import { AsyncButton, Notice } from "../shared/ui/Elements";
import CourseWorkflowPanel from "../features/course-files/CourseWorkflowPanel";
import LanguageToggle from "./LanguageToggle";
import Sidebar from "./Sidebar";
import { useQAWorkspace } from "../context/QAWorkspaceContext";

function Layout({ children }: { children: ReactNode }) {useLocale();
  const { t } = useTranslation();
  const {state,remoteCourse,saveStatus,saveError,saveRemoteCourse,openRemoteCourse,canWrite,recoveryAvailable,recoverDraft,recoveryCopy,discardRecovery}=useCourseData();
  const location = useLocation();
  const { frameworkType } = useQAWorkspace();
  const isQAWorkspace = location.pathname === "/qa" || location.pathname.startsWith("/qa/");
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  return (
    <div className="min-h-screen p-4 lg:p-6">
      <div className="mx-auto grid max-w-[1800px] gap-4 lg:grid-cols-[290px_minmax(0,1fr)]">
        {menuOpen ? (
          <button
            type="button"
            aria-label={uiText("Close navigation")}
            className="fixed inset-0 z-40 bg-slate-950/35 lg:hidden"
            onClick={() => setMenuOpen(false)}
          />
        ) : null}
        <div
          className={`legacy-navigation fixed inset-y-4 left-4 z-50 w-[min(340px,calc(100vw-2rem))] overflow-y-auto rounded-[2rem] bg-galala-blue shadow-panel lg:static lg:block lg:w-auto lg:overflow-visible ${
            menuOpen ? "block" : "hidden"
          }`}
        >
          <div className="flex justify-end p-4 pb-0 lg:hidden">
            <button
              type="button"
              className="rounded-full border border-white/20 px-3 py-1.5 text-xs font-semibold text-white"
              onClick={() => setMenuOpen(false)}
            >
              {uiText("Close")}</button>
          </div>
          <Sidebar />
        </div>
        <main className="space-y-4">
          <header className="flex flex-wrap items-center justify-between gap-3 rounded-[1.5rem] bg-galala-blue px-4 py-4 text-white shadow-panel sm:gap-4 sm:rounded-[2rem] sm:px-6 sm:py-5">
            <div className="flex min-w-0 items-center gap-3 sm:gap-4">
              <img
                src="/GREEN.png"
                alt={uiText("Galala University")}
                className="h-10 w-auto shrink-0 rounded-xl bg-white p-2 sm:h-12"
              />
              <div className="min-w-0">
                <div className="truncate font-display text-xl sm:text-2xl">
                  {isQAWorkspace ? uiText("Quality Assurance System") : t("app.title")}
                </div>
                <div className="truncate text-xs text-white/70 sm:text-sm">
                  {isQAWorkspace ? uiText("{{value0}} Accreditation Workspace", {value0: uiText(frameworkType === "program" ? "Program" : "Institutional")}) : t("app.subtitle")}
                </div>
                <div className="mt-1 hidden text-xs font-semibold uppercase tracking-[0.18em] text-white/55 sm:block">
                  {state.course_info.faculty||uiText("Faculty not recorded")}
                </div>
              </div>
            </div>
            <div className="flex shrink-0 items-center gap-2 sm:gap-3">
              <button
                type="button"
                className="rounded-full border border-white/20 px-3 py-2 text-xs font-semibold text-white lg:hidden"
                onClick={() => setMenuOpen(true)}
              >
                {uiText("Menu")}</button>
              <span className="hidden rounded-full bg-galala-green px-4 py-2 text-sm font-semibold text-white shadow-sm sm:inline-flex">
                {t("actions.save")}
              </span>
              <LanguageToggle />
            </div>
          </header>
          {remoteCourse && <div className="rounded-2xl border border-green-200 bg-white p-4"><div className="flex flex-wrap items-center justify-between gap-3"><div><Link className="font-semibold text-galala-blue underline" to={remoteCourse.workspace?`/records/courses?workspace=${remoteCourse.workspace}`:`/studies/${remoteCourse.study}/courses`}>{uiText("← Study course files")}</Link><div className="mt-1 text-sm">{remoteCourse.course_code} · {remoteCourse.title} · {uiText(saveStatus)}</div></div><AsyncButton disabled={!canWrite} action={saveRemoteCourse}>{uiText("Save course now")}</AsyncButton></div><CourseWorkflowPanel course={remoteCourse}/>{saveError&&<div className="mt-3"><Notice kind="error">{uiText(saveError)}</Notice><div className="flex flex-wrap gap-3"><button type="button" className="platform-button secondary" onClick={()=>downloadBlob(new Blob([JSON.stringify(state,null,2)],{type:"application/json"}),"unsaved-course-draft.json")}>{uiText("Download unsaved draft")}</button><AsyncButton className="secondary" action={async()=>{if(window.confirm(uiText("Discard current tab edits and reload the saved server version?")))await openRemoteCourse(await api<CourseRecord>(`/courses/${remoteCourse.id}/`),true);}}>{uiText("Reload server version (discard tab edits)")}</AsyncButton></div></div>}</div>}
          {recoveryAvailable&&<Notice><p>{uiText("A recoverable draft is available for this course.")}</p><button className="platform-button" onClick={recoverDraft}>{uiText("Recover draft")}</button><button className="platform-button secondary" onClick={()=>{const copy=recoveryCopy();if(copy)downloadBlob(new Blob([copy],{type:"application/json"}),"course-recovery-copy.json");}}>{uiText("Download recovery copy")}</button><button className="platform-button secondary" onClick={discardRecovery}>{uiText("Discard recovery")}</button></Notice>}
          {children}
        </main>
      </div>
    </div>
  );
}

export default Layout;
