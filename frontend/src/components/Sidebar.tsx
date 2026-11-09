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

  const timetableActive = location.pathname === "/schedule" && location.hash === "#timetable";
  const planningPaths = ['/course-info', '/clos', '/schedule', '/assessment', '/resources'];
  const alignmentPaths = ['/course-matrix', '/teaching-matrix', '/assessment-matrix'];
  const deliveryPaths = ['/supporting-documents', '/blueprint'];
  const openOverview = (section?: 'reviews') => {
    if (remoteCourse) window.dispatchEvent(new CustomEvent("galala:course-overview", { detail: { course_id: remoteCourse.id, ...(section ? { section } : {}) } }));
  };
  function sectionLink(item: (typeof NAV_ITEMS)[number]) {
    return <NavLink key={item.path} to={item.path}
      aria-current={item.path === '/schedule' && timetableActive ? false : undefined}
      className={({ isActive }) => `course-section-link block rounded-xl px-3 py-2.5 ${isActive && !(item.path === '/schedule' && timetableActive) ? 'bg-white text-galala-blue' : 'text-white hover:bg-white/10'}`}>
      <span className="flex items-center justify-between gap-3">
        <span className="text-sm font-semibold">{t(`nav.${item.key}`)}</span>
        <span className="text-xs tabular-nums">{Math.round((progress[item.path] ?? 0) * 100)}%</span>
      </span>
    </NavLink>;
  }
  const returnTo = remoteCourse?.workspace ? `/records/courses?workspace=${remoteCourse.workspace}` : remoteCourse ? `/studies/${remoteCourse.study}/courses` : '/records/courses';

  return (
    <aside className="sidebar-shell course-sidebar flex h-full w-full min-w-0 flex-col gap-4 p-4 text-white">
      <NavLink to={returnTo} className="course-return-link rounded-xl border border-white/20 px-3 py-3 text-sm font-semibold text-white hover:bg-white/10">
        {uiText(remoteCourse?.workspace || !remoteCourse ? 'Back to academic records' : 'Back to study course files')}
      </NavLink>
      <div className="rounded-xl bg-white/10 p-4">
        <div className="mb-3 text-xs font-semibold text-white">{t('status.completion')}</div>
        <ProgressIndicator value={NAV_ITEMS.reduce((sum, item) => sum + (progress[item.path] ?? 0), 0) / NAV_ITEMS.length} />
      </div>
      <nav className="course-group-navigation flex min-w-0 flex-1 flex-col gap-2" aria-label={uiText('Course navigation')}>
        {remoteCourse && <button type="button" className="course-overview-link rounded-xl border border-white/20 px-3 py-3 text-start text-sm font-semibold text-white hover:bg-white/10" onClick={() => openOverview()}>{uiText('Course overview')}</button>}
        <details className="course-nav-group" open={(planningPaths.includes(location.pathname) && !timetableActive) || alignmentPaths.includes(location.pathname)}>
          <summary className="cursor-pointer rounded-xl px-3 py-3 text-sm font-semibold">{uiText('Plan')}</summary>
          <div className="course-nav-links space-y-1 pb-2">
            {NAV_ITEMS.filter(item => planningPaths.includes(item.path)).map(sectionLink)}
            <details className="course-alignment-nav" open={alignmentPaths.includes(location.pathname)}>
              <summary className="cursor-pointer px-3 py-3 text-sm font-semibold">{uiText('Alignment matrices')}</summary>
              <div className="space-y-1">{NAV_ITEMS.filter(item => alignmentPaths.includes(item.path)).map(sectionLink)}</div>
            </details>
          </div>
        </details>
        <details className="course-nav-group" open={deliveryPaths.includes(location.pathname) || timetableActive}>
          <summary className="cursor-pointer rounded-xl px-3 py-3 text-sm font-semibold">{uiText('Delivery & exams')}</summary>
          <div className="course-nav-links space-y-1 pb-2">
            <Link to="/schedule#timetable" aria-current={timetableActive ? 'page' : undefined} className={`block rounded-xl px-3 py-3 text-sm font-semibold ${timetableActive ? 'bg-white text-galala-blue' : 'text-white hover:bg-white/10'}`}>{uiText('Semester Schedule')}</Link>
            {NAV_ITEMS.filter(item => deliveryPaths.includes(item.path)).map(sectionLink)}
          </div>
        </details>
        <details className="course-nav-group" open={location.pathname === '/course-report'}>
          <summary className="cursor-pointer rounded-xl px-3 py-3 text-sm font-semibold">{uiText('Results')}</summary>
          <div className="course-nav-links pb-2">{NAV_ITEMS.filter(item => item.path === '/course-report').map(sectionLink)}</div>
        </details>
        <details className="course-nav-group" open={location.pathname === '/generate'}>
          <summary className="cursor-pointer rounded-xl px-3 py-3 text-sm font-semibold">{uiText('Review & downloads')}</summary>
          <div className="course-nav-links space-y-1 pb-2">
            {remoteCourse && <button type="button" className="w-full rounded-xl px-3 py-3 text-start text-sm font-semibold hover:bg-white/10" onClick={() => openOverview('reviews')}>{uiText('Review course stages')}</button>}
            {NAV_ITEMS.filter(item => item.path === '/generate').map(sectionLink)}
          </div>
        </details>
      </nav>
    </aside>
  );
}

export default Sidebar;
