import { uiText, useLocale } from '../i18n/ui';
import { useEffect, useState } from "react";

import { ASSESSMENT_TIMING_OPTIONS } from "../utils/constants";

interface Props {
  value: string;
  ariaLabel?: string;
  onChange: (value: string) => void;
  selectClassName?: string;
  inputClassName?: string;
}

const BUILT_IN_VALUES = new Set(ASSESSMENT_TIMING_OPTIONS.map((option) => option.value).filter((value) => value !== "Other"));

function presetFromValue(value: string) {
  const trimmed = value.trim();
  if (!trimmed) {
    return "";
  }
  return BUILT_IN_VALUES.has(trimmed) ? trimmed : "Other";
}

function TimingSelect({ value, onChange, selectClassName, inputClassName, ariaLabel }: Props) {useLocale();
  const [customMode, setCustomMode] = useState(() => presetFromValue(value) === "Other");

  useEffect(() => {
    const presetValue = presetFromValue(value);
    if (presetValue === "Other") {
      setCustomMode(true);
      return;
    }
    if (value.trim()) {
      setCustomMode(false);
    }
  }, [value]);

  const presetValue = customMode ? "Other" : presetFromValue(value);
  const customValue = presetFromValue(value) === "Other" ? value : "";

  return (
    <div className="space-y-2">
      <select
        aria-label={ariaLabel || uiText("Timing")}
        className={selectClassName}
        value={presetValue}
        onChange={(event) => {
          const nextValue = event.target.value;
          if (!nextValue) {
            setCustomMode(false);
            onChange("");
            return;
          }
          if (nextValue === "Other") {
            setCustomMode(true);
            if (presetFromValue(value) !== "Other") {
              onChange("");
            }
            return;
          }
          setCustomMode(false);
          onChange(nextValue);
        }}
      >
        <option value="">{uiText("Select timing...")}</option>
        {ASSESSMENT_TIMING_OPTIONS.map((option) => (
          <option key={option.value} value={option.value}>
            {uiText(option.label)}
          </option>
        ))}
      </select>
      {customMode ? (
        <input
          aria-label={`${ariaLabel || uiText("Timing")} ${uiText("Other")}`}
          className={inputClassName ?? selectClassName}
          value={customValue}
          placeholder={uiText("Enter custom timing...")}
          onChange={(event) => onChange(event.target.value)}
        />
      ) : null}
    </div>
  );
}

export default TimingSelect;
