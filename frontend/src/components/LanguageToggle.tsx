import { useLocale } from '../i18n/ui';
import { useTranslation } from "react-i18next";

function LanguageToggle() {useLocale();
  const { i18n } = useTranslation();
  const isArabic = i18n.resolvedLanguage === "ar";

  return (
    <button
      className="rounded-full border border-galala-green/70 bg-galala-green px-4 py-2 text-sm font-semibold text-white shadow-sm"
      type="button"
      onClick={() => void i18n.changeLanguage(isArabic ? "en" : "ar")}
    >
      <span lang={isArabic?"en":"ar"} dir={isArabic?"ltr":"rtl"}>{isArabic ? "English" : "العربية"}</span>
    </button>
  );
}

export default LanguageToggle;
