import { uiText, useLocale, sourceText } from '../i18n/ui';
import { Link, NavLink, useLocation } from "react-router-dom";
import { useTranslation } from "react-i18next";

import ProgressIndicator from "./ProgressIndicator";
import { useCourseData } from "../context/CourseDataContext";
import { useQAWorkspace } from "../context/QAWorkspaceContext";
import { useSupportingDocuments } from "../context/SupportingDocumentsContext";
import { NAV_ITEMS } from "../utils/constants";
import { standardProgress } from "../types/quality";
import { sectionProgress } from "../utils/validation";

function Sidebar() {useLocale();
  const { t } = useTranslation();
  const location = useLocation();
  const { state,remoteCourse } = useCourseData();
  const { frameworkType, framework, workspace } = useQAWorkspace();
  const { uploads } = useSupportingDocuments();
  const progress = sectionProgress(state, uploads);
  const isQAWorkspace = location.pathname === "/qa" || location.pathname.startsWith("/qa/");

  if (isQAWorkspace) {
    const standards = framework?.standards ?? [];
    const values = standards.map((standard) =>
      framework && workspace ? standardProgress(framework, workspace, standard) : 0,
    );
    const overall = values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : 0;

    return (
      <aside className="sidebar-shell flex h-full w-full flex-col gap-4 p-5 text-white">
        <div className="rounded-3xl bg-white/10 p-4">
          <div className="text-xs uppercase tracking-[0.25em] text-white/70">
            {frameworkType === "program" ? uiText("Program") : uiText("Institutional")} {uiText(" file readiness")}</div>
          <div className="mt-3">
            <ProgressIndicator value={overall} />
          </div>
          <div className="mt-2 text-right text-xs text-white/60">{Math.round(overall * 100)}%</div>
        </div>
        <nav className="flex min-w-0 flex-1 flex-col gap-2">
          <NavLink
            to="/qa"
            end
            className={({ isActive }) =>
              `rounded-2xl px-4 py-3 text-sm font-semibold transition ${
                isActive ? "bg-white text-galala-blue" : "bg-white/5 text-white hover:bg-white/10"
              }`
            }
          >
            {uiText("Workspace Overview")}</NavLink>
          <div className="px-4 pb-1 pt-3 text-[0.65rem] font-bold uppercase tracking-[0.22em] text-white/45">
            {frameworkType === "program" ? uiText("Program") : uiText("Institutional")} {uiText(" standards")}</div>
          {standards.map((standard, index) => (
            <NavLink
              key={standard.id}
              to={`/qa/standards/${standard.id}`}
              className={({ isActive }) =>
                `min-w-0 overflow-hidden rounded-2xl px-4 py-3 transition ${
                  isActive ? "bg-white text-galala-blue" : "bg-white/5 text-white hover:bg-white/10"
                }`
              }
            >
              <div className="flex min-w-0 items-center justify-between gap-3">
                <span className="min-w-0 flex-1 truncate text-sm font-semibold">{standard.code}. {sourceText(standard.titleEn,standard.titleAr)}</span>
                <span className="text-xs">{Math.round((values[index] ?? 0) * 100)}%</span>
              </div>
            </NavLink>
          ))}
          <div className="px-4 pb-1 pt-3 text-[0.65rem] font-bold uppercase tracking-[0.22em] text-white/45">
            {uiText("Workspace tools")}</div>
          {[
            ["/qa/evidence", "Evidence Library"],
            ["/qa/course-files", "Course Files"],
            ["/qa/outputs", "Output Center"],
          ].map(([path, label]) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) =>
                `rounded-2xl px-4 py-3 text-sm font-semibold transition ${
                  isActive ? "bg-white text-galala-blue" : "bg-white/5 text-white hover:bg-white/10"
                }`
              }
            >
              {uiText(label)}
            </NavLink>
          ))}
        </nav>
      </aside>
    );
  }

  return (
    <aside className="sidebar-shell flex h-full w-full flex-col gap-4 p-5 text-white">
      <NavLink
        to={remoteCourse?.workspace?`/records/courses?workspace=${remoteCourse.workspace}`:remoteCourse?`/studies/${remoteCourse.study}/courses`:"/records/courses"}
        className="rounded-2xl border border-white/15 bg-white/10 px-4 py-3 text-sm font-semibold text-white hover:bg-white/15"
      >
        {uiText("Back to QA workspace")}</NavLink>
      {remoteCourse&&<button type="button" className="rounded-2xl border border-white/15 bg-white/10 px-4 py-3 text-start text-sm font-semibold text-white" onClick={()=>window.dispatchEvent(new CustomEvent("galala:course-overview",{detail:{course_id:remoteCourse.id}}))}>{uiText("Course overview")}</button>}
      <div className="rounded-3xl bg-white/10 p-4">
        <div className="text-xs uppercase tracking-[0.25em] text-white/70">{t("status.completion")}</div>
        <div className="mt-3">
          <ProgressIndicator
            value={NAV_ITEMS.reduce((sum, item) => sum + (progress[item.path] ?? 0), 0) / NAV_ITEMS.length}
          />
        </div>
      </div>
      <nav className="flex flex-1 flex-col gap-2">
        {NAV_ITEMS.map((item,index) => {
          const pct = progress[item.path] ?? 0;
          const group=index===0?"Planning":item.path==="/blueprint"?"Examinations":item.path==="/course-report"?"Results & improvement":item.path==="/supporting-documents"?"Delivery & evidence":item.path==="/generate"?"Review & package":null;
          return (
            <div key={item.path}>{group&&<div className="px-4 pt-4 pb-2 text-xs uppercase tracking-widest text-white/60">{uiText(group)}</div>}{item.path==="/supporting-documents"&&<Link to="/schedule#timetable" className="mb-2 block rounded-2xl bg-white/5 px-4 py-3 text-sm font-semibold">{uiText("Semester Schedule")}</Link>}<NavLink
              to={item.path}
              className={({ isActive }) =>
                `block rounded-2xl px-4 py-3 transition ${
                  isActive ? "bg-white text-galala-blue" : "bg-white/5 text-white hover:bg-white/10"
                }`
              }
            >
              <div className="flex items-center justify-between gap-3">
                <span className="text-sm font-semibold">{t(`nav.${item.key}`)}</span>
                <span className="text-xs">{Math.round(pct * 100)}%</span>
              </div>
            </NavLink></div>
          );
        })}
      </nav>
    </aside>
  );
}

export default Sidebar;
