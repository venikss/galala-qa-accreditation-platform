import { uiText, useLocale } from '../i18n/ui';
import { ReactNode, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useLocation, useNavigate } from "react-router-dom";

import { useCourseData } from "../context/CourseDataContext";
import {canonicalCourseFieldPath,focusCourseField} from "../utils/courseFieldNavigation";
import { orderedPaths } from "../utils/validation";

interface Props {
  title: string;
  description: string;
  children: ReactNode;
  outsideForm?: ReactNode;
}

function PageFrame({ title, description, children, outsideForm }: Props) {useLocale();
  const { t } = useTranslation();
  const {canWrite}=useCourseData();
  const location = useLocation();
  const navigate = useNavigate();
  useEffect(()=>{
    if(!location.hash)return;
    let field:string;try{field=decodeURIComponent(location.hash.slice(1));}catch{return;}
    const focusRequestedField=()=>{
      const canonical=canonicalCourseFieldPath(field);
      document.querySelectorAll<HTMLDetailsElement>('details[data-course-path]').forEach(section=>{
        const root=section.dataset.coursePath;
        if(root&&(canonical===root||canonical.startsWith(`${root}.`)))section.open=true;
      });
      return focusCourseField(field);
    };
    if(focusRequestedField())return;
    const observer=new MutationObserver(()=>{if(focusRequestedField())observer.disconnect();});
    observer.observe(document.body,{childList:true,subtree:true});const timer=window.setTimeout(()=>observer.disconnect(),1500);
    return()=>{observer.disconnect();window.clearTimeout(timer);};
  },[location.hash,location.pathname]);
  const roots:Record<string,string>={"/course-info":"course_info","/clos":"clos","/schedule":"schedule","/assessment":"assessments","/resources":"resources","/course-matrix":"course_matrix","/teaching-matrix":"teaching_matrix","/assessment-matrix":"assessment_matrix","/blueprint":"blueprint_written","/course-report":"course_report","/supporting-documents":"_supporting_evidence"};
  const index = orderedPaths.indexOf(location.pathname as (typeof orderedPaths)[number]);
  const previous = orderedPaths[index - 1];
  const next = orderedPaths[index + 1];

  return (
    <section className="course-page min-w-0 space-y-5">
      <div className="course-page-header min-w-0 rounded-2xl bg-white p-5 sm:p-6">
        <h1 className="font-display text-3xl text-galala-blue">{title}</h1>
        <p className="mt-2 max-w-3xl text-sm text-slate-600">{description}</p>
      </div>
      {!canWrite&&<p role="status">{uiText("Read-only course file")}</p>}
      {outsideForm}
      <fieldset data-course-path={roots[location.pathname]} disabled={!canWrite&&location.pathname!=="/generate"} className="course-page-fields min-w-0 max-w-full space-y-6 rounded-2xl border-0 bg-white p-4 sm:p-6">{children}</fieldset>
      <div className="flex flex-wrap justify-between gap-3">
        <button
          type="button"
          onClick={() => previous && navigate(previous)}
          disabled={!previous}
          className="rounded-full border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700 disabled:opacity-40"
        >
          {t("actions.previous")}
        </button>
        <button
          type="button"
          onClick={() => next && navigate(next)}
          disabled={!next}
          className="rounded-full bg-galala-green px-5 py-3 text-sm font-semibold text-white shadow-sm disabled:opacity-40"
        >
          {t("actions.next")}
        </button>
      </div>
    </section>
  );
}

export default PageFrame;
