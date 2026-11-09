import { uiText, useLocale } from '../i18n/ui';
import { ReactNode, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link, useLocation } from 'react-router-dom';
import { Dialog } from 'radix-ui';

import { api } from '../shared/api/client';
import { CourseRecord } from '../shared/api/types';
import { downloadBlob } from '../utils/api';
import { useCourseData } from '../context/CourseDataContext';
import { AsyncButton, Notice } from '../shared/ui/Elements';
import CourseWorkflowPanel from '../features/course-files/CourseWorkflowPanel';
import Sidebar from './Sidebar';
import { useQAWorkspace } from '../context/QAWorkspaceContext';

function Layout({ children }: { children: ReactNode }) {
  const { ar } = useLocale();
  const { t } = useTranslation();
  const { state, remoteCourse, saveStatus, saveError, saveRemoteCourse, openRemoteCourse, canWrite, recoveryAvailable, recoverDraft, recoveryCopy, discardRecovery } = useCourseData();
  const location = useLocation();
  const { frameworkType } = useQAWorkspace();
  const isQAWorkspace = location.pathname === '/qa' || location.pathname.startsWith('/qa/');
  const [menuOpen, setMenuOpen] = useState(false);
  const navigatingToOverview = useRef(false);
  const returnTo = remoteCourse?.workspace ? `/records/courses?workspace=${remoteCourse.workspace}` : remoteCourse ? `/studies/${remoteCourse.study}/courses` : '/records/courses';
  const returnLabel = remoteCourse?.workspace || !remoteCourse ? 'Back to academic records' : 'Back to study course files';
  const context = [state.course_info.faculty, state.course_info.academic_program, state.course_info.academic_year, state.course_info.semester].filter(Boolean).join(' · ');

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname, location.hash]);

  useEffect(() => {
    const closeForOverview = (event: Event) => {
      if ((event as CustomEvent).detail?.course_id !== remoteCourse?.id || !menuOpen) return;
      navigatingToOverview.current = true;
      setMenuOpen(false);
    };
    window.addEventListener('galala:course-overview', closeForOverview);
    return () => window.removeEventListener('galala:course-overview', closeForOverview);
  }, [remoteCourse?.id, menuOpen]);

  return (
    <Dialog.Root open={menuOpen} onOpenChange={setMenuOpen}>
      <div className="course-shell min-w-0 p-4 lg:p-6">
        <div className="course-layout mx-auto grid min-w-0 max-w-[1800px] gap-5 lg:grid-cols-[260px_minmax(0,1fr)]">
          <div className="course-desktop-navigation legacy-navigation hidden min-w-0 self-start overflow-hidden rounded-2xl bg-galala-blue lg:block">
            <Sidebar />
          </div>
          <main id="course-content" className="course-main min-w-0 space-y-5">
            <header className="course-context-bar rounded-2xl border border-slate-200 bg-white p-4">
              <div className="flex min-w-0 flex-wrap items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <Link className="course-return-link text-sm font-semibold text-galala-blue underline underline-offset-4" to={returnTo}>{uiText(returnLabel)}</Link>
                  <div className="course-context-title mt-2 text-lg font-semibold text-galala-blue" dir="auto">
                    {remoteCourse ? `${remoteCourse.course_code} · ${remoteCourse.title}` : isQAWorkspace ? uiText('{{value0}} Accreditation Workspace', { value0: uiText(frameworkType === 'program' ? 'Program' : 'Institutional') }) : t('app.title')}
                  </div>
                  {context && <details className="course-academic-context"><summary>{[state.course_info.academic_year, state.course_info.semester].filter(Boolean).join(' · ')} · {uiText('Academic context')}</summary><p className="course-context-meta mt-1 text-sm text-slate-600" dir="auto">{context}</p></details>}
                  {remoteCourse && <span className="platform-badge mt-2">{uiText(remoteCourse.source_record ? 'Selected reviewed version' : remoteCourse.workspace ? 'Original academic record' : 'Study-owned course file')}</span>}
                  {remoteCourse && <p role="status" className="course-save-status mt-2 text-sm font-medium text-slate-700">{uiText(saveStatus)}{!canWrite && <> · {uiText('Read-only course file')}</>}</p>}
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <Dialog.Trigger asChild>
                    <button type="button" className="platform-button secondary lg:hidden">{uiText('Menu')}</button>
                  </Dialog.Trigger>
                  {remoteCourse && canWrite && <AsyncButton action={saveRemoteCourse}>{uiText('Save course now')}</AsyncButton>}
                </div>
              </div>
              {remoteCourse && <CourseWorkflowPanel course={remoteCourse} initialExpanded />}
              {remoteCourse && saveError && <div className="mt-3"><Notice kind="error">{uiText(saveError)}</Notice><div className="flex flex-wrap gap-3">
                <button type="button" className="platform-button secondary" onClick={() => downloadBlob(new Blob([JSON.stringify(state, null, 2)], { type: 'application/json' }), 'unsaved-course-draft.json')}>{uiText('Download unsaved draft')}</button>
                <AsyncButton className="secondary" action={async () => { if (window.confirm(uiText('Discard current tab edits and reload the saved server version?')) && remoteCourse) await openRemoteCourse(await api<CourseRecord>(`/courses/${remoteCourse.id}/`), true); }}>{uiText('Reload server version (discard tab edits)')}</AsyncButton>
              </div></div>}
            </header>
            {recoveryAvailable && <Notice><p>{uiText('A recoverable draft is available for this course.')}</p><button className="platform-button" onClick={recoverDraft}>{uiText('Recover draft')}</button><button className="platform-button secondary" onClick={() => { const copy = recoveryCopy(); if (copy) downloadBlob(new Blob([copy], { type: 'application/json' }), 'course-recovery-copy.json'); }}>{uiText('Download recovery copy')}</button><button className="platform-button secondary" onClick={discardRecovery}>{uiText('Discard recovery')}</button></Notice>}
            {children}
          </main>
        </div>
      </div>
      <Dialog.Portal>
        <Dialog.Overlay className="course-nav-overlay fixed inset-0 z-40 bg-slate-950/50" />
        <Dialog.Content className="course-mobile-navigation fixed inset-y-0 z-50 w-[min(340px,calc(100vw-2rem))] overflow-y-auto bg-galala-blue text-white shadow-panel" style={{ insetInlineStart: 0 }} dir={ar ? 'rtl' : 'ltr'} aria-describedby={undefined} onCloseAutoFocus={event => {
          // The overview event owns the destination scroll/focus; do not return to Menu.
          if (navigatingToOverview.current) {
            event.preventDefault();
            navigatingToOverview.current = false;
          }
        }}>
          <div className="course-nav-header flex items-center justify-between gap-3 border-b border-white/20 p-4">
            <Dialog.Title className="text-base font-semibold">{uiText('Course navigation')}</Dialog.Title>
            <Dialog.Close asChild><button type="button" className="rounded-lg border border-white/30 px-3 py-2 text-sm" aria-label={uiText('Close navigation')}>{uiText('Close')}</button></Dialog.Close>
          </div>
          <Sidebar />
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export default Layout;
