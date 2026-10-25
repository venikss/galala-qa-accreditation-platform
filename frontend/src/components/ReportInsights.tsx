import { uiText, useLocale } from '../i18n/ui';
import { useMemo } from "react";

import { CourseReport, GRADE_KEYS } from "../types/course";
import { SisImportSummary } from "../utils/sisImport";

interface Props {
  report: CourseReport;
  sisSummary: SisImportSummary | null;
}

function toNumber(value: string): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function gradeLabel(key: (typeof GRADE_KEYS)[number]) {
  switch (key) {
    case "aplus":
      return "A+";
    case "a":
      return "A";
    case "bplus":
      return "B+";
    case "b":
      return "B";
    case "cplus":
      return "C+";
    case "c":
      return "C";
    case "dplus":
      return "D+";
    case "d":
      return "D";
  }
}

function buildLinePath(values: number[], width: number, height: number, min = 0, max = 100) {
  if (!values.length) {
    return "";
  }

  return values
    .map((value, index) => {
      const x = values.length === 1 ? width / 2 : (index / (values.length - 1)) * width;
      const normalized = Math.max(min, Math.min(max, value));
      const y = height - ((normalized - min) / (max - min || 1)) * height;
      return `${index === 0 ? "M" : "L"} ${x.toFixed(2)} ${y.toFixed(2)}`;
    })
    .join(" ");
}

function recommendedBandCount(size: number) {
  if (size >= 96) {
    return 8;
  }
  if (size >= 48) {
    return 6;
  }
  if (size >= 24) {
    return 5;
  }
  if (size >= 12) {
    return 4;
  }
  return Math.max(2, size);
}

