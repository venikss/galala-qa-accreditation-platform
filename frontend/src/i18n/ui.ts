import { useTranslation } from 'react-i18next';
import i18n from './index';
import arabic from './ui.ar.json';
import frameworkEnglish from './framework.en.json';
import english from './ui.en.json';

type Values = Record<string, unknown>;
const arMessages: Record<string, string> = arabic;
const enFramework: Record<string, string> = frameworkEnglish;
const enMessages: Record<string, string> = english;
const normalizedArabic = new Map(Object.entries(arMessages).map(([key, value]) => [key.toLowerCase(), value]));
const patterns = Object.entries(arMessages).filter(([key]) => key.includes('{{')).map(([key, value]) => ({
  key, value,
  expression: new RegExp('^' + key.split(/\{\{\w+\}\}/g).map(part => part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('(.*?)') + '$'),
  parameters: [...key.matchAll(/\{\{(\w+)\}\}/g)].map(match => match[1]),
}));

/** Localize interface copy only. Never pass editable record values through this function. */
export function uiText(text: string | undefined, values: Values = {}): string {
  if (!text) return '';
  const isArabic = i18n.resolvedLanguage === 'ar';
  let message = isArabic
    ? arMessages[text] ?? normalizedArabic.get(text.toLowerCase()) ?? text
    : enFramework[text] ?? enMessages[text] ?? text;
  if (isArabic && message === text && !Object.keys(values).length) {
    for (const pattern of patterns) {
      const match = pattern.expression.exec(text);
      if (match) {
        message = pattern.value.replace(/\{\{(\w+)\}\}/g, (_, key: string) => uiText(match[pattern.parameters.indexOf(key) + 1]));
        break;
      }
    }
    if (message === text && /^[a-z_]+(?:\.(?:[a-z_]+|\d+))+$/.test(text)) return text.split('.').map(part => uiText(part)).join(' · ');
    if (message === text && text.includes('\n')) return text.split('\n').map(line => uiText(line)).join('\n');
    if (message === text && text.includes(': ')) {
      const index = text.indexOf(': ');
      const field = text.slice(0, index);
      if (field in arMessages || normalizedArabic.has(field.toLowerCase()) || /^[a-z_]+(?:\.(?:[a-z_]+|\d+))+$/.test(field)) return `${uiText(field)}: ${uiText(text.slice(index + 2))}`;
    }
  }
  return message.replace(/\{\{(\w+)\}\}/g, (token, key: string) => key in values ? String(values[key]) : token);
}
export function formatDate(value: string, dateOnly = false): string {
  const date = new Date(value);
  if (Number.isNaN(date.valueOf())) return value;
  const locale = i18n.resolvedLanguage === 'ar' ? 'ar-EG' : 'en-GB';
  return dateOnly ? date.toLocaleDateString(locale) : date.toLocaleString(locale);
}
export function useLocale() {
  const { i18n: instance } = useTranslation();
  return { ar: instance.resolvedLanguage === 'ar', locale: instance.resolvedLanguage === 'ar' ? 'ar-EG' : 'en-GB' };
}
/** Framework editions retain original text and hashes; translations are presentation data. */
export function sourceText(english?: string, arabic?: string): string {
  if (i18n.resolvedLanguage === 'ar') return arabic || uiText(english || 'Translation unavailable.');
  const source = english || arabic || '';
  return enFramework[source] ?? (/\p{Script=Arabic}/u.test(source) ? uiText('Translation unavailable.') : source);
}
