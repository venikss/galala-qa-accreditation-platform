import { useEffect } from 'react';
import type { Preview } from '@storybook/react-vite';
import { Direction } from 'radix-ui';
import { MotionConfig } from 'motion/react';
import i18n from '../src/i18n';
import '../src/index.css';
import '../src/features/platform/platform.css';
import '../src/shared/ui/toolkit.css';

function PreviewFrame({ children, locale }: { children: React.ReactNode; locale: string }) {
  const dir = locale === 'ar' ? 'rtl' : 'ltr';
  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = dir;
    void i18n.changeLanguage(locale);
  }, [locale, dir]);
  return (
    <Direction.Provider dir={dir}>
      <MotionConfig reducedMotion="user">
        <main className="toolkit-preview" dir={dir} lang={locale}>{children}</main>
      </MotionConfig>
    </Direction.Provider>
  );
}

const preview: Preview = {
  globalTypes: {
    locale: {
      description: 'Interface language and reading direction',
      toolbar: { icon: 'globe', items: [{ value: 'en', title: 'English' }, { value: 'ar', title: 'العربية' }] },
    },
  },
  initialGlobals: { locale: 'en' },
  decorators: [(Story, context) => <PreviewFrame locale={context.globals.locale}><Story /></PreviewFrame>],
  parameters: {
    layout: 'padded',
    a11y: { test: 'error' },
    controls: { expanded: true },
  },
};

export default preview;