function ReportInsights({ report, sisSummary }: Props) {useLocale();
  const studentsStarted = toNumber(report.students_started);
  const studentsCompleted = toNumber(report.students_completed);
  const studentsPassed = toNumber(report.students_passed);
  const studentsFailed = toNumber(report.students_failed);
  const studentsAbsent = toNumber(report.students_absent);
  const feedbackCount = toNumber(report.feedback_count);
  const feedbackPct = toNumber(report.feedback_percentage);
  const completionPct = studentsStarted ? Math.round((studentsCompleted / studentsStarted) * 1000) / 10 : 0;
  const passPct = toNumber(report.pct_success);
  const failPct = toNumber(report.pct_failure);

  const gradeRows = useMemo(
    () =>
      GRADE_KEYS.map((key) => ({
        key,
        label: gradeLabel(key),
        count: toNumber(report.grade_counts[key]),
        pct: toNumber(report.grade_pcts[key]),
      })),
    [report.grade_counts, report.grade_pcts],
  );

  const gradeMax = Math.max(...gradeRows.map((row) => row.count), 1);
  const insightReady = studentsStarted > 0 || gradeRows.some((row) => row.count > 0) || !!sisSummary;

  const markPath = useMemo(
    () => buildLinePath(sisSummary?.studentMarks ?? [], 760, 240),
    [sisSummary?.studentMarks],
  );
  const componentAverageSeries = useMemo(
    () =>
      (sisSummary?.componentAverages ?? [])
        .filter((component) => component.key === "midt" || component.key === "cwrk" || component.key === "finl")
        .map((component) => ({
          ...component,
          normalizedAverage: component.max ? (component.average / component.max) * 100 : 0,
          color:
            component.key === "midt"
              ? "#18b84f"
              : component.key === "cwrk"
                ? "#1f3b64"
                : "#d97706",
        })),
    [sisSummary?.componentAverages],
  );
  const componentBandChart = useMemo(() => {
    const series = (sisSummary?.componentLineSeries ?? []).filter(
      (component) => component.key === "midt" || component.key === "cwrk" || component.key === "finl",
    );
    const cohortSize = series[0]?.values.length ?? 0;
    if (!series.length || !cohortSize) {
      return { bands: [] as Array<{ label: string; start: number; end: number }>, series: [] as Array<
        typeof series[number] & { bandValues: number[] }
      > };
    }

    const bandCount = Math.min(recommendedBandCount(cohortSize), cohortSize);
    const bands = Array.from({ length: bandCount }, (_, index) => {
      const start = Math.floor((index * cohortSize) / bandCount);
      const end = Math.floor(((index + 1) * cohortSize) / bandCount);
      return {
        label: `Band ${index + 1}`,
        start,
        end,
      };
    });

    return {
      bands,
      series: series.map((component) => ({
        ...component,
        bandValues: bands.map((band) => {
          const slice = component.values.slice(band.start, band.end);
          const average = slice.length ? slice.reduce((sum, value) => sum + value, 0) / slice.length : 0;
          return component.max ? (average / component.max) * 100 : 0;
        }),
      })),
    };
  }, [sisSummary?.componentLineSeries]);
  const averageY =
    sisSummary?.overallAverage !== null && sisSummary?.overallAverage !== undefined
      ? 240 - (sisSummary.overallAverage / 100) * 240
      : null;
  const passLineY = 240 - (60 / 100) * 240;

  if (!insightReady) {
    return null;
  }

  return (
    <section className="rounded-3xl border border-slate-300 bg-white p-6 shadow-sm">
      <div className="border-b border-slate-200 pb-4">
        <h2 className="font-display text-2xl text-galala-blue">{uiText("Academic Performance Analysis")}</h2>
        <p className="mt-2 max-w-4xl text-sm leading-6 text-slate-600">
          {uiText("This section provides on-screen analytical views of the imported SIS data for course review. It does not change the generated academic reports.")}</p>
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.6fr_0.9fr]">
        <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-5">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h3 className="text-lg font-semibold text-slate-800">{uiText("Student Performance Profile")}</h3>
              <p className="mt-1 text-sm text-slate-500">
                {uiText("Ranked course marks for all imported students, from highest to lowest.")}</p>
            </div>
            {sisSummary?.overallAverage !== null && sisSummary?.overallAverage !== undefined ? (
              <div className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-right">
                <div className="text-xs uppercase tracking-[0.18em] text-slate-400">{uiText("Mean Mark")}</div>
                <div className="mt-1 text-2xl font-semibold text-galala-blue">{sisSummary.overallAverage}</div>
              </div>
            ) : null}
          </div>

          {sisSummary?.studentMarks.length ? (
            <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-4">
              <svg viewBox="0 0 820 300" className="w-full">
                <rect x="0" y="0" width="820" height="300" fill="white" rx="16" />
                {[0, 20, 40, 60, 80, 100].map((tick) => {
                  const y = 20 + (240 - (tick / 100) * 240);
                  return (
                    <g key={tick}>
                      <line x1="48" x2="788" y1={y} y2={y} stroke="#e2e8f0" strokeWidth="1" />
                      <text x="34" y={y + 4} fontSize="11" textAnchor="end" fill="#64748b">
                        {tick}
                      </text>
                    </g>
                  );
                })}
                <line x1="48" x2="48" y1="20" y2="260" stroke="#94a3b8" strokeWidth="1.2" />
                <line x1="48" x2="788" y1="260" y2="260" stroke="#94a3b8" strokeWidth="1.2" />
                <text x="418" y="288" fontSize="11" textAnchor="middle" fill="#64748b">
                  {uiText("Student rank")}</text>
                <text
                  x="16"
                  y="146"
                  fontSize="11"
                  textAnchor="middle"
                  fill="#64748b"
                  transform="rotate(-90 16 146)"
                >
                  {uiText("Course mark")}</text>
                <line x1="48" x2="788" y1={20 + passLineY} y2={20 + passLineY} stroke="#f59e0b" strokeDasharray="6 4" />
                <text x="792" y={20 + passLineY + 4} fontSize="11" fill="#b45309">
                  {uiText("Pass threshold")}</text>
                {averageY !== null ? (
                  <>
                    <line x1="48" x2="788" y1={20 + averageY} y2={20 + averageY} stroke="#18b84f" strokeDasharray="5 5" />
                    <text x="792" y={20 + averageY + 4} fontSize="11" fill="#15803d">
                      {uiText("Mean")}</text>
                  </>
                ) : null}
                <path d={markPath} transform="translate(48 20)" fill="none" stroke="#1f3b64" strokeWidth="2.4" />
              </svg>
              <div className="mt-3 text-xs text-slate-500">
                {uiText("The line is anonymized and ordered by student rank, which makes cohort spread easier to inspect.")}</div>
            </div>
          ) : (
            <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-500">
              {uiText("Import an SIS file to render the student comparison line graph.")}</div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5">
          <h3 className="text-lg font-semibold text-slate-800">{uiText("Cohort Summary")}</h3>
          <p className="mt-1 text-sm text-slate-500">{uiText("Formal summary of the imported cohort and feedback figures.")}</p>
          <div className="mt-5 overflow-hidden rounded-2xl border border-slate-200">
            <table className="min-w-full border-collapse text-sm">
              <tbody>
                <SummaryRow label={uiText("Students started")} value={studentsStarted} />
                <SummaryRow label={uiText("Students completed")} value={`${studentsCompleted} (${completionPct}%)`} shaded />
                <SummaryRow label={uiText("Students passed")} value={`${studentsPassed} (${passPct}%)`} />
                <SummaryRow label={uiText("Students failed")} value={`${studentsFailed} (${failPct}%)`} shaded />
                <SummaryRow label={uiText("Students absent")} value={studentsAbsent} />
                <SummaryRow label={uiText("Feedback responses")} value={`${feedbackCount} (${feedbackPct}%)`} shaded />
              </tbody>
            </table>
          </div>

          <div className="mt-5 rounded-2xl border border-slate-200 bg-slate-50 p-4">
            <div className="text-sm font-semibold text-slate-700">{uiText("Interpretation")}</div>
            <div className="mt-2 text-sm leading-6 text-slate-600">
              {uiText("Use the line graph to inspect cohort spread, the grade chart to review the distribution across achievement bands, and the component means to spot whether weaker performance is concentrated in coursework, practical work, or the final examination.")}</div>
          </div>
        </div>
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-[1.25fr_0.95fr]">
        <div className="rounded-2xl border border-slate-200 bg-white p-5">
          <h3 className="text-lg font-semibold text-slate-800">{uiText("Component Trends by Performance Band")}</h3>
          <p className="mt-1 text-sm text-slate-500">
            {uiText("The cohort is split into ranked bands by overall course mark. Each line shows the average normalized performance for one component across those bands.")}</p>
          {componentBandChart.series.length ? (
            <>
              <div className="mt-5 rounded-2xl border border-slate-200 bg-slate-50 p-4">
                <svg viewBox="0 0 820 300" className="w-full">
                  <rect x="0" y="0" width="820" height="300" fill="white" rx="16" />
                  {[0, 25, 50, 75, 100].map((tick) => {
                    const y = 20 + (240 - (tick / 100) * 240);
                    return (
                      <g key={tick}>
                        <line x1="48" x2="788" y1={y} y2={y} stroke="#e2e8f0" strokeWidth="1" />
                        <text x="34" y={y + 4} fontSize="11" textAnchor="end" fill="#64748b">
                          {tick}%
                        </text>
                      </g>
                    );
                  })}
                  <line x1="48" x2="48" y1="20" y2="260" stroke="#94a3b8" strokeWidth="1.2" />
                  <line x1="48" x2="788" y1="260" y2="260" stroke="#94a3b8" strokeWidth="1.2" />
                  {componentBandChart.bands.map((band, index) => {
                    const x =
                      componentBandChart.bands.length === 1
                        ? 48 + 370
                        : 48 + (index / (componentBandChart.bands.length - 1)) * 740;
                    return (
                      <text key={uiText(band.label)} x={x} y="288" fontSize="11" textAnchor="middle" fill="#64748b">
                        {uiText(band.label)}
                      </text>
                    );
                  })}
                  <text
                    x="16"
                    y="146"
                    fontSize="11"
                    textAnchor="middle"
                    fill="#64748b"
                    transform="rotate(-90 16 146)"
                  >
                    {uiText("Average achievement")}</text>
                  {componentBandChart.series.map((component) => (
                    <path
                      key={component.key}
                      d={buildLinePath(component.bandValues, 740, 240)}
                      transform="translate(48 20)"
                      fill="none"
                      stroke={component.color}
                      strokeWidth="2.6"
                    />
                  ))}
                  {componentBandChart.series.flatMap((component) =>
                    component.bandValues.map((value, index) => {
                      const x =
                        componentBandChart.bands.length === 1
                          ? 48 + 370
                          : 48 + (index / (componentBandChart.bands.length - 1)) * 740;
                      const y = 20 + (240 - (value / 100) * 240);
                      return (
                        <circle
                          key={`${component.key}-${index}`}
                          cx={x}
                          cy={y}
                          r="4.5"
                          fill={component.color}
                          stroke="white"
                          strokeWidth="1.5"
                        />
                      );
                    }),
                  )}
                </svg>
              </div>
              <div className="mt-4 flex flex-wrap gap-3">
                {componentBandChart.series.map((component) => (
                  <div
                    key={component.key}
                    className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700"
                  >
                    <span className="h-3 w-3 rounded-full" style={{ backgroundColor: component.color }} />
                    <span className="font-semibold">{uiText(component.label)}</span>
                    <span className="text-slate-400">{uiText("normalized to ")}{component.max}</span>
                  </div>
                ))}
              </div>
              <div className="mt-4 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-600">
                <div className="font-semibold text-slate-700">{uiText("How to read it")}</div>
                <div className="mt-2 leading-6">
                  {uiText("`Band 1` is the strongest group by overall course mark, and the last band is the weakest. This makes it easier to see whether the final exam, coursework, or midterm drops faster as student performance declines.")}</div>
              </div>
            </>
          ) : (
            <div className="mt-5 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-500">
              {uiText("Import an SIS file to render the component trend graph.")}</div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5">
          <h3 className="text-lg font-semibold text-slate-800">{uiText("Assessment Component Means")}</h3>
          <p className="mt-1 text-sm text-slate-500">{uiText("Average achieved marks from the imported SIS component columns.")}</p>
          {componentAverageSeries.length ? (
            <div className="mt-5 space-y-4">
              {componentAverageSeries.map((component) => (
                <div key={component.key}>
                  <div className="flex items-center justify-between gap-3 text-sm">
                    <span className="font-semibold text-slate-700">{uiText(component.label)}</span>
                    <span className="text-slate-500">
                      {component.average} / {component.max}
                    </span>
                  </div>
                  <div className="mt-2 h-3 rounded-full bg-slate-100">
                    <div
                      className="h-3 rounded-full"
                      style={{
                        width: `${Math.max(component.normalizedAverage, component.average ? 8 : 0)}%`,
                        backgroundColor: component.color,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-5 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-500">
              {uiText("Component averages appear after importing an SIS worksheet with assessment columns.")}</div>
          )}
        </div>
      </div>

      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-5">
        <h3 className="text-lg font-semibold text-slate-800">{uiText("Grade Distribution")}</h3>
        <p className="mt-1 text-sm text-slate-500">{uiText("Counts and percentages as recorded in the report table.")}</p>
        <div className="mt-5 space-y-3">
          {gradeRows.map((row) => (
            <div key={row.key} className="grid grid-cols-[3rem_1fr_auto] items-center gap-3">
              <div className="text-sm font-semibold text-slate-700">{uiText(row.label)}</div>
              <div className="h-3 rounded-full bg-slate-100">
                <div
                  className="h-3 rounded-full bg-galala-blue"
                  style={{ width: `${Math.max((row.count / gradeMax) * 100, row.count ? 10 : 0)}%` }}
                />
              </div>
              <div className="text-right text-sm text-slate-600">
                {row.count} <span className="text-slate-400">({row.pct}%)</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function SummaryRow({ label, value, shaded = false }: { label: string; value: string | number; shaded?: boolean }) {useLocale();
  return (
    <tr className={shaded ? "bg-slate-50" : "bg-white"}>
      <td className="border-b border-slate-200 px-4 py-3 text-slate-600">{uiText(label)}</td>
      <td className="border-b border-slate-200 px-4 py-3 text-right font-semibold text-slate-800">{value}</td>
    </tr>
  );
}

export default ReportInsights;
