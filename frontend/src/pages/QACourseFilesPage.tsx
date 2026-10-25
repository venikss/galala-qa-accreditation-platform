import { uiText, useLocale } from '../i18n/ui';
import { Link } from "react-router-dom";

import QAPageHeader from "../components/qa/QAPageHeader";
import { useCourseData } from "../context/CourseDataContext";

const LINKED_INDICATORS = [
  ["2.4", "Approved course specifications"],
  ["3.1", "Teaching and learning methods"],
  ["3.4", "Assessment methods and weighting"],
  ["3.5", "Exam blueprints and outcome coverage"],
  ["3.7", "Assessment result analysis"],
  ["7.1", "Student feedback and improvement"],
  ["7.3", "Periodic course reports"],
];

function QACourseFilesPage() {useLocale();
  const { state } = useCourseData();
  const hasCourse = Boolean(state.course_info.course_code || state.course_info.course_name);

  return (
    <section className="space-y-5">
      <QAPageHeader
        eyebrow={uiText("Existing quality module")}
        title={uiText("Course Files")}
        description={uiText("The complete course specification, matrices, report, blueprint and supporting-documents workflow is retained as a quality-assurance evidence module.")}
      />

      <div className="grid gap-5 xl:grid-cols-[1fr_0.9fr]">
        <div className="rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">{uiText("Current browser course")}</div>
              <h2 className="mt-2 font-display text-3xl text-galala-blue">
                {hasCourse ? state.course_info.course_name || state.course_info.course_code : uiText("No course selected")}
              </h2>
              {hasCourse ? (
                <p className="mt-2 text-sm text-slate-500">
                  {state.course_info.course_code} · {state.course_info.academic_program || uiText("Program not selected")} · {state.course_info.academic_year || uiText("Year not selected")}
                </p>
              ) : (
                <p className="mt-2 text-sm text-slate-500">{uiText("Start the course module or import an existing course JSON file.")}</p>
              )}
            </div>
            <span className="rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-semibold text-galala-blue">
              {uiText("6 generated documents")}</span>
          </div>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to="/course-info" className="rounded-full bg-galala-blue px-5 py-3 text-sm font-semibold text-white">
              {hasCourse ? uiText("Continue course file") : uiText("Start course file")}
            </Link>
            <Link to="/generate" className="rounded-full border border-slate-200 px-5 py-3 text-sm font-semibold text-slate-700">
              {uiText("Generate course documents")}</Link>
          </div>
        </div>

        <div className="rounded-[2rem] border border-slate-200 bg-slate-50 p-7">
          <div className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">{uiText("Evidence connections")}</div>
          <h2 className="mt-2 font-display text-2xl text-galala-blue">{uiText("Used across the program file")}</h2>
          <div className="mt-5 space-y-2">
            {LINKED_INDICATORS.map(([code, label]) => (
              <div key={code} className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white px-4 py-3">
                <span className="rounded-lg bg-slate-100 px-2 py-1 text-xs font-bold text-galala-blue">{code}</span>
                <span className="text-sm text-slate-700">{uiText(label)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export default QACourseFilesPage;
