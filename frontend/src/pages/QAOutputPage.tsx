import { uiText, useLocale, sourceText } from '../i18n/ui';
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";

import QAPageHeader from "../components/qa/QAPageHeader";
import { useQAWorkspace } from "../context/QAWorkspaceContext";
import { indicatorStatus } from "../types/quality";
import { downloadBlob, generateQAPackage } from "../utils/api";

const selectClass =
  "w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 outline-none focus:border-galala-blue";

function QAOutputPage() {useLocale();
  const { frameworkType, framework, workspace, loading, error } = useQAWorkspace();
  const [standardId, setStandardId] = useState("");
  const [indicatorId, setIndicatorId] = useState("");
  const [busy, setBusy] = useState<"indicator" | "standard" | "all" | null>(null);
  const [message, setMessage] = useState("");

  const activeStandardId = standardId || framework?.standards[0]?.id || "";
  const activeStandard = framework?.standards.find((standard) => standard.id === activeStandardId);
  const activeIndicatorId =
    activeStandard?.indicators.some((indicator) => indicator.id === indicatorId)
      ? indicatorId
      : activeStandard?.indicators[0]?.id || "";

  const readiness = useMemo(() => {
    if (!framework || !workspace) {
      return { ready: 0, verified: 0, total: 0 };
    }
    const indicators = framework.standards.flatMap((standard) => standard.indicators);
    return {
      total: indicators.length,
      ready: indicators.filter((indicator) => {
        const status = indicatorStatus(framework, workspace, indicator.id);
        return status === "ready" || status === "verified";
      }).length,
      verified: indicators.filter(
        (indicator) => indicatorStatus(framework, workspace, indicator.id) === "verified",
      ).length,
    };
  }, [framework, workspace]);

  if (loading) {
    return <div className="rounded-[2rem] bg-white p-8 shadow-panel">{uiText("Loading output readiness...")}</div>;
  }
  if (error || !framework || !workspace) {
    return (
      <div className="rounded-[2rem] border border-red-200 bg-red-50 p-8 text-red-700">
        {uiText(error) || uiText("QA workspace unavailable.")}
      </div>
    );
  }
  const currentWorkspace = workspace;

  async function generate(selectionType: "indicator" | "standard" | "all", selectionId = "") {
    setBusy(selectionType);
    setMessage("");
    try {
      const result = await generateQAPackage(frameworkType, currentWorkspace, selectionType, selectionId);
      downloadBlob(result.blob, result.filename);
      setMessage(`${selectionType === "all" ? "Complete" : selectionType === "standard" ? "Standard" : "Indicator"} package generated successfully.`);
    } catch {
      setMessage("Package generation failed. Check the API status and try again.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <section className="space-y-5">
      <QAPageHeader
        eyebrow={uiText("{{value0}} accreditation deliverables", {value0: uiText(frameworkType === "program" ? "Program" : "Institutional")})}
        title={uiText("Output Center")}
        description={uiText("Generate a selected indicator, one complete standard, or the full accreditation dossier. Every package includes an evidence register, workspace data, indicator summaries, and all linked uploaded files.")}
      />

      <div className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-panel">
        <div className="grid gap-4 lg:grid-cols-2">
          <label className="space-y-2 text-sm font-semibold text-slate-700">
            <span>{uiText("Standard")}</span>
            <select
              className={selectClass}
              value={activeStandardId}
              onChange={(event) => {
                setStandardId(event.target.value);
                setIndicatorId("");
              }}
            >
              {framework.standards.map((standard) => (
                <option key={standard.id} value={standard.id}>
                  {standard.code}. {sourceText(standard.titleEn,standard.titleAr)}
                </option>
              ))}
            </select>
          </label>
          <label className="space-y-2 text-sm font-semibold text-slate-700">
            <span>{uiText("Indicator")}</span>
            <select
              className={selectClass}
              value={activeIndicatorId}
              onChange={(event) => setIndicatorId(event.target.value)}
            >
              {activeStandard?.indicators.map((indicator) => (
                <option key={indicator.id} value={indicator.id}>
                  {indicator.code}. {sourceText(indicator.titleEn,indicator.titleAr)}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-3">
        <article className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-panel">
          <h2 className="font-display text-2xl text-galala-blue">{uiText("Indicator package")}</h2>
          <p className="mt-3 min-h-16 text-sm leading-6 text-slate-500">
            {uiText("The selected indicator summary and every evidence file linked to its requirements.")}</p>
          <button
            type="button"
            disabled={Boolean(busy) || !activeIndicatorId}
            onClick={() => void generate("indicator", activeIndicatorId)}
            className="mt-6 w-full rounded-full bg-galala-blue px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {busy === "indicator" ? uiText("Generating...") : uiText("Generate indicator")}
          </button>
        </article>

        <article className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-panel">
          <h2 className="font-display text-2xl text-galala-blue">{uiText("Standard package")}</h2>
          <p className="mt-3 min-h-16 text-sm leading-6 text-slate-500">
            {uiText("A numbered folder containing all indicators and linked evidence for the selected standard.")}</p>
          <button
            type="button"
            disabled={Boolean(busy) || !activeStandardId}
            onClick={() => void generate("standard", activeStandardId)}
            className="mt-6 w-full rounded-full bg-galala-blue px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {busy === "standard" ? uiText("Generating...") : uiText("Generate standard")}
          </button>
        </article>

        <article className="rounded-[2rem] border border-slate-200 bg-white p-6 shadow-panel">
          <h2 className="font-display text-2xl text-galala-blue">{uiText("Complete package")}</h2>
          <p className="mt-3 min-h-16 text-sm leading-6 text-slate-500">
            {uiText("All ")}{framework.standardCount} {uiText(" standards, ")}{framework.indicatorCount} {uiText(" indicators, the evidence register, and uploaded evidence.")}</p>
          <button
            type="button"
            disabled={Boolean(busy)}
            onClick={() => void generate("all")}
            className="mt-6 w-full rounded-full bg-galala-blue px-4 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {busy === "all" ? uiText("Generating...") : uiText("Generate complete package")}
          </button>
        </article>
      </div>

      {message ? (
        <div className="rounded-2xl border border-slate-200 bg-white px-5 py-4 text-sm font-semibold text-slate-700">
          {uiText(message)}
        </div>
      ) : null}

      <div className="rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
        <div className="flex flex-wrap items-center justify-between gap-5">
          <div>
            <div className="text-xs font-bold uppercase tracking-[0.2em] text-slate-500">{uiText("Current readiness")}</div>
            <h2 className="mt-2 font-display text-2xl text-galala-blue">
              {readiness.ready} {uiText(" of ")}{readiness.total} {uiText(" indicators ready")}</h2>
            <p className="mt-1 text-sm text-slate-500">{readiness.verified} {uiText(" indicators have been self-verified.")}</p>
          </div>
          <Link to="/qa" className="rounded-full bg-galala-blue px-5 py-3 text-sm font-semibold text-white">
            {uiText("Continue standards work")}</Link>
        </div>
      </div>
    </section>
  );
}

export default QAOutputPage;
