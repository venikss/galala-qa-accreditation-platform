import { uiText, useLocale } from '../i18n/ui';
import PageFrame from '../components/PageFrame';
import TimingSelect from '../components/TimingSelect';
import { useCourseData } from '../context/CourseDataContext';
import { assessmentTotal } from '../utils/derive';
import { validateState } from '../utils/validation';
const inputClass = 'w-full rounded-xl border border-slate-200 px-3 py-2 text-sm';
export default function AssessmentPage() {
  useLocale();
  const { state, updateValue } = useCourseData();
  const validation = validateState(state);
  const legacy = (state.policy?.profile ?? 'legacy') === 'legacy';
  function archive(index: number) {
    const row = state.assessments[index];
    const used = state.examinations?.some((exam) => exam.assessment_key === row.key) || state.blueprint_written.some((topic) => topic.rows.some((entry) => entry.assessment_key === row.key)) || state.course_report.assessments.some((item) => (item.key === 'projects' ? 'assignments' : item.key) === row.key && (item.questions || item.clo_indexes.length));
    if (used) { window.alert(uiText('This assessment is referenced by an examination or report. Remap those references before archiving.')); return; }
    if (window.confirm(uiText('Archive this assessment? Its saved values remain in course history.'))) updateValue(['assessments', index, 'archived'], true);
  }
  return <PageFrame title={uiText('Assessment Methods')} description={uiText('Define assessment activities, raw maximum marks and their contribution to the course grade separately.')}>
    <p className="rounded-xl bg-slate-50 p-4 text-sm">{uiText(legacy ? 'Legacy template policy: midterm 10%, final written 40%, remaining activities 50%.' : 'Flexible policy: active assessment weights must total 100%.')}</p>
    <div className="course-scroll-region min-w-0 max-w-full overflow-x-auto" role="region" tabIndex={0} aria-label={uiText("Assessment Methods")}><table className="min-w-[1000px] text-sm"><thead><tr>{['Method', 'Category', 'Timing', 'Maximum marks', 'Percentage', 'CLOs', 'Actions'].map((text) => <th className="p-2 text-start" key={text}>{uiText(text)}</th>)}</tr></thead><tbody>
      {state.assessments.map((row, index) => row.archived ? null : <tr data-course-path={`assessments.${index}`} className="border-b" key={row.id || row.key}>
        <td className="p-2"><input aria-label={`${uiText('Method')} ${index + 1}`} className={inputClass} value={row.label} onChange={(e) => updateValue(['assessments', index, 'label'], e.target.value)} />{(row.category || row.key) === 'other' && <input aria-label={`${uiText('Other assessment description')} ${index + 1}`} placeholder={uiText('Other assessment description')} className={inputClass} value={row.other_description || ''} onChange={(e) => updateValue(['assessments', index, 'other_description'], e.target.value)} />}</td>
        <td className="p-2"><select aria-label={`${uiText('Category')} ${index + 1}`} className={inputClass} value={row.category || row.key} onChange={(e) => updateValue(['assessments', index, 'category'], e.target.value)}>{Array.from(new Set([row.category || row.key, 'midterm', 'final_written', 'coursework', 'practical', 'oral', 'other'])).map((key) => <option key={key} value={key}>{uiText(key)}</option>)}</select></td>
        <td className="p-2"><TimingSelect ariaLabel={`${uiText("Timing")} ${row.label}`} value={row.timing} onChange={(value) => updateValue(['assessments', index, 'timing'], value)} selectClassName={inputClass} inputClassName={inputClass}/></td>
        <td className="p-2"><input aria-label={`${uiText('Maximum marks')} ${row.label}`} type="number" min="0" step="any" className={inputClass} value={row.max_marks ?? row.marks} onChange={(e) => updateValue(['assessments', index, 'max_marks'], e.target.value)} /></td>
        <td className="p-2"><input aria-label={`${uiText('Percentage')} ${row.label}`} type="number" min="0" max="100" step="any" className={inputClass} value={row.percentage} onChange={(e) => updateValue(['assessments', index, 'percentage'], e.target.value)}/></td>
        <td className="p-2"><select multiple aria-label={`${uiText('CLOs')} ${row.label}`} className={inputClass} value={row.clo_ids || []} onChange={(e) => updateValue(['assessments', index, 'clo_ids'], Array.from(e.target.selectedOptions, (option) => option.value))}>{state.clos.filter((clo) => clo.clo_code && clo.clo_text).map((clo) => <option key={clo.id} value={clo.id}>{clo.clo_code}: {clo.clo_text}</option>)}</select></td>
        <td className="p-2"><button type="button" onClick={() => archive(index)}>{uiText('Archive')}</button></td>
      </tr>)}
    </tbody></table></div>
    <button className="rounded-xl border px-4 py-2" type="button" onClick={() => { const id = crypto.randomUUID(); updateValue(['assessments'], [...state.assessments, {id, key: id, label: '', category: 'other', other_description: '', timing: '', marks: '', max_marks: '', percentage: '', clo_ids: []}]); }}>{uiText('Add assessment')}</button>
    <p className="font-semibold">{uiText('Assessment total: ')}{assessmentTotal(state)}% / 100%</p>
    {validation.issues.filter((issue) => issue.tab === '/assessment').map((issue) => <p role="alert" className="text-sm text-red-700" key={issue.key}>{uiText(issue.message)}</p>)}
  </PageFrame>;
}
