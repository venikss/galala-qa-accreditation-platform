import { act, cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import i18n, { LANGUAGE_STORAGE_KEY } from '../i18n';
import { sourceText, uiText } from '../i18n/ui';
import Login from '../features/identity/Login';
import Standards from '../features/studies/Standards';
import SelfStudy from '../features/self-study/SelfStudy';
import AssessmentPage from '../pages/AssessmentPage';
import { CourseDataProvider } from '../context/CourseDataContext';
import { StudyContext } from '../features/studies/hooks';
import { Study } from '../shared/api/types';
import { PlatformError } from '../shared/api/client';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const study: Study = {id:'study',faculty:'faculty',program:null,framework:'framework',academic_year:'2026',cycle:'2026',profile:'full',title:'User-authored study',status:'draft',revision:1,permissions:{write:true,approve:true,editable_standard_ids:['INST-01']}};
const framework = JSON.parse(readFileSync(resolve(process.cwd(),'../frameworks/institutional-accreditation-2025.json'), 'utf8'));
const first = framework.standards[0].indicators[0];
function contentWithoutLanguageSwitch() {
  const clone = document.body.cloneNode(true) as HTMLElement;
  clone.querySelectorAll('[lang]').forEach(element => element.remove());
  return clone.textContent || '';
}
function withStudy(view: React.ReactNode, route='/') {
  const client = new QueryClient({defaultOptions:{queries:{retry:false},mutations:{retry:false}}});
  return render(<QueryClientProvider client={client}><StudyContext.Provider value={study}><MemoryRouter initialEntries={[route]}><Routes><Route path="*" element={view}/><Route path="/studies/:studyId/indicators/:indicatorId" element={view}/></Routes></MemoryRouter></StudyContext.Provider></QueryClientProvider>);
}
beforeEach(async()=>{await i18n.changeLanguage('en');});
afterEach(async()=>{cleanup();vi.unstubAllGlobals();await i18n.changeLanguage('en');});

describe('English and Arabic interface',()=>{
  it('switches the entire login, persists the choice and updates document direction',async()=>{
    const user=userEvent.setup();
    render(<Login onSuccess={vi.fn()}/>);
    expect(contentWithoutLanguageSwitch()).not.toMatch(/\p{Script=Arabic}/u);
    await user.click(screen.getByRole('button',{name:'العربية'}));
    expect(screen.getByRole('heading',{name:'ضمان الجودة'})).toBeInTheDocument();
    expect(screen.getByLabelText('اسم المستخدم')).toBeInTheDocument();
    expect(contentWithoutLanguageSwitch()).not.toMatch(/[A-Za-z]/);
    expect(localStorage.getItem(LANGUAGE_STORAGE_KEY)).toBe('ar');
    expect(document.documentElement).toHaveAttribute('dir','rtl');
    expect(document.documentElement).toHaveAttribute('lang','ar');
    expect(document.title).toBe('جامعة الجلالة | ضمان الجودة');
    await user.click(screen.getByRole('button',{name:'تسجيل الدخول'}));
    expect(await screen.findByText('أدخل اسم المستخدم.')).toBeInTheDocument();
    await user.click(screen.getByRole('button',{name:'English'}));
    expect(screen.getByRole('heading',{name:'Quality assurance'})).toBeInTheDocument();
    expect(screen.getByText('Enter your username.')).toBeInTheDocument();
    expect(document.documentElement).toHaveAttribute('dir','ltr');
  });

  it('localizes statuses, structured errors, interpolated validation and readiness messages',async()=>{
    await i18n.changeLanguage('ar');
    expect(uiText('faculty_admin')).toBe('مسؤول الكلية');
    expect(uiText('payload: curriculum.0.credit_hours: Input should be greater than 0')).not.toMatch(/[A-Za-z]/);
    expect(uiText('Full qualification descriptions')).toBe('الأوصاف الكاملة للمؤهلات');
    expect(uiText(new PlatformError(400,{non_field_errors:['Invalid username or password.']}).message)).toBe('أخطاء البيانات: اسم المستخدم أو كلمة المرور غير صحيحة.');
    expect(uiText('Total must equal 100% (currently 85%)')).toContain('85');
    expect(uiText('INST-01-01-R01: accepted evidence file is missing')).not.toContain('accepted');
    expect(uiText('Course Specification')).toBe('توصيف المقرر');
    await i18n.changeLanguage('en');
    expect(uiText('faculty_admin')).toBe('Faculty administrator');
    expect(uiText('Fulfilled — مستوفى')).toBe('Fulfilled');
  });

  it('provides English for every incorrectly tagged framework title, guidance point and requirement without changing sources',async()=>{
    for (const kind of ['program','institutional']) {
      const source = JSON.parse(readFileSync(resolve(process.cwd(),`../frameworks/${kind}-accreditation-2025.json`),'utf8'));
      const original=JSON.stringify(source);
      for (const standard of source.standards) for (const indicator of standard.indicators) {
        const values=[sourceText(indicator.titleEn,indicator.titleAr),...indicator.guidanceEn.map((text:string,index:number)=>sourceText(text,indicator.guidanceAr[index])),...indicator.requirements.map((item:{labelEn:string;labelAr:string})=>sourceText(item.labelEn,item.labelAr))];
        for (const text of values) {expect(text).not.toMatch(/\p{Script=Arabic}/u);expect(text).not.toBe('Translation unavailable.');}
      }
      expect(JSON.stringify(source)).toBe(original);
    }
  });

  it('renders framework guidance and judgments in one selected language and preserves a draft when switching',async()=>{
    vi.stubGlobal('fetch',vi.fn(async(url:string)=>new Response(JSON.stringify(url.includes('/frameworks/')?{id:'framework',catalog:framework}:[]))));
    withStudy(<Standards/>,`/studies/study/indicators/${first.id}`);
    await screen.findByText(sourceText(first.titleEn,first.titleAr));
    expect(document.body.textContent).not.toMatch(/\p{Script=Arabic}/u);
    const user=userEvent.setup();
    await user.type(screen.getByLabelText('Narrative'),'English user-authored narrative');
    await act(()=>i18n.changeLanguage('ar'));
    expect(screen.getByRole('heading',{name:first.titleAr})).toBeInTheDocument();
    expect(screen.getByLabelText('السرد')).toHaveValue('English user-authored narrative');
    expect(screen.getByRole('option',{name:'مستوفى جزئياً'})).toHaveValue('partial');
    expect(document.body.textContent).not.toContain('Evidence-based evaluation');
    expect(screen.getAllByText(first.guidanceAr[0]).length).toBeGreaterThan(0);
  });

  it('localizes course editor headings, built-in options and validation while retaining saved option values',async()=>{
    await i18n.changeLanguage('ar');
    render(<MemoryRouter><CourseDataProvider><AssessmentPage/></CourseDataProvider></MemoryRouter>);
    expect(screen.getByRole('heading',{name:'أساليب التقييم'})).toBeInTheDocument();
    expect(screen.getAllByRole('option',{name:'الأسبوع 5'})[0]).toHaveValue('Week 5');
    expect(document.body.textContent).not.toContain('Total must equal');
    expect(document.body.textContent).not.toContain('Final Practical/Clinical Exam');
  });

  it('translates standard self-study section labels without persisting translated metadata',async()=>{
    await i18n.changeLanguage('ar');
    let saved:Record<string,unknown>|undefined;
    vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{
      if(url.includes('/csrf/'))return new Response(JSON.stringify({csrfToken:'test'}));
      if(init?.method==='POST'){saved=JSON.parse(String(init.body));return new Response(JSON.stringify({...saved,id:'section',revision:1}),{status:201});}
      return new Response('[]');
    }));
    withStudy(<SelfStudy/>);
    const user=userEvent.setup();
    await user.type(screen.getByLabelText('الملف التعريفي للكلية / البرنامج'),'Original English content');
    await user.click(screen.getAllByRole('button',{name:'حفظ القسم'})[0]);
    await waitFor(()=>expect(saved).toMatchObject({key:'profile',title:'Faculty / program profile',content:'Original English content'}));
    expect(document.body.textContent).not.toContain('Faculty / program profile');
  });
  it('restores the saved language when the localization module initializes again',async()=>{
    localStorage.setItem(LANGUAGE_STORAGE_KEY,'ar');
    vi.resetModules();
    const restarted = (await import('../i18n')).default;
    expect(restarted.resolvedLanguage).toBe('ar');
    expect(document.documentElement).toHaveAttribute('dir','rtl');
  });

});
