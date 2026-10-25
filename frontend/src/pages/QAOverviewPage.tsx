import { uiText, useLocale, sourceText } from '../i18n/ui';
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import FormField from "../components/FormField";
import QAPageHeader from "../components/qa/QAPageHeader";
import SearchableCombobox from "../components/SearchableCombobox";
import { useQAWorkspace } from "../context/QAWorkspaceContext";
import { academicYearOptions } from "../utils/derive";
import { CatalogOption, loadCatalogData } from "../utils/catalogs";
import { indicatorStatus, standardProgress } from "../types/quality";

function QAOverviewPage() {useLocale();
  const { frameworkType, framework, workspace, loading, error, switchFramework, updateMetadata } = useQAWorkspace();
  const [programs, setPrograms] = useState<CatalogOption[]>([]);

  useEffect(() => {
    loadCatalogData()
      .then((catalogs) => setPrograms(catalogs.academicPrograms))
      .catch(() => setPrograms([]));
  }, []);

  if (loading) {
    return <div className="rounded-[2rem] bg-white p-8 shadow-panel">{uiText("Loading the accreditation framework...")}</div>;
  }
  if (error || !framework || !workspace) {
    return <div className="rounded-[2rem] border border-red-200 bg-red-50 p-8 text-red-700">{uiText(error) || uiText("QA workspace unavailable.")}</div>;
  }

  const indicators = framework.standards.flatMap((standard) => standard.indicators);
  const ready = indicators.filter((indicator) => {
    const status = indicatorStatus(framework, workspace, indicator.id);
    return status === "ready" || status === "verified";
  }).length;
  const verified = indicators.filter(
    (indicator) => indicatorStatus(framework, workspace, indicator.id) === "verified",
  ).length;

  return (
    <section className="space-y-5">
      <QAPageHeader
        eyebrow={uiText("{{value0}} accreditation workspace", {value0: uiText(frameworkType === "program" ? "Program" : "Institutional")})}
        title={uiText("Quality Assurance Dossier")}
        description={uiText("Build the accreditation file standard by standard. Evidence is stored in this browser and can be reused across indicators without uploading it twice.")}
      />

      <div className="rounded-[2rem] border border-slate-200 bg-white p-3 shadow-panel">
        <div className="grid gap-3 sm:grid-cols-2">
          {(["program", "institutional"] as const).map((type) => (
            <button
              key={type}
              type="button"
              onClick={() => switchFramework(type)}
              className={`rounded-2xl px-5 py-4 text-left transition ${
                frameworkType === type
                  ? "bg-galala-blue text-white shadow-sm"
                  : "bg-slate-50 text-slate-700 hover:bg-slate-100"
              }`}
            >
              <div className="font-semibold capitalize">{uiText(type)} {uiText(" accreditation")}</div>
              <div className={`mt-1 text-xs ${frameworkType === type ? "text-blue-100" : "text-slate-500"}`}>
                {type === "program" ? uiText("7 standards, 34 indicators, 110 evidence requirements") : uiText("12 standards, 54 indicators, 151 evidence requirements")}
              </div>
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.1fr_0.9fr]">
        <div className="rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h2 className="font-display text-2xl text-galala-blue">{uiText("Workspace identity")}</h2>
              <p className="mt-1 text-sm text-slate-500">{uiText("These details will identify every generated standard and package.")}</p>
            </div>
            <span className="rounded-full border border-slate-200 px-3 py-1 text-xs font-semibold text-slate-500">
              {uiText("Local browser workspace")}</span>
          </div>
          <div className="mt-6 grid gap-5 md:grid-cols-2">
            <FormField
              label={uiText("Faculty")}
              value={workspace.faculty}
              onChange={(value) => updateMetadata("faculty", value)}
            />
            {frameworkType === "program" ? (
              <SearchableCombobox
                label={uiText("Academic program")}
                value={workspace.program}
                options={programs}
                placeholder={uiText("Choose or type the program")}
                helperText={uiText("Catalog suggestions are optional; any approved program name can be entered.")}
                onChange={(value) => updateMetadata("program", value)}
              />
            ) : (
              <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
                {uiText("Institutional accreditation applies to the faculty as a whole, so no academic programme selection is required.")}</div>
            )}
            <FormField
              label={uiText("Academic year")}
              type="select"
              value={workspace.academicYear}
              options={academicYearOptions().map((value) => ({ value, label: value }))}
              placeholder={uiText("Select the academic year")}
              onChange={(value) => updateMetadata("academicYear", value)}
            />
            <FormField
              label={uiText("Verifier name")}
              value={workspace.verifierName}
              placeholder={uiText("Name used for self-verification")}
              onChange={(value) => updateMetadata("verifierName", value)}
            />
          </div>
        </div>

        <div className="rounded-[2rem] bg-galala-blue p-7 text-white shadow-panel">
          <div className="text-xs font-bold uppercase tracking-[0.22em] text-white/60">{uiText("Current framework")}</div>
          <h2 className="mt-3 font-display text-3xl">{sourceText(framework.titleEn,framework.titleAr)}</h2>
          <div className="mt-7 grid grid-cols-3 gap-3">
            <div className="rounded-2xl bg-white/10 p-4">
              <div className="text-3xl font-bold">{framework.standardCount}</div>
              <div className="mt-1 text-xs text-white/65">{uiText("Standards")}</div>
            </div>
            <div className="rounded-2xl bg-white/10 p-4">
              <div className="text-3xl font-bold">{ready}</div>
              <div className="mt-1 text-xs text-white/65">{uiText("Ready")}</div>
            </div>
            <div className="rounded-2xl bg-white/10 p-4">
              <div className="text-3xl font-bold">{verified}</div>
              <div className="mt-1 text-xs text-white/65">{uiText("Verified")}</div>
            </div>
          </div>
          <p className="mt-6 text-sm leading-6 text-white/70">
            {uiText("Completion is based on the required evidence for all ")}{framework.indicatorCount} {uiText(" indicators, not on file count.")}</p>
        </div>
      </div>

      <div className="rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">{uiText("Accreditation structure")}</div>
            <h2 className="mt-2 font-display text-2xl text-galala-blue">
              {frameworkType === "program" ? uiText("Programme standards") : uiText("Institutional standards")}
            </h2>
          </div>
          <div className="text-sm text-slate-500">{uiText("Open one standard to work through its indicators.")}</div>
        </div>
        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          {framework.standards.map((standard) => {
            const progress = standardProgress(framework, workspace, standard);
            return (
              <Link
                key={standard.id}
                to={`/qa/standards/${standard.id}`}
                className="group rounded-3xl border border-slate-200 bg-slate-50 p-5 transition hover:-translate-y-0.5 hover:border-galala-blue/30 hover:bg-white hover:shadow-lg"
              >
                <div className="flex items-start gap-4">
                  <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-galala-blue font-display text-xl text-white">
                    {standard.code}
                  </div>
                  <div className="min-w-0 flex-1">
                    <h3
                      className={`font-semibold text-galala-blue ${
                        /[\u0600-\u06ff]/.test(sourceText(standard.titleEn,standard.titleAr)) ? "text-right font-arabic leading-7" : ""
                      }`}
                      dir={/[\u0600-\u06ff]/.test(sourceText(standard.titleEn,standard.titleAr)) ? "rtl" : undefined}
                    >
                      {sourceText(standard.titleEn,standard.titleAr)}
                    </h3>
                    
                    <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-slate-200">
                      <div className="h-full rounded-full bg-galala-blue" style={{ width: `${Math.round(progress * 100)}%` }} />
                    </div>
                    <div className="mt-2 flex justify-between text-xs text-slate-500">
                      <span>{standard.indicators.length} {uiText(" indicators")}</span>
                      <span>{Math.round(progress * 100)}{uiText("% ready")}</span>
                    </div>
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    </section>
  );
}

export default QAOverviewPage;
