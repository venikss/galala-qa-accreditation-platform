import { uiText, useLocale } from '../i18n/ui';
import ExaminationEditor from "../components/ExaminationEditor";
import PageFrame from "../components/PageFrame";
import CourseTopicControls from "../components/CourseTopicControls";
import { useCourseData } from "../context/CourseDataContext";
import { QUESTION_TYPE_KEYS } from "../types/course";
import { toNumber } from "../utils/derive";
import { QUESTION_TYPE_LABELS } from "../utils/constants";
import { cloOptionsToSelectOptions } from "../utils/outcomes";
import { validateState } from "../utils/validation";

function BlueprintPage() {useLocale();
  const { state, updateValue } = useCourseData();
  const cloOptions = cloOptionsToSelectOptions(state);
  const validation = validateState(state);
  const midtermTotal = state.blueprint_written.reduce(
    (topicTotal, topic) => topicTotal + topic.rows.reduce((rowTotal, row) => rowTotal + toNumber(row.marks.m), 0),
    0,
  );
  const finalTotal = state.blueprint_written.reduce(
    (topicTotal, topic) => topicTotal + topic.rows.reduce((rowTotal, row) => rowTotal + toNumber(row.marks.f), 0),
    0,
  );

  return (
    <PageFrame
      outsideForm={<><ExaminationEditor /><CourseTopicControls /></>}
      title={uiText("Blueprint for Written Exams")}
      description={uiText("Each assessed topic inherits its title from the Assessment Matrix section, and each blueprint row reuses the CLO definitions from the Course Learning Outcomes page. Unused topic slots can stay empty.")}
    >
      <p className="text-sm">{uiText("Legacy combined blueprint layout is retained below for existing templates. Examination-specific blueprints above use the selected assessment maximum.")}</p>
      <div className="grid gap-4 md:grid-cols-2">
        <div
          className={`rounded-2xl px-4 py-3 text-sm font-semibold ${
            validation.errors["blueprint.midterm_total"] ? "bg-red-50 text-red-700" : "bg-slate-50 text-slate-700"
          }`}
        >
          {uiText("M total: ")}{midtermTotal} / {state.assessments.find((row) => row.key === "midterm")?.max_marks || state.assessments.find((row) => row.key === "midterm")?.marks || "0"}
        </div>
        <div
          className={`rounded-2xl px-4 py-3 text-sm font-semibold ${
            validation.errors["blueprint.final_total"] ? "bg-red-50 text-red-700" : "bg-slate-50 text-slate-700"
          }`}
        >
          {uiText("F total: ")}{finalTotal} / {state.assessments.find((row) => row.key === "final_written")?.max_marks || state.assessments.find((row) => row.key === "final_written")?.marks || "0"}
        </div>
      </div>
      {validation.errors["blueprint.midterm_total"] ? (
        <p className="text-sm text-red-600">{uiText(validation.errors["blueprint.midterm_total"])}</p>
      ) : null}
      {validation.errors["blueprint.final_total"] ? (
        <p className="text-sm text-red-600">{uiText(validation.errors["blueprint.final_total"])}</p>
      ) : null}
      <div className="space-y-5">
        {state.blueprint_written.map((topic, topicIndex) => {
          if (!topic.topic_title.trim() && !topic.rows.some((row) => row.clo_index !== null || row.num_lectures || Object.values(row.marks).some(Boolean) || Object.values(row.question_types).some(Boolean))) return null;
          return (
          <details data-course-path={`blueprint_written.${topicIndex}`} key={topicIndex} open={topicIndex === 0} className="course-topic-section min-w-0 rounded-2xl border border-slate-200 p-4 sm:p-5">
            <summary className="cursor-pointer text-lg font-semibold text-galala-blue">
              {uiText("Topic ")}{topicIndex + 1}: {topic.topic_title || uiText("Choose an assessed topic first")}
            </summary>
            <div className="course-scroll-region mt-4 min-w-0 max-w-full overflow-x-auto" role="region" tabIndex={0} aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("Blueprint for Written Exams")} `}>
              <table className="min-w-[1600px] border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-100">
                    <th className="px-3 py-2">{uiText("CLO")}</th>
                    <th className="px-3 py-2">{uiText("Lectures")}</th>
                    <th className="px-3 py-2">{uiText("M")}</th>
                    <th className="px-3 py-2">{uiText("Q")}</th>
                    <th className="px-3 py-2">{uiText("F")}</th>
                    {QUESTION_TYPE_KEYS.map((key) => (
                      <th key={key} className="px-3 py-2">
                        {uiText(QUESTION_TYPE_LABELS[key])}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {topic.rows.map((row, rowIndex) => (
                    <tr data-course-path={`blueprint_written.${topicIndex}.rows.${rowIndex}`} key={rowIndex} className="border-b border-slate-100">
                      <td className="px-2 py-2 min-w-[280px]">
                        <select
                          className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs outline-none focus:border-galala-blue"
                          aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("CLO")} ${rowIndex + 1}`}
                          value={row.clo_index === null ? "" : String(row.clo_index)}
                          onChange={(event) =>
                            updateValue(
                              ["blueprint_written", topicIndex, "rows", rowIndex],
                              {...row,clo_index:event.target.value ? Number(event.target.value) : null,clo_id:event.target.value ? state.clos[Number(event.target.value)]?.id || null : null},
                            )
                          }
                        >
                          <option value="">{uiText("Select CLO...")}</option>
                          {cloOptions.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="px-2 py-2">
                        <input
                          className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs outline-none focus:border-galala-blue"
                          type="number" aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("Lectures")} ${rowIndex + 1}`}
                          value={row.num_lectures}
                          onChange={(event) =>
                            updateValue(
                              ["blueprint_written", topicIndex, "rows", rowIndex, "num_lectures"],
                              event.target.value,
                            )
                          }
                        />
                      </td>
                      {(["m", "q", "f"] as const).map((key) => (
                        <td key={key} className="px-2 py-2">
                          <input
                            className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs outline-none focus:border-galala-blue"
                            type="number" aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("Marks")} ${rowIndex + 1} ${key.toUpperCase()}`}
                            value={row.marks[key]}
                            onChange={(event) =>
                              updateValue(
                                ["blueprint_written", topicIndex, "rows", rowIndex, "marks", key],
                                event.target.value,
                              )
                            }
                          />
                        </td>
                      ))}
                      {QUESTION_TYPE_KEYS.map((key) => (
                        <td key={key} className="px-2 py-2">
                          <label className="flex items-center justify-center">
                            <input
                              className="h-4 w-4 rounded border-slate-300 text-galala-green focus:ring-galala-green"
                              type="checkbox" aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("Question format")} ${rowIndex + 1} ${uiText(QUESTION_TYPE_LABELS[key])}`}
                              checked={Boolean(row.question_types[key])}
                              onChange={(event) =>
                                updateValue(
                                  ["blueprint_written", topicIndex, "rows", rowIndex, "question_types", key],
                                  event.target.checked ? "1" : "",
                                )
                              }
                            />
                          </label>
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        );})}
      </div>
    </PageFrame>
  );
}

export default BlueprintPage;
