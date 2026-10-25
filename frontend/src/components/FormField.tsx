import { uiText, useLocale } from '../i18n/ui';
import {useOptionalCourseData} from "../context/CourseDataContext";
interface Option {
  value: string;
  label: string;
  labelAr?: string;
}

interface Props {
  label: string;
  fieldPath?: string;
  value: string;
  onChange: (value: string) => void;
  type?: "text" | "number" | "date" | "textarea" | "select";
  options?: Option[];
  placeholder?: string;
  readOnly?: boolean;
  error?: string;
  warning?: string;
  required?: boolean;
  min?: number;
  max?: number;
  step?: number | "any";
  rows?: number;
}

function FormField({
  label,
  fieldPath,
  value,
  onChange,
  type = "text",
  options,
  placeholder,
  readOnly,
  error,
  warning,
  required,
  min,
  max,
  step,
  rows = 4,
}: Props) {useLocale();
  const canWrite=useOptionalCourseData()?.canWrite!==false;
  readOnly=readOnly||!canWrite;
  const classes = `mt-2 w-full rounded-2xl border px-4 py-3 text-sm shadow-sm outline-none transition ${
    error
      ? "border-red-500 bg-red-50"
      : warning
        ? "border-amber-400 bg-amber-50"
        : readOnly
          ? "field-readonly border-slate-200"
          : "border-slate-200 bg-white focus:border-galala-blue"
  }`;

  return (
    <label className="block" data-course-path={fieldPath}>
      <span className="text-sm font-semibold text-slate-700">
        {uiText(label)}
        {required ? " *" : ""}
      </span>
      {type === "textarea" ? (
        <textarea
          className={classes}
          aria-required={required||undefined}
          aria-invalid={!!error}
          value={value}
          rows={rows}
          readOnly={readOnly}
          placeholder={placeholder?uiText(placeholder):undefined}
          onChange={(event) => onChange(event.target.value)}
        />
      ) : type === "select" ? (
        <select
          className={classes}
          aria-required={required||undefined}
          aria-invalid={!!error}
          value={value}
          disabled={readOnly}
          onChange={(event) => onChange(event.target.value)}
        >
          <option value="">{placeholder?uiText(placeholder):uiText("Select...")}</option>
          {options?.map((option) => (
            <option key={option.value} value={option.value}>
              {uiText(option.label)}
            </option>
          ))}
        </select>
      ) : (
        <input
          className={classes}
          aria-required={required||undefined}
          aria-invalid={!!error}
          type={type}
          value={value}
          readOnly={readOnly}
          placeholder={placeholder?uiText(placeholder):undefined}
          min={min}
          max={max}
          step={step}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
      {error ? <span className="mt-1 block text-xs text-red-600">{uiText(error)}</span> : null}
      {!error && warning ? <span className="mt-1 block text-xs text-amber-600">{uiText(warning)}</span> : null}
    </label>
  );
}

export default FormField;
