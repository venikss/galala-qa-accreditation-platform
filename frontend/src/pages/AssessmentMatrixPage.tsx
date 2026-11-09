import { uiText, useLocale } from '../i18n/ui';
import CourseCoverageSummary from "../components/CourseCoverageSummary";
import PageFrame from "../components/PageFrame";
import CourseTopicControls from "../components/CourseTopicControls";
import { useCourseData } from "../context/CourseDataContext";
import { ASSESSMENT_COLUMN_KEYS } from "../types/course";
import { ASSESSMENT_MATRIX_LABELS } from "../utils/constants";
import { cloOptionsToSelectOptions } from "../utils/outcomes";

function AssessmentMatrixPage() {useLocale();
  const { state, updateValue } = useCourseData();
  const cloOptions = cloOptionsToSelectOptions(state);
  const topicOptions = state.schedule
    .filter((row) => row.topic)
    .map((row) => ({ value: row.week, label: `${uiText("Week {{value0}}",{value0:row.week})}: ${row.topic}` }));

  return (
    <PageFrame
      outsideForm={<CourseTopicControls />}
      title={uiText("Assessment Matrix")}
      description={uiText("Select the assessed topics manually, then reuse the CLO definitions from the Course Learning Outcomes page for each assessed row. Unused topic slots can stay empty.")}
    >
      <div className="rounded-3xl border border-slate-200 p-5">
        <h2 className="font-display text-xl text-galala-blue">{uiText("Assessed Topic Selection")}</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {state.assessment_topics.map((topic, index) => (
            <div key={index} className="rounded-2xl bg-slate-50 p-4">
              <div className="text-sm font-semibold text-slate-700">{uiText("Assessment Topic ")}{index + 1}</div>
              <select
                className="mt-3 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-galala-blue"
                aria-label={`${uiText("Assessment Topic ")} ${index + 1} ${uiText("Week")}`}
                value={topic.source_week ?? ""}
                onChange={(event) =>
                  updateValue(
                    ["assessment_topics", index, "source_week"],
                    event.target.value ? Number(event.target.value) : null,
                  )
                }
              >
                <option value="">{uiText("Select source week...")}</option>
                {topicOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
              <input
                className="mt-3 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-galala-blue"
                aria-label={`${uiText("Assessment Topic ")} ${index + 1} ${uiText("Custom title")}`}
                value={topic.title_override ?? topic.title}
                placeholder={uiText("Optional custom topic title")}
                onChange={(event) => updateValue(["assessment_topics", index, "title_override"], event.target.value)}
              />
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-5">
        {state.assessment_matrix.map((topic, topicIndex) => (
          <details data-course-path={`assessment_matrix.${topicIndex}`} key={topicIndex} open={topicIndex === 0} className="course-topic-section min-w-0 rounded-2xl border border-slate-200 p-4 sm:p-5">
            <summary className="cursor-pointer text-lg font-semibold text-galala-blue">
              {uiText("Topic ")}{topicIndex + 1}: {topic.topic_title || uiText("Choose an assessed topic above")}
            </summary>
            <div className="course-scroll-region mt-4 min-w-0 max-w-full overflow-x-auto" role="region" tabIndex={0} aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("Assessment Matrix")} `}>
              <table className="min-w-[1500px] border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-100">
                    <th className="px-3 py-2">{uiText("CLO")}</th>
                    {ASSESSMENT_COLUMN_KEYS.map((key) => (
                      <th key={key} className="px-3 py-2">
                        {uiText(ASSESSMENT_MATRIX_LABELS[key])}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {topic.rows.map((row, rowIndex) => (
                    <tr data-course-path={`assessment_matrix.${topicIndex}.rows.${rowIndex}`} key={rowIndex} className="border-b border-slate-100">
                      <td className="px-2 py-2 min-w-[280px]">
                        <select
                          className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs outline-none focus:border-galala-blue"
                          aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("CLO")} ${rowIndex + 1}`}
                          value={row.clo_index === null ? "" : String(row.clo_index)}
                          onChange={(event) =>
                            updateValue(
                              ["assessment_matrix", topicIndex, "rows", rowIndex],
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
                      {ASSESSMENT_COLUMN_KEYS.map((key) => (
                        <td key={key} className="px-2 py-2">
                          <label className="flex items-center justify-center">
                            <input
                              className="h-4 w-4 rounded border-slate-300 text-galala-green focus:ring-galala-green"
                              type="checkbox" aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("CLO")} ${rowIndex + 1} ${uiText(ASSESSMENT_MATRIX_LABELS[key])}`}
                              checked={Boolean(row.values[key])}
                              onChange={(event) =>
                                updateValue(
                                  ["assessment_matrix", topicIndex, "rows", rowIndex, "values", key],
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
        ))}
      </div>
      <CourseCoverageSummary />
    </PageFrame>
  );
}

export default AssessmentMatrixPage;
