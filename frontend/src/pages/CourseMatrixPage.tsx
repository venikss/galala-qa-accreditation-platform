import { uiText, useLocale } from '../i18n/ui';
import { useEffect, useMemo, useState } from "react";

import {api} from "../shared/api/client";
import type {CatalogProgramRecord} from "../utils/catalogs";
import CourseCoverageSummary from "../components/CourseCoverageSummary";
import PageFrame from "../components/PageFrame";
import { useCourseData } from "../context/CourseDataContext";
import {
  emptyCatalogData,
  findCatalogProgram,
  filterProgramStandardsByCodes,
  loadCatalogData,
  type CatalogProgramStandardCode,
  type CatalogProgramStandardGroup,
} from "../utils/catalogs";
import { COURSE_MATRIX_GROUPS } from "../utils/constants";

const FALLBACK_GROUPS: CatalogProgramStandardGroup[] = COURSE_MATRIX_GROUPS.map((group, index) => ({
  key: `fallback-${index}`,
  label: group.label,
  codes: group.columns
    .filter((column) => column.key)
    .map((column) => ({ key: column.key!, label: column.label, description: "" })),
}));

function CourseMatrixPage() {useLocale();
  const { state, remoteCourse, updateValue } = useCourseData();
  const [officialProgram,setOfficialProgram] = useState<CatalogProgramRecord | undefined>();
  const [catalogs, setCatalogs] = useState(emptyCatalogData());

  useEffect(() => {
    let active = true;
    loadCatalogData()
      .then((data) => {
        if (active) {
          setCatalogs(data);
        }
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active=true; setOfficialProgram(undefined);
    if (remoteCourse?.workspace && state.sources?.program_revision) api<{programs:{id:string;title:string;payload:{plos?:{code:string;text:string}[]}}[]}>(`/record-workspaces/${remoteCourse.workspace}/course-sources/`).then((data) => {
      const source=data.programs?.find((item)=>item.id===state.sources?.program_revision);
      if(active&&source)setOfficialProgram({id:source.id,name:source.title,faculty:state.course_info.faculty,department:state.course_info.department,university:state.course_info.university,standards:[{key:"plos",label:"Program Learning Outcomes",codes:(source.payload.plos||[]).map((plo)=>({key:plo.code,label:plo.code,description:plo.text}))}]});
    }).catch(()=>undefined);
    return()=>{active=false;};
  },[remoteCourse?.workspace,state.sources?.program_revision]);
  const selectedProgram = useMemo(() => officialProgram || (!state.sources?.program_revision ? findCatalogProgram(catalogs,state.course_info.academic_program) : undefined),[officialProgram,catalogs,state.course_info.academic_program,state.sources?.program_revision]);
  const groups = useMemo<CatalogProgramStandardGroup[]>(
    () => selectedProgram?.standards ?? FALLBACK_GROUPS,
    [selectedProgram],
  );
  const selectedOutcomeCodes = useMemo(
    () =>
      Array.from(
        new Set(
          state.clos
            .flatMap((row) => [row.po_code.trim(), ...(row.plo_links || []).map((link) => link.code)])
            .filter(Boolean),
        ),
      ),
    [state.clos],
  );
  const referenceGroups = useMemo(
    () => filterProgramStandardsByCodes(selectedProgram, selectedOutcomeCodes),
    [selectedOutcomeCodes, selectedProgram],
  );
  const referenceMissingDescriptions = useMemo(
    () =>
      referenceGroups
        .flatMap((group) => group.codes)
        .filter((code) => !code.description)
        .map((code) => code.label),
    [referenceGroups],
  );
  const columns = useMemo<CatalogProgramStandardCode[]>(() => groups.flatMap((group) => group.codes), [groups]);

  return (
    <PageFrame
      title={uiText("Course Matrix")}
      description={uiText("Tick the official program standards addressed by each weekly topic. The code set now comes from the selected program specification.")}
    >
      {selectedProgram ? (
        <div className="mb-6 rounded-3xl border border-slate-200 bg-slate-50 p-5 text-sm text-slate-600">
          <div className="font-semibold text-slate-700">{selectedProgram.name} {uiText(" standards reference")}</div>
          <div className="mt-2">
            {uiText("The meanings below only show the program outcomes selected on Course Learning Outcomes. Use them as the reference when mapping weekly topics.")}</div>
          {!referenceGroups.length ? (
            <div className="mt-3 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-slate-600">
              {uiText("No program outcomes have been selected yet on Course Learning Outcomes. The full matrix is still available below, but the help list stays empty until PO codes are chosen there.")}</div>
          ) : null}
          {referenceMissingDescriptions.length ? (
            <div className="mt-3 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-amber-800">
              {uiText("Some standards in the source qualification file do not have a clean text description:")}{" "}
              {referenceMissingDescriptions.join(", ")}.
            </div>
          ) : null}
          <div className="mt-4 grid gap-4 xl:grid-cols-2">
            {referenceGroups.map((group) => (
              <div key={group.key} className="rounded-2xl border border-slate-200 bg-white p-4">
                <div className="font-semibold text-slate-700">{uiText(group.label)}</div>
                <div className="mt-3 space-y-2">
                  {group.codes.map((code) => (
                    <div key={code.key}>
                      <span className="font-semibold text-slate-700">{code.label}</span>
                      {code.sourceCode ? <span className="text-xs text-slate-400"> ({code.sourceCode})</span> : null}
                      <span className="text-slate-500">: {code.description || uiText("Description not captured in the source file.")}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}
      <div className="rounded-xl bg-slate-50 p-4 text-sm">{uiText("Topic–CLO coverage is explicit. Topic–PLO coverage below is a derived projection through CLO–PLO links, not attainment evidence.")}</div>
      <div className="space-y-3">{state.course_matrix.filter((row) => row.topic.trim()).map((row) => {const rowIndex = state.course_matrix.indexOf(row); const linked = state.clos.filter((clo) => row.clo_ids?.includes(clo.id || "")); return <div key={row.week} className="rounded-xl border p-3"><strong>{uiText("Week")} {row.week}: {row.topic}</strong><select multiple className="mt-2 w-full rounded border p-2" aria-label={`${uiText("Week")} ${row.week} ${uiText("CLOs")}`} value={row.clo_ids || []} onChange={(event) => updateValue(["course_matrix", rowIndex, "clo_ids"], Array.from(event.target.selectedOptions, (option) => option.value))}>{state.clos.filter((clo) => clo.clo_code && clo.clo_text).map((clo) => <option key={clo.id} value={clo.id}>{clo.clo_code}: {clo.clo_text}</option>)}</select><p>{uiText("Derived PLOs")}: {Array.from(new Set(linked.flatMap((clo) => [clo.po_code, ...(clo.plo_links || []).map((link) => link.code)]).filter(Boolean))).join(", ") || uiText("Not mapped")}</p></div>;})}</div>
      <p className="text-sm">{uiText("The following legacy template matrix records explicit program/reference-standard mappings separately.")}</p>
      <div className="course-scroll-region min-w-0 max-w-full overflow-x-auto" role="region" tabIndex={0} aria-label={uiText("Course Matrix")}>
        <table className="min-w-[2200px] border-collapse text-xs">
          <thead>
            <tr className="bg-slate-100">
              <th className="px-3 py-3">{uiText("Week")}</th>
              <th className="px-3 py-3">{uiText("Topic")}</th>
              {groups.map((group) => (
                <th key={group.key} colSpan={group.codes.length} className="px-3 py-3">
                  {uiText(group.label)}
                </th>
              ))}
            </tr>
            <tr className="bg-slate-50">
              <th />
              <th />
              {columns.map((column, index) => (
                <th key={`${column.label}-${index}`} className="px-2 py-2">
                  {uiText(column.label)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {state.course_matrix.map((row, rowIndex) => (
              <tr data-course-path={`course_matrix.${rowIndex}`} key={row.week} className="border-b border-slate-100 text-center">
                <td className="px-2 py-2 font-semibold text-slate-600">{row.week}</td>
                <td className="px-2 py-2 text-left text-slate-700">{row.topic || uiText("Linked from schedule")}</td>
                {columns.map((column, columnIndex) => (
                  <td key={`${column.label}-${columnIndex}`} className="px-1 py-2">
                    {column.key ? (
                      <input
                        type="checkbox" aria-label={`${uiText("Week")} ${row.week} ${column.label}`}
                        checked={row.ilos[column.key] ?? false}
                        onChange={(event) =>
                          updateValue(["course_matrix", rowIndex, "ilos", column.key], event.target.checked)
                        }
                      />
                    ) : (
                      <span className="text-slate-300">--</span>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <CourseCoverageSummary />
    </PageFrame>
  );
}

export default CourseMatrixPage;
