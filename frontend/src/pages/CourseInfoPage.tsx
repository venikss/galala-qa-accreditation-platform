import { uiText, useLocale } from '../i18n/ui';
import { useEffect, useMemo, useState } from "react";

import {api} from "../shared/api/client";
import CourseOfficialSources from "../components/CourseOfficialSources";
import FormField from "../components/FormField";
import PageFrame from "../components/PageFrame";
import SearchableCombobox from "../components/SearchableCombobox";
import { useCourseData } from "../context/CourseDataContext";
import { ACADEMIC_LEVELS, COURSE_TYPES, SEMESTERS } from "../utils/constants";
import { academicYearOptions } from "../utils/derive";
import {
  applyCatalogCourseSelection,
  emptyCatalogData,
  findCatalogCourse,
  findCatalogProgram,
  loadCatalogData,
  type CatalogCourseRecord,
} from "../utils/catalogs";
import { validateState } from "../utils/validation";

function CourseInfoPage() {useLocale();
  const { state, remoteCourse, updateValue, replaceState } = useCourseData();
  const validation = validateState(state);
  const [catalogs, setCatalogs] = useState(emptyCatalogData());
  const [catalogError, setCatalogError] = useState("");
  const [courseLookup, setCourseLookup] = useState("");
  const [officialFields,setOfficialFields] = useState<string[]>([]);
  useEffect(()=>{
    let active=true;setOfficialFields([]);
    if(remoteCourse?.workspace&&state.sources?.catalog_revision)api<{catalogs:{id:string;payload:{courses:Record<string,unknown>[]}}[]}>(`/record-workspaces/${remoteCourse.workspace}/course-sources/`).then((data)=>{
      const entry=data.catalogs?.find((source)=>source.id===state.sources?.catalog_revision)?.payload.courses?.find((course)=>course.code===state.course_info.course_code);
      const fields:Record<string,string>={title:'course_name',code:'course_code',credit_theoretical:'credit_theoretical',credit_practical:'credit_practical',credit_other:'credit_other',level:'academic_level',course_type:'course_type',department:'department',faculty:'faculty',academic_program:'academic_program'};
      if(active&&entry)setOfficialFields(Object.entries(fields).filter(([key])=>entry[key]!==undefined&&entry[key]!==null&&String(entry[key]).trim()).map(([,field])=>field));
    }).catch(()=>undefined);
    return()=>{active=false;};
  },[remoteCourse?.workspace,state.sources?.catalog_revision,state.course_info.course_code]);
  const officialLocked=(field:string)=>Boolean(state.sources?.catalog_revision)&&(['course_name','course_code'].includes(field)||officialFields.includes(field));

  useEffect(() => {
    let active = true;
    loadCatalogData()
      .then((data) => {
        if (!active) {
          return;
        }
        setCatalogs(data);
        setCatalogError("");
      })
      .catch(() => {
        if (!active) {
          return;
        }
        setCatalogError("Catalog options could not be loaded. Manual entry is still available.");
      });

    return () => {
      active = false;
    };
  }, []);

  const courseOptions = useMemo(
    () =>
      catalogs.courses.map((course) => ({
        value: course.id,
        label: course.label,
        secondaryLabel: [course.academic_program, course.department].filter(Boolean).join(" | "),
        keywords: [
          course.course_code,
          course.course_name,
          course.academic_program ?? "",
          course.department ?? "",
          course.faculty ?? "",
        ],
      })),
    [catalogs.courses],
  );
  const selectedCourse = useMemo(() => findCatalogCourse(catalogs, state), [catalogs, state]);
  const selectedProgram = useMemo(
    () => findCatalogProgram(catalogs, state.course_info.academic_program),
    [catalogs, state.course_info.academic_program],
  );

  function selectCatalogCourse(optionValue: string) {
    const course = catalogs.courses.find((item) => item.id === optionValue) as CatalogCourseRecord | undefined;
    if (!course) {
      return;
    }
    if (state.sources?.catalog_revision) { window.alert(uiText("Official catalog fields are pinned. Use Compare and apply sources to change them.")); return; }
    if (state.course_info.course_code && state.course_info.course_code !== course.course_code && !window.confirm(uiText("Replace course identity? Review dependent mappings after this change."))) return;
    replaceState(applyCatalogCourseSelection(state, course));
    setCourseLookup(course.label);
  }

  return (
    <PageFrame
      title={uiText("Course Information")}
      description={uiText("Enter the master identity and approval details that drive every generated document.")}
    >
      <CourseOfficialSources />
      <div className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
          <SearchableCombobox
            label={uiText("Course Catalog")}
            value={courseLookup}
            options={courseOptions}
            onChange={setCourseLookup}
            onSelectOption={(option) => selectCatalogCourse(option.value)}
            placeholder={uiText("Search by course code or name...")}
            helperText={uiText("Select once to auto-fill the linked course name, code, faculty, department, program, and level.")}
          />
          <div className="mt-4 flex justify-end">
            <button
              type="button"
              className="rounded-full border border-slate-200 px-4 py-2 text-sm font-semibold text-slate-600"
              onClick={() => setCourseLookup("")}
            >
              {uiText("Clear catalog search")}</button>
          </div>
        </div>
        <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5 text-sm text-slate-600">
          <div className="font-semibold text-slate-700">{uiText("Catalog-driven fields")}</div>
          <div className="mt-2">
            {uiText("Legacy bundled catalog suggestions originate from extracted qualification descriptions and study plans. They are not approval records. Select reviewed official sources above for authoritative data.")}</div>
          {selectedCourse ? (
            <div className="mt-4 space-y-2 rounded-2xl border border-slate-200 bg-white p-4">
              <div className="text-sm font-semibold text-slate-700">{uiText("Official study-plan data")}</div>
              <div>{uiText("Requirement category: ")}{selectedCourse.requirement_category || uiText("Not listed")}</div>
              <div>{uiText("Official credit hours: ")}{selectedCourse.credit_hours || uiText("Not listed")}</div>
              <div>{uiText("Prerequisites: ")}{selectedCourse.prerequisites || uiText("None listed")}</div>
              <div>
                {uiText("Weekly hours: ")}{selectedCourse.weekly_theoretical_hours || "0"} {uiText(" theoretical /")}{" "}
                {selectedCourse.weekly_practical_hours || "0"} {uiText(" practical / ")}{selectedCourse.weekly_other_hours || "0"}{" "}
                {uiText("other")}</div>
              {selectedCourse.tracks?.length ? (
                <div>{uiText("Track(s): ")}{selectedCourse.tracks.join(", ")}</div>
              ) : null}
              {selectedCourse.qualification_outcomes?.length ? (
                <div>
                  {uiText("Qualification outcomes: ")}{selectedCourse.qualification_outcomes.join(", ")}
                </div>
              ) : null}
              <div className="text-xs text-slate-500">
                {uiText("Credit-hour splits and any study-plan fields not stated in the source remain manual so the app does not invent official data.")}</div>
            </div>
          ) : null}
          {selectedProgram ? (
            <div className="mt-4 rounded-2xl border border-slate-200 bg-white p-4">
              <div className="text-sm font-semibold text-slate-700">{selectedProgram.name}</div>
              <div className="mt-2 text-xs text-slate-500">
                {uiText("Program total credit hours: ")}{selectedProgram.totalCreditHours || uiText("Not listed")} {uiText(" | Academic levels:")}{" "}
                {selectedProgram.academicLevelsCount || uiText("Not listed")}
              </div>
            </div>
          ) : null}
          {catalogError ? <div className="mt-3 text-red-600">{uiText(catalogError)}</div> : null}
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        <FormField
          label={uiText("Course Name")}
          readOnly={officialLocked("course_name")}
          fieldPath="course_info.course_name"
          value={state.course_info.course_name}
          onChange={(value) => updateValue(["course_info", "course_name"], value)}
          required
        />
        <FormField
          label={uiText("Course Code")}
          readOnly={officialLocked("course_code")}
          fieldPath="course_info.course_code"
          value={state.course_info.course_code}
          onChange={(value) => updateValue(["course_info", "course_code"], value.toUpperCase())}
          required
        />
        <SearchableCombobox
          label={uiText("Department")}
          readOnly={officialLocked("department")}
          fieldPath="course_info.department"
          value={state.course_info.department}
          options={catalogs.departments}
          onChange={(value) => updateValue(["course_info", "department"], value)}
          placeholder={uiText("Choose or type a department...")}
          required
        />
        <SearchableCombobox
          label={uiText("Faculty / Institute")}
          readOnly={Boolean(remoteCourse?.workspace) || officialLocked("faculty")}
          fieldPath="course_info.faculty"
          value={state.course_info.faculty}
          options={catalogs.faculties}
          onChange={(value) => updateValue(["course_info", "faculty"], value)}
          placeholder={uiText("Choose or type a faculty...")}
          required
        />
        <FormField
          label={uiText("University")}
          fieldPath="course_info.university"
          value={state.course_info.university}
          onChange={(value) => updateValue(["course_info", "university"], value)}
        />
        <SearchableCombobox
          label={uiText("Academic Program")}
          readOnly={Boolean(remoteCourse?.workspace) || officialLocked("academic_program")}
          fieldPath="course_info.academic_program"
          value={state.course_info.academic_program}
          options={catalogs.academicPrograms}
          onChange={(value) => updateValue(["course_info", "academic_program"], value)}
          placeholder={uiText("Choose or type a program...")}
        />
        <FormField
          label={uiText("Semester")}
          type="select"
          options={SEMESTERS}
          readOnly={Boolean(remoteCourse?.workspace)}
          fieldPath="course_info.semester"
          value={state.course_info.semester}
          onChange={(value) => updateValue(["course_info", "semester"], value)}
          required
        />
        <FormField
          label={uiText("Academic Year")}
          type="select"
          options={academicYearOptions(state.course_info.academic_year).map((value) => ({ value, label: value }))}
          readOnly={Boolean(remoteCourse?.workspace)}
          fieldPath="course_info.academic_year"
          value={state.course_info.academic_year}
          onChange={(value) => updateValue(["course_info", "academic_year"], value)}
          required
        />
        <FormField
          label={uiText("Course Type")}
          type="select"
          options={COURSE_TYPES}
          readOnly={officialLocked("course_type")}
          fieldPath="course_info.course_type"
          value={state.course_info.course_type}
          onChange={(value) => updateValue(["course_info", "course_type"], value)}
          required
        />
        <FormField
          label={uiText("Academic Level")}
          type="select"
          options={ACADEMIC_LEVELS}
          readOnly={officialLocked("academic_level")}
          fieldPath="course_info.academic_level"
          value={state.course_info.academic_level}
          onChange={(value) => updateValue(["course_info", "academic_level"], value)}
          required
        />
        <FormField
          label={uiText("Course Coordinator")}
          fieldPath="course_info.coordinator_name"
          value={state.course_info.coordinator_name}
          onChange={(value) => updateValue(["course_info", "coordinator_name"], value)}
          required
        />
        <FormField
          label={uiText("Approval Date")}
          type="date"
          fieldPath="course_info.approval_date"
          value={state.course_info.approval_date}
          onChange={(value) => updateValue(["course_info", "approval_date"], value)}
        />
        <FormField
          label={uiText("Approval Attachment")}
          fieldPath="course_info.approval_attachment"
          value={state.course_info.approval_attachment}
          onChange={(value) => updateValue(["course_info", "approval_attachment"], value)}
        />
      </div>

      <div className="grid gap-5 md:grid-cols-4">
        <FormField
          label={uiText("Theoretical Credit Hours")}
          type="number"
          readOnly={officialLocked("credit_theoretical")}
          min={0} max={state.policy?.credit_maximum || 4} step={state.policy?.fractional_credits ? "any" : 1}
          fieldPath="course_info.credit_theoretical"
          value={state.course_info.credit_theoretical}
          onChange={(value) => updateValue(["course_info", "credit_theoretical"], value)}
          error={uiText(validation.errors["course_info.credit_theoretical"])}
        />
        <FormField
          label={uiText("Practical Credit Hours")}
          type="number"
          readOnly={officialLocked("credit_practical")}
          min={0} max={state.policy?.credit_maximum || 4} step={state.policy?.fractional_credits ? "any" : 1}
          fieldPath="course_info.credit_practical"
          value={state.course_info.credit_practical}
          onChange={(value) => updateValue(["course_info", "credit_practical"], value)}
          error={uiText(validation.errors["course_info.credit_practical"])}
        />
        <FormField
          label={uiText("Other Credit Hours")}
          type="number"
          readOnly={officialLocked("credit_other")}
          min={0} max={state.policy?.credit_maximum || 4} step={state.policy?.fractional_credits ? "any" : 1}
          fieldPath="course_info.credit_other"
          value={state.course_info.credit_other}
          onChange={(value) => updateValue(["course_info", "credit_other"], value)}
          error={uiText(validation.errors["course_info.credit_other"])}
        />
        <FormField label={uiText("Credit Total")} fieldPath="course_info.credit_total" value={state.course_info.credit_total} onChange={() => undefined} readOnly />
      </div>

      <FormField
        label={uiText("Course Overview")}
        type="textarea"
        rows={8}
        fieldPath="course_info.course_overview"
        value={state.course_info.course_overview}
        onChange={(value) => updateValue(["course_info", "course_overview"], value)}
      />
    </PageFrame>
  );
}

export default CourseInfoPage;
