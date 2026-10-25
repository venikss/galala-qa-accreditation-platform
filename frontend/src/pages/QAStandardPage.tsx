import { uiText, useLocale, sourceText } from '../i18n/ui';
import { Link, Navigate, useParams } from "react-router-dom";

import QAPageHeader from "../components/qa/QAPageHeader";
import QAStatusBadge from "../components/qa/QAStatusBadge";
import { useQAWorkspace } from "../context/QAWorkspaceContext";
import { indicatorStatus, standardProgress } from "../types/quality";

function QAStandardPage() {useLocale();
  const { standardId = "" } = useParams();
  const { frameworkType, framework, workspace, loading, error } = useQAWorkspace();

  if (loading) {
    return <div className="rounded-[2rem] bg-white p-8 shadow-panel">{uiText("Loading standard...")}</div>;
  }
  if (error || !framework || !workspace) {
    return <div className="rounded-[2rem] border border-red-200 bg-red-50 p-8 text-red-700">{uiText(error) || uiText("QA workspace unavailable.")}</div>;
  }
  const standard = framework.standards.find((item) => item.id === standardId);
  if (!standard) {
    return <Navigate to="/qa" replace />;
  }
  const progress = standardProgress(framework, workspace, standard);

  return (
    <section className="space-y-5">
      <QAPageHeader
        eyebrow={uiText("{{value0}} standard {{value1}}", {value0: uiText(frameworkType === "program" ? "Programme" : "Institutional"), value1: standard.code})}
        title={sourceText(standard.titleEn,standard.titleAr)}
        
        backTo="/qa"
        backLabel="Back to all standards"
        action={
          <div className="min-w-40 rounded-2xl border border-slate-200 bg-white px-4 py-3 text-center shadow-sm">
            <div className="text-2xl font-bold text-galala-blue">{Math.round(progress * 100)}%</div>
            <div className="text-xs text-slate-500">{uiText("ready")}</div>
          </div>
        }
      />

      <div className="space-y-3 rounded-[2rem] border border-slate-200 bg-white p-7 shadow-panel">
        {standard.indicators.map((indicator) => {
          const status = indicatorStatus(framework, workspace, indicator.id);
          const response = workspace.indicatorResponses[indicator.id];
          const attached = Object.values(response.requirements).reduce((sum, item) => sum + item.evidenceIds.length, 0);
          return (
            <Link
              key={indicator.id}
              to={`/qa/indicators/${indicator.id}`}
              className="block rounded-3xl border border-slate-200 p-5 transition hover:border-galala-blue/30 hover:bg-slate-50"
            >
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="flex min-w-0 flex-1 items-start gap-4">
                  <div className="rounded-xl bg-slate-100 px-3 py-2 text-sm font-bold text-galala-blue">{indicator.code}</div>
                  <div className="min-w-0">
                    <h2
                      className={`font-semibold leading-6 text-slate-800 ${
                        /[\u0600-\u06ff]/.test(sourceText(indicator.titleEn,indicator.titleAr)) ? "text-right font-arabic leading-7" : ""
                      }`}
                      dir={/[\u0600-\u06ff]/.test(sourceText(indicator.titleEn,indicator.titleAr)) ? "rtl" : undefined}
                    >
                      {sourceText(indicator.titleEn,indicator.titleAr)}
                    </h2>
                    
                    <div className="mt-3 text-xs text-slate-500">
                      {indicator.requirements.length} {uiText(" evidence requirements · ")}{attached} {uiText(" attached files")}</div>
                  </div>
                </div>
                <QAStatusBadge status={status} />
              </div>
            </Link>
          );
        })}
      </div>
    </section>
  );
}

export default QAStandardPage;
