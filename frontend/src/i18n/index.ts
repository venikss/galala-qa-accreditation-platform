import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import ar from "./ar.json";
import en from "./en.json";

export const LANGUAGE_STORAGE_KEY = 'galala-language';
function savedLanguage() {
  try { return localStorage.getItem(LANGUAGE_STORAGE_KEY) === 'ar' ? 'ar' : 'en'; }
  catch { return 'en'; }
}
export function applyLanguage(language: string) {
  const normalized = language.split('-')[0] === 'ar' ? 'ar' : 'en';
  if (typeof document !== 'undefined') {
    document.documentElement.lang = normalized;
    document.documentElement.dir = normalized === 'ar' ? 'rtl' : 'ltr';
    document.title = normalized === 'ar' ? 'جامعة الجلالة | ضمان الجودة' : 'Galala University | Quality Assurance';
  }
  try { localStorage.setItem(LANGUAGE_STORAGE_KEY, normalized); } catch { /* Storage can be disabled. */ }
}
i18n.on('languageChanged', applyLanguage);
i18n.use(initReactI18next).init({
  resources: {
    en: { translation: en },
    ar: { translation: ar },
  },
  lng: savedLanguage(),
  supportedLngs: ['en', 'ar'],
  load: 'languageOnly',
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});
applyLanguage(i18n.language);

export default i18n;
