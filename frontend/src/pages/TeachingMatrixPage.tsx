import { uiText, useLocale } from '../i18n/ui';
import CourseCoverageSummary from "../components/CourseCoverageSummary";
import PageFrame from "../components/PageFrame";
import CourseTopicControls from "../components/CourseTopicControls";
import { useCourseData } from "../context/CourseDataContext";
import { cloOptionsToSelectOptions } from "../utils/outcomes";

function TeachingMatrixPage() {useLocale();
  const { state, updateValue } = useCourseData();
  const cloOptions = cloOptionsToSelectOptions(state);

  return (
    <PageFrame
      outsideForm={<CourseTopicControls />}
      title={uiText("Teaching Matrix")}
      description={uiText("Teaching topics stay linked to the weekly schedule, while each row now reuses the CLO definitions from the Course Learning Outcomes page.")}
    >
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {state.teaching_method_headers.map((header, index) => (
          <label key={index} className="block">
            <span className="text-sm font-semibold text-slate-700">{uiText("Method Header ")}{index + 1}</span>
            <input
              className="mt-2 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-galala-blue disabled:bg-slate-100"
              value={header}
              disabled={index < 6}
              onChange={(event) => updateValue(["teaching_method_headers", index], event.target.value)}
            />
          </label>
        ))}
      </div>

      <div className="space-y-5">
        {state.teaching_matrix.map((topic, topicIndex) => (
          <details data-course-path={`teaching_matrix.${topicIndex}`} key={topicIndex} open={topicIndex === 0} className="course-topic-section min-w-0 rounded-2xl border border-slate-200 p-4 sm:p-5">
            <summary className="cursor-pointer text-lg font-semibold text-galala-blue">
              {uiText("Topic ")}{topicIndex + 1}: {topic.topic_title || uiText("Linked from schedule")}
            </summary>
            <div className="course-scroll-region mt-4 min-w-0 max-w-full overflow-x-auto" role="region" tabIndex={0} aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("Teaching Matrix")} `}>
              <table className="min-w-[1000px] border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-100">
                    <th className="px-3 py-2">{uiText("CLO")}</th>
                    {state.teaching_method_headers.map((header, headerIndex) => (
                      <th key={headerIndex} className="px-3 py-2">
                        {header || uiText("Method {{value0}}", {value0: headerIndex + 1})}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {topic.rows.map((row, rowIndex) => (
                    <tr data-course-path={`teaching_matrix.${topicIndex}.rows.${rowIndex}`} key={rowIndex} className="border-b border-slate-100 text-center">
                      <td className="px-2 py-2 min-w-[260px]">
                        <select
                          className="w-full rounded-xl border border-slate-200 px-3 py-2 text-xs outline-none focus:border-galala-blue"
                          aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("CLO")} ${rowIndex + 1}`}
                          value={row.clo_index === null ? "" : String(row.clo_index)}
                          onChange={(event) =>
                            updateValue(
                              ["teaching_matrix", topicIndex, "rows", rowIndex],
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
                      {state.teaching_method_headers.map((_, headerIndex) => (
                        <td key={headerIndex} className="px-2 py-2">
                          <input
                            type="checkbox" aria-label={`${uiText("Topic ")} ${topicIndex + 1} ${uiText("CLO")} ${rowIndex + 1} ${uiText("Method")} ${headerIndex + 1}`}
                            checked={row.methods[`m${headerIndex + 1}`] ?? false}
                            onChange={(event) =>
                              updateValue(
                                ["teaching_matrix", topicIndex, "rows", rowIndex, "methods", `m${headerIndex + 1}`],
                                event.target.checked,
                              )
                            }
                          />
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

export default TeachingMatrixPage;
