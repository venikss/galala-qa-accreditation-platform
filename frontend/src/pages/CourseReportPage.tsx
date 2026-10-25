import { uiText, useLocale } from '../i18n/ui';
import { useEffect,useRef,useState } from "react";

import CourseImprovementLinks from "../components/CourseImprovementLinks";
import FormField from "../components/FormField";
import PageFrame from "../components/PageFrame";
import ReportInsights from "../components/ReportInsights";
import { useCourseData } from "../context/CourseDataContext";
import { GRADE_KEYS } from "../types/course";
import { ACADEMIC_DEGREES, FEEDBACK_MEANS, FEEDBACK_TIMING } from "../utils/constants";
import { cloOptionsToSelectOptions } from "../utils/outcomes";
import { applySisImport, parseSisWorkbook, SisImportError } from "../utils/sisImport";
import { validateState } from "../utils/validation";

function CourseReportPage() {useLocale();
  const { state, remoteCourse, updateValue, replaceState } = useCourseData();
  const currentCourseId=useRef(remoteCourse?.id);currentCourseId.current=remoteCourse?.id;
  const active=useRef(true);useEffect(()=>{active.current=true;return()=>{active.current=false;};},[]);
  const validation = validateState(state);
  const [importMessage, setImportMessage] = useState("");
  const [sisSummary, setSisSummary] = useState<ReturnType<typeof parseSisWorkbook> | null>(null);
  const [importedSisFileName, setImportedSisFileName] = useState("");
  const cloOptions = cloOptionsToSelectOptions(state);

  function toggleMeasuredClo(assessmentIndex: number, cloIndex: number) {
    const current = state.course_report.assessments[assessmentIndex]?.clo_indexes ?? [];
    const next = current.includes(cloIndex)
      ? current.filter((value) => value !== cloIndex)
      : [...current, cloIndex].sort((left, right) => left - right);

    updateValue(["course_report", "assessments", assessmentIndex], {...state.course_report.assessments[assessmentIndex],clo_indexes:next,clo_ids:next.flatMap((index)=>state.clos[index]?.id?[state.clos[index].id!]:[])});
  }

  async function handleSisImport(file: File | null) {
    if (!file) {
      return;
    }

    try {
      const summary = parseSisWorkbook(await file.arrayBuffer());
      if (!window.confirm(`${uiText("Confirm results import for this course offering")}: ${state.course_info.course_code}, ${state.course_info.academic_year}, ${state.course_info.semester}. ${summary.studentsStarted} / ${summary.studentsCompleted} / ${summary.studentsPassed}`)) return;
      const next=applySisImport(state, summary);
      const digest=await crypto.subtle.digest("SHA-256",await file.arrayBuffer());
      next.course_report.results_source={filename:file.name,sha256:Array.from(new Uint8Array(digest),(byte)=>byte.toString(16).padStart(2,"0")).join(""),imported_at:new Date().toISOString(),course_code:state.course_info.course_code,academic_year:state.course_info.academic_year,semester:state.course_info.semester,method:"local_grade_workbook"};
      if (!active.current || currentCourseId.current!==remoteCourse?.id) return;
      replaceState(next);
      setSisSummary(summary);
       setImportedSisFileName(file.name);
      setImportMessage(
        `SIS import complete: ${summary.studentsStarted} students, ${summary.studentsCompleted} completed, ${summary.studentsPassed} passed.`,
      );
    } catch (error) {
      setSisSummary(null);
      setImportedSisFileName("");
      if (error instanceof SisImportError) {
        setImportMessage(error.message);
      } else {
        setImportMessage("The SIS file could not be imported.");
      }
    }
  }

  return (
    <PageFrame
      title={uiText("Course Report")}
      description={uiText("Complete the staff, assessment, results, feedback, and development sections used by the report template.")}
    >
      <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="grid gap-4 lg:grid-cols-[1.1fr_2fr]">
          <div className="block rounded-2xl border border-slate-200 p-4">
            <div className="text-sm font-semibold text-slate-700">{uiText("Import SIS Grades Excel Sheet")}</div>
            <label
              htmlFor="sis-import"
              className="mt-3 inline-flex cursor-pointer items-center rounded-full bg-galala-blue px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-galala-blue/90"
            >
              {uiText("Choose Excel file")}</label>
            <input
              id="sis-import"
              className="hidden"
              type="file"
              accept=".xlsx,.xls,application/vnd.ms-excel,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
              onChange={(event) => {
                void handleSisImport(event.target.files?.[0] ?? null);
                event.target.value = "";
              }}
            />
            <div className="mt-3 text-sm text-slate-600">
              {importedSisFileName ? uiText("Imported file: {{value0}}", {value0: importedSisFileName}) : uiText("No SIS file imported yet.")}
            </div>
            <div className="mt-3 text-xs text-slate-500">
              {uiText("Upload the fixed SIS grade export to auto-fill students started, completed, absent, passed, and grade distribution.")}</div>
          </div>
          <div className="rounded-2xl bg-slate-50 p-4 text-sm text-slate-600">
            <div className="font-semibold text-slate-700">{uiText("Connected report data")}</div>
            <div className="mt-2">
              {uiText("Imported SIS values are written into the same shared state used by autosave, JSON export/import, and document generation.")}</div>
            {importedSisFileName ? (
              <div className="mt-3 inline-flex items-center rounded-full bg-galala-green/10 px-3 py-1 text-xs font-semibold text-galala-green">
                {uiText("Imported successfully: ")}{importedSisFileName}
              </div>
            ) : null}
            {importMessage ? <div className="mt-3 text-slate-700">{uiText(importMessage)}</div> : null}
          </div>
        </div>
      </div>

      <label className="block text-sm">{uiText("Course delivery status")}<select aria-label={uiText("Course delivery status")} className="ms-3 rounded border p-2" value={state.course_report.delivery_status || "delivered"} onChange={(e) => updateValue(["course_report", "delivery_status"], e.target.value)}><option value="delivered">{uiText("Delivered")}</option><option value="not_delivered">{uiText("Not delivered")}</option><option value="zero_enrollment">{uiText("Zero enrollment")}</option></select></label>
      {state.course_report.delivery_status && state.course_report.delivery_status !== "delivered" && <FormField label={uiText("Not applicable reason")} value={state.course_report.not_applicable_reason || ""} onChange={(value) => updateValue(["course_report", "not_applicable_reason"], value)} required />}
      {validation.issues.filter((issue) => issue.tab === "/course-report").map((issue) => <p role="alert" className="text-red-700 text-sm" key={issue.key}>{uiText(issue.message)}</p>)}
      {state.course_report.results_source&&<p className="rounded border p-3 text-sm">{uiText("Results source")}: {state.course_report.results_source.filename} · {state.course_report.results_source.course_code} · {state.course_report.results_source.academic_year} · {state.course_report.results_source.semester}</p>}
      <ReportInsights report={state.course_report} sisSummary={sisSummary} />

      <div className="grid gap-5 md:grid-cols-4">
        {(
          [
            ["ta_part_time", "Teaching Assistants Part-Time"],
            ["ta_full_time", "Teaching Assistants Full-Time"],
            ["staff_part_time", "Faculty Staff Part-Time"],
            ["staff_full_time", "Faculty Staff Full-Time"],
          ] as const
        ).map(([key, label]) => (
          <FormField
            key={key}
            label={label}
            type="number"
            fieldPath={`course_report.${key}`}
            value={state.course_report[key]}
            onChange={(value) => updateValue(["course_report", key], value)}
          />
        ))}
      </div>

      <div className="space-y-4">
        <h2 className="font-display text-2xl text-galala-blue">{uiText("Instructors")}</h2>
        <div className="grid gap-4">
          {state.course_report.instructors.map((instructor, index) => (
            <div key={index} className="grid gap-4 md:grid-cols-4">
              <FormField
                label={uiText("Instructor {{value0}} Name", {value0: index + 1})}
                value={instructor.name}
                onChange={(value) => updateValue(["course_report", "instructors", index, "name"], value)}
              />
              <FormField
                label={uiText("Specialty")}
                value={instructor.specialty}
                onChange={(value) => updateValue(["course_report", "instructors", index, "specialty"], value)}
              />
              <FormField
                label={uiText("Academic Degree")}
                type="select"
                options={ACADEMIC_DEGREES}
                value={instructor.degree}
                onChange={(value) => updateValue(["course_report", "instructors", index, "degree"], value)}
              />
              <FormField
                label={uiText("Department")}
                value={instructor.department}
                onChange={(value) => updateValue(["course_report", "instructors", index, "department"], value)}
              />
            </div>
          ))}
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-3">
        {(
          [
            ["theoretical", "Theoretical Hours"],
            ["training", "Training Hours"],
            ["field", "Field Hours"],
            ["self_learning", "Self-Learning Hours"],
            ["other", "Other Hours"],
            ["weeks", "Weeks of Study"],
          ] as const
        ).map(([key, label]) => (
          <FormField
            key={key}
            label={label}
            type="number"
            fieldPath={`course_report.teaching_hours.${key}`}
            value={state.course_report.teaching_hours[key]}
            onChange={(value) => updateValue(["course_report", "teaching_hours", key], value)}
          />
        ))}
      </div>

      <FormField
        label={uiText("Teaching Notes")}
        type="textarea"
        rows={4}
        fieldPath="course_report.teaching_notes"
        value={state.course_report.teaching_notes}
        onChange={(value) => updateValue(["course_report", "teaching_notes"], value)}
      />
      <FormField
        label={uiText("Teaching Hours Notes")}
        type="textarea"
        rows={4}
        fieldPath="course_report.teaching_hours_notes"
        value={state.course_report.teaching_hours_notes}
        onChange={(value) => updateValue(["course_report", "teaching_hours_notes"], value)}
      />

      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-sm">
          <thead>
            <tr className="bg-slate-100 text-left">
              <th className="px-3 py-3">{uiText("Assessment")}</th>
              <th className="px-3 py-3">{uiText("Timing")}</th>
              <th className="px-3 py-3">{uiText("Marks")}</th>
              <th className="px-3 py-3">{uiText("Questions")}</th>
              <th className="px-3 py-3">{uiText("Measured CLOs")}</th>
            </tr>
          </thead>
          <tbody>
            {state.course_report.assessments.map((assessment, index) => (
              <tr data-course-path={`course_report.assessments.${index}`} key={assessment.key} className="border-b border-slate-100">
                <td className="px-2 py-2 font-semibold text-slate-600">{uiText(assessment.label)}</td>
                <td className="px-2 py-2 min-w-[220px]">
                  <input
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-600 outline-none"
                    aria-label={`${assessment.label} ${uiText("Timing")}`}
                    value={assessment.date}
                    placeholder={uiText("Set in Assessment Methods")}
                    readOnly
                  />
                </td>
                <td className="px-2 py-2">
                  <input
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-600 outline-none"
                    aria-label={`${assessment.label} ${uiText("Marks")}`}
                    value={assessment.marks}
                    placeholder={uiText("Set in Assessment Methods")}
                    readOnly
                  />
                </td>
                <td className="px-2 py-2">
                  <input
                    className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-galala-blue"
                    aria-label={`${assessment.label} ${uiText("Questions")}`}
                    value={assessment.questions}
                    onChange={(event) =>
                      updateValue(["course_report", "assessments", index, "questions"], event.target.value)
                    }
                  />
                </td>
                <td className="px-2 py-2">
                  <div className="max-h-40 min-w-[280px] overflow-y-auto rounded-xl border border-slate-200 bg-white p-3">
                    {cloOptions.length ? (
                      <div className="space-y-2">
                        {cloOptions.map((option) => {
                          const isChecked = assessment.clo_indexes.includes(Number(option.value));
                          return (
                            <label
                              key={option.value}
                              className={`flex cursor-pointer items-start gap-2 rounded-lg px-2 py-1 transition ${
                                isChecked ? "bg-galala-green/10 text-slate-900" : "text-slate-700 hover:bg-slate-50"
                              }`}
                            >
                              <input
                                type="checkbox"
                                className="mt-1 h-4 w-4 rounded border-slate-300 text-galala-green focus:ring-galala-green"
                                checked={isChecked}
                                onChange={() => toggleMeasuredClo(index, Number(option.value))}
                              />
                              <span className="text-sm">{option.label}</span>
                            </label>
                          );
                        })}
                      </div>
                    ) : (
                      <div className="text-sm text-slate-500">
                        {uiText("Add CLO Code and CLO Text rows on the Course Learning Outcomes page first.")}</div>
                    )}
                  </div>
                  <div className="mt-2 text-xs text-slate-500">
                    {uiText("Timing and marks are inherited from Assessment Methods. Click the CLOs that are measured by this assessment.")}</div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <FormField
        label={uiText("Assessment Comment")}
        type="textarea"
        rows={5}
        fieldPath="course_report.assessment_comment"
        value={state.course_report.assessment_comment}
        onChange={(value) => updateValue(["course_report", "assessment_comment"], value)}
      />

      <div className="grid gap-5 md:grid-cols-3">
        {(
          [
            ["students_started", "Students Started"],
            ["students_completed", "Students Completed"],
            ["students_absent", "Students Absent"],
            ["students_passed", "Students Passed"],
            ["students_failed", "Students Failed"],
            ["pct_success", "Success %"],
            ["pct_failure", "Failure %"],
            ["feedback_count", "Feedback Count"],
          ] as const
        ).map(([key, label]) => (
          <FormField
            key={key}
            label={label}
            type="number"
            readOnly={key === "students_failed" || key === "pct_success" || key === "pct_failure"}
            fieldPath={`course_report.${key}`}
            value={state.course_report[key]}
            onChange={(value) => updateValue(["course_report", key], value)}
            warning={validation.warnings[`course_report.${key}`]}
            error={validation.errors[`course_report.${key}`]}
          />
        ))}
        <FormField
          label={uiText("Feedback Percentage")}
          fieldPath="course_report.feedback_percentage"
          value={state.course_report.feedback_percentage}
          onChange={() => undefined}
          readOnly
        />
      </div>

      <div className="rounded-3xl border border-slate-200 p-5">
        <h2 className="font-display text-2xl text-galala-blue">{uiText("Grade Distribution")}</h2>
        <div className="mt-2 text-sm text-slate-500">
          {uiText("Imported SIS grades map to A+, A, B+, B, C+, C, D+, and D. Failed students remain counted through the report totals rather than a separate grade bucket.")}</div>
        <div className="mt-4 grid gap-4 md:grid-cols-4 xl:grid-cols-8">
          {GRADE_KEYS.map((key) => (
            <div key={key} data-course-path={`course_report.grade_counts.${key}`} className="rounded-2xl bg-slate-50 p-4">
              <div className="text-sm font-semibold text-slate-700">{({aplus:"A+",a:"A",bplus:"B+",b:"B",cplus:"C+",c:"C",dplus:"D+",d:"D"} as Record<string,string>)[key]}</div>
              <input
                className="mt-3 w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-galala-blue"
                type="number" min="0" step="1" aria-label={`${uiText("Grade count")} ${key.replace("plus", "+").toUpperCase()}`}
                value={state.course_report.grade_counts[key]}
                onChange={(event) => updateValue(["course_report", "grade_counts", key], event.target.value)}
              />
              <div className="mt-3 text-xs text-slate-500">{state.course_report.grade_pcts[key]}%</div>
            </div>
          ))}
        </div>
      </div>

      <FormField
        label={uiText("Student Results Comment")}
        type="textarea"
        rows={4}
        fieldPath="course_report.student_results_comment"
        value={state.course_report.student_results_comment}
        onChange={(value) => updateValue(["course_report", "student_results_comment"], value)}
      />

      <div className="grid gap-5 md:grid-cols-2">
        <FormField
          label={uiText("Feedback Means")}
          type="select"
          options={FEEDBACK_MEANS}
          fieldPath="course_report.feedback_means"
          value={state.course_report.feedback_means}
          onChange={(value) => updateValue(["course_report", "feedback_means"], value)}
        />
        <FormField
          label={uiText("Feedback Timing")}
          type="select"
          options={FEEDBACK_TIMING}
          fieldPath="course_report.feedback_timing"
          value={state.course_report.feedback_timing}
          onChange={(value) => updateValue(["course_report", "feedback_timing"], value)}
        />
      </div>

      <FormField
        label={uiText("Important Points of Satisfaction")}
        type="textarea"
        rows={4}
        fieldPath="course_report.satisfaction_points"
        value={state.course_report.satisfaction_points}
        onChange={(value) => updateValue(["course_report", "satisfaction_points"], value)}
      />
      <FormField
        label={uiText("Important Points of Dissatisfaction")}
        type="textarea"
        rows={4}
        fieldPath="course_report.dissatisfaction_points"
        value={state.course_report.dissatisfaction_points}
        onChange={(value) => updateValue(["course_report", "dissatisfaction_points"], value)}
      />
      <FormField
        label={uiText("Instructors Reflection")}
        type="textarea"
        rows={5}
        fieldPath="course_report.instructors_reflection"
        value={state.course_report.instructors_reflection}
        onChange={(value) => updateValue(["course_report", "instructors_reflection"], value)}
      />
      <FormField
        label={uiText("Course Enhancement")}
        type="textarea"
        rows={5}
        fieldPath="course_report.course_enhancement"
        value={state.course_report.course_enhancement}
        onChange={(value) => updateValue(["course_report", "course_enhancement"], value)}
      />

      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-sm">
          <thead>
            <tr className="bg-slate-100 text-left">
              <th className="px-3 py-3">{uiText("Points")}</th>
              <th className="px-3 py-3">{uiText("Actions")}</th>
              <th className="px-3 py-3">{uiText("Methods")}</th>
              <th className="px-3 py-3">{uiText("Notes")}</th>
            </tr>
          </thead>
          <tbody>
            {state.course_report.dev_plan.map((row, index) => (
              <tr data-course-path={`course_report.dev_plan.${index}`} key={index} className="border-b border-slate-100 align-top">
                {(["points", "actions", "methods", "notes"] as const).map((field) => (
                  <td key={field} className="px-2 py-2">
                    <textarea
                      className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-galala-blue"
                      rows={3} aria-label={`${uiText("Development plan")} ${index + 1} ${uiText(field)}`}
                      value={row[field]}
                      onChange={(event) =>
                        updateValue(["course_report", "dev_plan", index, field], event.target.value)
                      }
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <CourseImprovementLinks />
    </PageFrame>
  );
}

export default CourseReportPage;
