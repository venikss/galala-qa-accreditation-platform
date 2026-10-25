import { uiText, useLocale } from '../i18n/ui';
import { useEffect, useMemo, useState } from "react";

import {api, errorText} from "../shared/api/client";
import type {CatalogProgramRecord} from "../utils/catalogs";
import CourseDocumentIntake from "../components/CourseDocumentIntake";
import CourseCoverageSummary from "../components/CourseCoverageSummary";
import PageFrame from "../components/PageFrame";
import { useCourseData } from "../context/CourseDataContext";
import {
  emptyCatalogData,
  findCatalogCourse,
  findCatalogProgram,
  loadCatalogData,
  programOutcomeOptions,
  applyProgramOutcomeSelection,
} from "../utils/catalogs";

const inputClass =
  "w-full rounded-xl border border-slate-200 px-3 py-2 text-sm outline-none focus:border-galala-blue";
const textAreaClass = `${inputClass} min-h-[110px] resize-y leading-6`;

function CLOsPage() {useLocale();
  const { state, remoteCourse, updateValue, replaceState } = useCourseData();
  const [catalogs, setCatalogs] = useState(emptyCatalogData());
  const [catalogError, setCatalogError] = useState("");
  const [officialProgram,setOfficialProgram] = useState<CatalogProgramRecord | undefined>();
  const [showProgramOutcomes, setShowProgramOutcomes] = useState(true);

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
        setCatalogError("Program outcomes could not be loaded. Manual CLO entry is still available.");
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true; setOfficialProgram(undefined);
    if (remoteCourse?.workspace && state.sources?.program_revision) api<{programs:{id:string;title:string;payload:{plos?:{code:string;text:string}[]}}[]}>(`/record-workspaces/${remoteCourse.workspace}/course-sources/`).then((data) => {
      const source = data.programs.find((item) => item.id === state.sources?.program_revision);
      if (active && source) setOfficialProgram({id:source.id,name:source.title,faculty:state.course_info.faculty,department:state.course_info.department,university:state.course_info.university,standards:[{key:"plos",label:"Program Learning Outcomes",codes:(source.payload.plos || []).map((plo) => ({key:plo.code,label:plo.code,description:plo.text}))}]});
    }).catch((error) => { if(active)setCatalogError(errorText(error)); });
    return () => {active=false;};
  }, [remoteCourse?.workspace, state.sources?.program_revision]);
  const selectedProgram = useMemo(
    () => officialProgram || (!state.sources?.program_revision ? findCatalogProgram(catalogs, state.course_info.academic_program) : undefined),
    [officialProgram, catalogs, state.course_info.academic_program, state.sources?.program_revision],
  );
  const selectedCourse = useMemo(() => findCatalogCourse(catalogs, state), [catalogs, state]);
  const recommendedOutcomeCodes = useMemo(
    () => new Set(selectedCourse?.qualification_outcomes ?? []),
    [selectedCourse],
  );
  const poOptions = useMemo(
    () =>
      programOutcomeOptions(selectedProgram).sort(
        (left, right) =>
          Number(recommendedOutcomeCodes.has(right.value)) - Number(recommendedOutcomeCodes.has(left.value)),
      ),
    [recommendedOutcomeCodes, selectedProgram],
  );

  function setAdditionalLinks(index: number, codes: string[]) {
    const row=state.clos[index];
    const primary=row.po_code ? [{code:row.po_code,text:row.po_text,source_revision:state.sources?.program_revision}] : [];
    updateValue(["clos", index, "plo_links"], [...primary,...codes.filter((code)=>code!==row.po_code).map((code)=>({code,text:poOptions.find((item)=>item.value===code)?.description||"",source_revision:state.sources?.program_revision}))]);
  }
  return (
    <PageFrame
      title={uiText("Course Learning Outcomes")}
      description={uiText("Define CLOs and their explicit PLO links. Saved source wording stays pinned until you deliberately update it. The same CLOs feed matrices, examinations and reports.")}
    >
      <div className="rounded-3xl border border-slate-200 bg-slate-50 p-5 text-sm text-slate-600">
        <div className="font-semibold text-slate-700">{uiText("Program outcome source")}</div>
        <div className="mt-2">
          {officialProgram && <p>{uiText("Pinned reviewed source")}: {state.sources?.program_title || state.sources?.program_revision}</p>}
          {selectedProgram ? uiText("PO Code and PO Text are suggested from the {{value0}} reference catalog. Use the reference list below and select the matching PO for each CLO row; CLO Code and CLO Text stay manual.", {value0: selectedProgram.name}) : uiText("Choose the course/program first on Course Information so the correct PO codes and texts can be loaded here.")}
        </div>
        {catalogError ? <div className="mt-3 text-red-600">{uiText(catalogError)}</div> : null}
        {selectedCourse?.qualification_outcomes?.length ? (
          <div className="mt-3 rounded-2xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-emerald-900">
            {uiText("The source maps ")}{selectedCourse.course_code} {uiText(" to these recommended outcomes: ")}{" "}
            <span className="font-semibold">{selectedCourse.qualification_outcomes.join(", ")}</span>{uiText(". They appear first in each PO selector; choose only the outcome actually addressed by the CLO.")}</div>
        ) : null}
      </div>

      {selectedProgram ? (
        <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="text-sm font-semibold text-slate-700">{uiText("Program Outcomes (")}{selectedProgram.name})</div>
              <div className="mt-2 text-sm text-slate-500">
                {uiText("Reference catalog outcomes are suggestions unless linked to a reviewed program specification. Select all PLOs supported by each CLO.")}</div>
            </div>
            <button
              type="button"
              onClick={() => setShowProgramOutcomes((value) => !value)}
              className="inline-flex items-center rounded-full border border-galala-blue bg-galala-blue px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-galala-blue/90"
            >
              {showProgramOutcomes ? uiText("Hide Program Outcomes") : uiText("Show Program Outcomes")}
            </button>
          </div>

          {showProgramOutcomes ? (
            <div className="mt-4 grid gap-4 xl:grid-cols-2">
              {selectedProgram.standards.map((group) => (
                <div key={group.key} className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                  <div className="text-sm font-semibold text-galala-blue">{uiText(group.label)}</div>
                  <div className="mt-3 space-y-2">
                    {group.codes.map((code) => (
                      <div key={code.key} className="rounded-xl bg-white px-3 py-2 text-sm text-slate-700">
                        <span className="font-semibold">{code.label}</span>
                        {code.sourceCode ? <span className="text-xs text-slate-400"> ({code.sourceCode})</span> : null}
                        <span className="text-slate-500"> : </span>
                        <span>{code.description || uiText("Description not available in the source file.")}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-4 rounded-2xl border border-dashed border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-500">
              {uiText("Program outcomes are hidden. Expand them when you need to review the official standards while filling the CLO rows.")}</div>
          )}
        </div>
      ) : null}

      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-sm">
          <colgroup>
            <col className="w-[14%]" />
            <col className="w-[36%]" />
            <col className="w-[14%]" />
            <col className="w-[36%]" />
          </colgroup>
          <thead>
            <tr className="bg-slate-100 text-left">
              <th className="rounded-l-2xl px-3 py-3">{uiText("PO Code")}</th>
              <th className="px-3 py-3">{uiText("PO Text")}</th>
              <th className="px-3 py-3">{uiText("CLO Code")}</th>
              <th className="rounded-r-2xl px-3 py-3">{uiText("CLO Text")}</th>
            </tr>
          </thead>
          <tbody>
            {state.clos.map((row, index) => (
              <tr data-course-path={`clos.${index}`} key={index} className="border-b border-slate-100 align-top">
                <td className="px-2 py-2">
                  <select
                    aria-label={`${uiText("PO Code")} ${index + 1}`}
                    className={inputClass}
                    value={row.po_code}
                    disabled={!selectedProgram}
                    onChange={(event) =>
                      replaceState(applyProgramOutcomeSelection(state, index, selectedProgram, event.target.value))
                    }
                  >
                    <option value="">{selectedProgram ? uiText("Select program outcome...") : uiText("Choose course first...")}</option>
                    {selectedProgram?.standards.map((group) => (
                      <optgroup key={group.key} label={uiText(group.label)}>
                        {poOptions
                          .filter((option) => option.groupLabel === group.label)
                          .map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                      </optgroup>
                    ))}
                  </select>
                  <select multiple aria-label={`${uiText("Additional PLO links")} ${index + 1}`} className={`${inputClass} mt-2`} value={(row.plo_links || []).filter((link) => link.code !== row.po_code).map((link) => link.code)} onChange={(e) => setAdditionalLinks(index,Array.from(e.target.selectedOptions,(option)=>option.value))}>{poOptions.filter((option)=>option.value!==row.po_code).map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select>
                </td>
                <td className="px-2 py-2">
                  <textarea
                    aria-label={`${uiText("PO Text")} ${index + 1}`}
                    className={textAreaClass}
                    rows={4}
                    value={row.po_text}
                    readOnly
                  />
                </td>
                <td className="px-2 py-2">
                  <input
                    aria-label={`${uiText("CLO Code")} ${index + 1}`}
                    className={inputClass}
                    value={row.clo_code}
                    onChange={(event) => updateValue(["clos", index, "clo_code"], event.target.value)}
                  />
                </td>
                <td className="px-2 py-2">
                  <textarea
                    aria-label={`${uiText("CLO Text")} ${index + 1}`}
                    className={textAreaClass}
                    rows={4}
                    value={row.clo_text}
                    onChange={(event) => updateValue(["clos", index, "clo_text"], event.target.value)}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <button type="button" className="rounded-xl border px-4 py-2" onClick={() => updateValue(["clos"], [...state.clos, {id: crypto.randomUUID(), po_code: "", po_text: "", clo_code: "", clo_text: "", plo_links: []}])}>{uiText("Add CLO")}</button>
      <CourseDocumentIntake kind="course_specification" />
      <CourseCoverageSummary />
    </PageFrame>
  );
}

export default CLOsPage;
