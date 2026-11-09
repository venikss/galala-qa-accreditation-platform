import { uiText, useLocale } from '../i18n/ui';
import { useEffect, useId, useMemo, useRef, useState } from "react";

import {useOptionalCourseData} from "../context/CourseDataContext";
import { CatalogOption } from "../utils/catalogs";

interface SearchableOption extends CatalogOption {
  keywords?: string[];
  secondaryLabel?: string;
}

interface Props {
  label: string;
  fieldPath?: string;
  value: string;
  options: SearchableOption[];
  onChange: (value: string) => void;
  onSelectOption?: (option: SearchableOption) => void;
  placeholder?: string;
  required?: boolean;
  readOnly?: boolean;
  disabled?: boolean;
  helperText?: string;
  error?: string;
  warning?: string;
}

function SearchableCombobox({
  label,
  fieldPath,
  value,
  options,
  onChange,
  onSelectOption,
  placeholder,
  required,
  readOnly,
  disabled,
  helperText,
  error,
  warning,
}: Props) {useLocale();
  const canWrite=useOptionalCourseData()?.canWrite!==false;
  const [open, setOpen] = useState(false);
  const [activeIndex,setActiveIndex]=useState(-1);
  const [isFiltering, setIsFiltering] = useState(false);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const inputId = useId();
  const listId = useId();
  const helperId = useId();
  const normalizedValue = value.trim().toLowerCase();

  useEffect(() => {
    function handlePointerDown(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) {
        setOpen(false);
        setIsFiltering(false);
      }
    }
    window.addEventListener("mousedown", handlePointerDown);
    return () => window.removeEventListener("mousedown", handlePointerDown);
  }, []);

  const filteredOptions = useMemo(() => {
    if (!normalizedValue || !isFiltering) {
      return options.slice(0, 12);
    }
    return options
      .filter((option) => {
        const haystack = [option.label, option.value, option.secondaryLabel ?? "", ...(option.keywords ?? [])]
          .join(" ")
          .toLowerCase();
        return haystack.includes(normalizedValue);
      })
      .slice(0, 12);
  }, [isFiltering, normalizedValue, options]);

  const classes = `mt-2 w-full rounded-2xl border px-4 py-3 text-sm shadow-sm outline-none transition ${
    error
      ? "border-red-500 bg-red-50"
      : warning
        ? "border-amber-400 bg-amber-50"
        : "border-slate-200 bg-white focus:border-galala-blue"
  }`;

  function handleSelect(option: SearchableOption) {
    if(readOnly||disabled||!canWrite)return;
    onChange(option.label);
    onSelectOption?.(option);
    setIsFiltering(false);
    setOpen(false);
  }

  return (
    <div ref={rootRef} className="relative block" data-course-path={fieldPath}>
      <label htmlFor={inputId} className="text-sm font-semibold text-slate-700">
        {uiText(label)}
        {required ? " *" : ""}
      </label>
      <div className="relative">
        <input
          id={inputId}
          className={`${classes} pe-14`}
          role="combobox"
          disabled={!canWrite||disabled}
          readOnly={readOnly}
          aria-required={required||undefined}
          aria-invalid={!!error}
          aria-expanded={open}
          aria-activedescendant={open&&activeIndex>=0?`${listId}-option-${activeIndex}`:undefined}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-describedby={helperText ? helperId : undefined}
          value={value}
          placeholder={placeholder?uiText(placeholder):undefined}
          onKeyDown={(event)=>{
            if(readOnly||disabled||!canWrite)return;
            if(event.key==="ArrowDown"){event.preventDefault();setOpen(true);setActiveIndex(index=>Math.min(index+1,filteredOptions.length-1));}
            else if(event.key==="ArrowUp"){event.preventDefault();setOpen(true);setActiveIndex(index=>Math.max(index-1,0));}
            else if(event.key==="Escape"){setOpen(false);setActiveIndex(-1);}
            else if(event.key==="Enter"&&open&&activeIndex>=0&&filteredOptions[activeIndex]){event.preventDefault();handleSelect(filteredOptions[activeIndex]);setActiveIndex(-1);}
          }}
          onFocus={() => {
            if(!readOnly&&!disabled&&canWrite)setOpen(true);
            setIsFiltering(false);
          }}
          onClick={() => {
            if(!readOnly&&!disabled&&canWrite)setOpen(true);
            setIsFiltering(false);
          }}
          onChange={(event) => {
            if(readOnly||disabled||!canWrite)return;
            onChange(event.target.value);
            if(!readOnly&&!disabled&&canWrite)setOpen(true);
            setIsFiltering(true);setActiveIndex(-1);
          }}
        />
        <button
          type="button"
          className="course-combobox-toggle absolute bottom-1 end-1 flex h-11 w-11 items-center justify-center rounded-xl text-slate-600 hover:bg-slate-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-galala-blue"
          disabled={readOnly||disabled||!canWrite}
          aria-label={uiText("Toggle {{value0}} options", {value0: label})}
          aria-controls={listId}
          aria-expanded={open}
          onClick={() => {
            setOpen((current) => !current);
            setIsFiltering(false);
          }}
        >
          <svg aria-hidden="true" viewBox="0 0 20 20" className="h-4 w-4" fill="none">
            <path
              d="m5 7.5 5 5 5-5"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      </div>
      {open ? (
        <div
          id={listId}
          role="listbox"
          className="absolute z-20 mt-2 max-h-64 w-full overflow-auto rounded-2xl border border-slate-200 bg-white p-2 shadow-panel"
        >
          {filteredOptions.length ? (
            filteredOptions.map((option,index) => (
              <button
                key={option.value}
                type="button"
                role="option"
                id={`${listId}-option-${index}`}
                aria-selected={index===activeIndex}
                onMouseEnter={()=>setActiveIndex(index)}
                className={`block w-full rounded-xl px-3 py-3 text-start text-sm transition hover:bg-galala-blue/5 ${index===activeIndex?"bg-galala-blue/5":""}`}
                onMouseDown={(event) => event.preventDefault()}
                onClick={() => handleSelect(option)}
              >
                <div className="font-semibold text-slate-700">{option.label}</div>
                {option.secondaryLabel ? <div className="mt-1 text-xs text-slate-500">{option.secondaryLabel}</div> : null}
              </button>
            ))
          ) : (
            <div className="px-3 py-3 text-sm text-slate-500">{uiText("No matching options.")}</div>
          )}
        </div>
      ) : null}
      {helperText ? <span id={helperId} className="mt-1 block text-xs text-slate-500">{uiText(helperText)}</span> : null}
      {error ? <span className="mt-1 block text-xs text-red-600">{uiText(error)}</span> : null}
      {!error && warning ? <span className="mt-1 block text-xs text-amber-600">{uiText(warning)}</span> : null}
    </div>
  );
}

export default SearchableCombobox;
