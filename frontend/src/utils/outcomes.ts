import { CLO, FullCourseData } from "../types/course";

export interface CloOption {
  index: number;
  code: string;
  text: string;
  label: string;
}

function normalized(value: string) {
  return value.trim().toLowerCase();
}

export function filledCloOptions(state: FullCourseData): CloOption[] {
  return state.clos
    .map((clo, index) => {
      const code = (clo.clo_code || "").trim();
      const text = (clo.clo_text || "").trim();
      if (!code || !text) {
        return null;
      }
      return {
        index,
        code,
        text,
        label: `${code} - ${text}`,
      };
    })
    .filter((value): value is CloOption => value !== null);
}

export function getFilledClo(state: FullCourseData, cloIndex: number | null | undefined): CloOption | null {
  if (cloIndex === null || cloIndex === undefined) {
    return null;
  }
  return filledCloOptions(state).find((option) => option.index === cloIndex) ?? null;
}

export function findLegacyCloIndex(
  clos: CLO[],
  legacyCode?: string | null,
  legacyText?: string | null,
): number | null {
  const code = normalized(legacyCode ?? "");
  const text = normalized(legacyText ?? "");
  if (!code && !text) {
    return null;
  }

  const exactCodeMatch = clos.findIndex((clo) => normalized(clo.clo_code) === code && code);
  if (exactCodeMatch >= 0) {
    return exactCodeMatch;
  }

  const exactTextMatch = clos.findIndex((clo) => normalized(clo.clo_text) === text && text);
  if (exactTextMatch >= 0) {
    return exactTextMatch;
  }

  const combinedMatch = clos.findIndex((clo) => {
    const cloCode = normalized(clo.clo_code);
    const cloText = normalized(clo.clo_text);
    return Boolean((code && cloCode && cloCode.includes(code)) || (text && cloText && cloText.includes(text)));
  });
  return combinedMatch >= 0 ? combinedMatch : null;
}

export function parseLegacyCloIndexes(value: string | null | undefined, clos: CLO[]): number[] {
  const raw = (value ?? "").trim();
  if (!raw) {
    return [];
  }

  const candidates = raw
    .split(/[\n,;|]+/)
    .map((part) => part.trim())
    .filter(Boolean);
  const matched = candidates.flatMap((candidate) => {
    const byCode = findLegacyCloIndex(clos, candidate, null);
    if (byCode !== null) {
      return [byCode];
    }
    const codePrefix = candidate.split("-")[0]?.trim() ?? "";
    const byPrefix = findLegacyCloIndex(clos, codePrefix, candidate);
    return byPrefix !== null ? [byPrefix] : [];
  });
  return Array.from(new Set(matched));
}

export function cloOptionsToSelectOptions(state: FullCourseData) {
  return filledCloOptions(state).map((option) => ({
    value: String(option.index),
    label: option.label,
  }));
}
