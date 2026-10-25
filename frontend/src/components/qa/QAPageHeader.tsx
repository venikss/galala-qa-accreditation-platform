import { uiText, useLocale } from '../../i18n/ui';
import { ReactNode } from "react";
import { Link } from "react-router-dom";

interface Props {
  eyebrow: string;
  title: string;
  description?: string;
  backTo?: string;
  backLabel?: string;
  action?: ReactNode;
}

function QAPageHeader({ eyebrow, title, description, backTo, backLabel, action }: Props) {useLocale();
  const titleIsArabic = /[\u0600-\u06ff]/.test(title);
  const descriptionIsArabic = Boolean(description && /[\u0600-\u06ff]/.test(description));
  return (
    <header className="overflow-hidden rounded-[2rem] border border-slate-200 bg-white shadow-panel">
      <div className="border-b border-slate-100 bg-[linear-gradient(120deg,#f8fafc_0%,#eef3f8_100%)] px-7 py-6 lg:px-9">
        <div className="flex flex-wrap items-start justify-between gap-5">
          <div className="max-w-4xl">
            {backTo ? (
              <Link to={backTo} className="mb-3 inline-flex text-sm font-semibold text-galala-blue hover:underline">
                {uiText(backLabel ?? "Back")}
              </Link>
            ) : null}
            <div className="text-xs font-bold uppercase tracking-[0.22em] text-slate-500">{eyebrow}</div>
            <h1
              className={`mt-2 text-3xl text-galala-blue lg:text-4xl ${
                titleIsArabic ? "font-arabic text-right leading-[1.5]" : "font-display"
              }`}
              dir={titleIsArabic ? "rtl" : undefined}
            >
              {title}
            </h1>
            {description ? (
              <p
                className={`mt-3 max-w-3xl text-sm leading-7 text-slate-600 ${
                  descriptionIsArabic ? "font-arabic text-right" : ""
                }`}
                dir={descriptionIsArabic ? "rtl" : undefined}
              >
                {description}
              </p>
            ) : null}
          </div>
          {action}
        </div>
      </div>
    </header>
  );
}

export default QAPageHeader;
