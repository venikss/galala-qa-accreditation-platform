import { uiText, useLocale } from '../../i18n/ui';
export function useLabels() {
  const { ar } = useLocale();
  return { ar, label: uiText };
}
