import { uiText, useLocale } from '../../i18n/ui';
import { QAIndicatorStatus } from "../../types/quality";

const STATUS_STYLES: Record<QAIndicatorStatus, string> = {
  missing: "border-slate-200 bg-slate-50 text-slate-600",
  "in-progress": "border-amber-200 bg-amber-50 text-amber-800",
  ready: "border-blue-200 bg-blue-50 text-galala-blue",
  verified: "border-emerald-200 bg-emerald-50 text-emerald-800",
};

const STATUS_LABELS: Record<QAIndicatorStatus, string> = {
  missing: "Missing",
  "in-progress": "In progress",
  ready: "Ready for verification",
  verified: "Self-verified",
};

function QAStatusBadge({ status }: { status: QAIndicatorStatus }) {useLocale();
  return (
    <span className={`inline-flex rounded-full border px-3 py-1 text-xs font-semibold ${STATUS_STYLES[status]}`}>
      {uiText(STATUS_LABELS[status])}
    </span>
  );
}

export default QAStatusBadge;
