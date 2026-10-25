import { uiText, useLocale } from '../i18n/ui';
import SemesterTimetable from "../components/SemesterTimetable";
import CourseDocumentIntake from "../components/CourseDocumentIntake";
import PageFrame from "../components/PageFrame";
import { useCourseData } from "../context/CourseDataContext";
import { validateState } from "../utils/validation";

const inputClass =
  "w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-galala-blue";

function SchedulePage() {useLocale();
  const { state, updateValue } = useCourseData();
  const validation = validateState(state);

  return (
    <PageFrame
      title={uiText("Weekly Schedule")}
      description={uiText("Enter weekly topics and hours manually. These topics feed the matrices; Semester Schedule records the timetable separately.")}
    >
      <label className="block text-sm">{uiText("Number of teaching weeks")}<input type="number" min="1" max="52" disabled={Boolean(state.sources?.policy_revision)} aria-label={uiText("Number of teaching weeks")} className={inputClass} value={state.policy?.week_count || state.schedule.length} onChange={(e) => { const count = Number(e.target.value); if (Number.isInteger(count) && count >= 1 && count <= 52) updateValue(["policy"], {...state.policy, profile: state.policy?.profile || "legacy", week_count: count}); }} /></label>
      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-sm">
          <thead>
            <tr className="bg-slate-100 text-left">
              <th className="px-3 py-3">{uiText("Week")}</th>
              <th className="px-3 py-3">{uiText("Topic")}</th>
              <th className="px-3 py-3">{uiText("Activities")}</th><th className="px-3 py-3">{uiText("CLOs")}</th>
              <th className="px-3 py-3">{uiText("Total Hours")}</th>
              <th className="px-3 py-3">{uiText("Theoretical")}</th>
              <th className="px-3 py-3">{uiText("Training")}</th>
              <th className="px-3 py-3">{uiText("Self-Learning")}</th>
              <th className="px-3 py-3">{uiText("Other")}</th>
            </tr>
          </thead>
          <tbody>
            {state.schedule.map((row, index) => (
              <tr data-course-path={`schedule.${index}`} key={row.week} className="border-b border-slate-100 align-top">
                <td className="px-2 py-2 text-center font-semibold text-slate-600">{row.week}</td>
                <td className="px-2 py-2">
                  <input
                    aria-label={`${uiText("Week")} ${row.week} ${uiText("Topic")}`}
                    className={inputClass}
                    value={row.topic}
                    onChange={(event) => updateValue(["schedule", index, "topic"], event.target.value)}
                  />
                </td>
                <td className="p-2"><input className={inputClass} aria-label={`${uiText("Week")} ${row.week} ${uiText("Activities")}`} value={row.activities || ""} onChange={(e) => updateValue(["schedule",index,"activities"],e.target.value)} /></td>
                <td className="p-2"><select multiple className={inputClass} aria-label={`${uiText("Week")} ${row.week} ${uiText("CLOs")}`} value={row.clo_ids || []} onChange={(e) => updateValue(["schedule",index,"clo_ids"],Array.from(e.target.selectedOptions,(option)=>option.value))}>{state.clos.filter((clo)=>clo.clo_code&&clo.clo_text).map((clo)=><option key={clo.id} value={clo.id}>{clo.clo_code}</option>)}</select></td>
                {(
                  [
                    "total_weekly_hours",
                    "theoretical_hours",
                    "training_hours",
                    "self_learning_hours",
                    "other_hours",
                  ] as const
                ).map((field) => (
                  <td key={field} className="px-2 py-2">
                    <input
                      className={`${inputClass} ${
                        validation.errors[`schedule.${index}.total_weekly_hours`] && field === "total_weekly_hours"
                          ? "border-red-500 bg-red-50"
                          : ""
                      }`}
                      type="number" min="0" max={state.policy?.max_weekly_hours || 40} step="any"
                      aria-label={`${uiText("Week")} ${row.week} ${uiText(field)}`}
                      value={row[field]}
                      onChange={(event) => updateValue(["schedule", index, field], event.target.value)}
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {validation.issues.filter((issue) => issue.tab === "/schedule").map((issue) => <p role="alert" className="text-red-700 text-sm" key={issue.key}>{uiText(issue.message)}</p>)}
      {validation.warnings["schedule.0.total_weekly_hours"] ? (
        <p className="text-sm text-amber-600">
          {uiText("Weekly hours are checked for consistency row by row while you edit.")}</p>
      ) : null}
      <SemesterTimetable />
      <CourseDocumentIntake kind="schedule" />
    </PageFrame>
  );
}

export default SchedulePage;
