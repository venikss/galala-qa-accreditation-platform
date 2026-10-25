import {cleanup,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {QueryClient,QueryClientProvider} from '@tanstack/react-query';
import {afterEach,beforeEach,it,expect,vi} from 'vitest';
import {StudyContext} from '../features/studies/hooks';
import AcademicImport from '../features/academic-data/AcademicImport';
import DatasetDetails from '../features/academic-data/DatasetDetails';
import ProgramDocumentFields from '../features/academic-data/ProgramDocumentFields';
import Publishing from '../features/publishing/Publishing';
import {Study} from '../shared/api/types';
import i18n from '../i18n';
import {MemoryRouter} from 'react-router-dom';
const study:Study={id:'s1',faculty:'f1',program:'p1',framework:'fw',academic_year:'2026',cycle:'test',profile:'full',title:'Synthetic',status:'draft',revision:1,permissions:{write:true,approve:false},workspace:'w1'};
function show(component:React.ReactNode,scope=study){const query=new QueryClient({defaultOptions:{queries:{retry:false}}});return render(<QueryClientProvider client={query}><MemoryRouter><StudyContext.Provider value={scope}>{component}</StudyContext.Provider></MemoryRouter></QueryClientProvider>);}
beforeEach(async()=>{await i18n.changeLanguage('en');});afterEach(()=>{cleanup();vi.unstubAllGlobals();});
it('previews an uploaded batch before committing the exact validated preview',async()=>{
 const mutations:string[]=[];let commit:unknown;
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{
  if(url.includes('/csrf/'))return new Response('{"csrfToken":"test"}');
  if(init?.method==='POST'){mutations.push(url);if(url.includes('import-preview')){expect(init.body).toBeInstanceOf(FormData);return new Response(JSON.stringify({valid:true,preview_id:'preview1',row_count:1,rows:[{kind:'profile',code:'P1',title:'Synthetic profile',period:'2026'}],errors:[]}));}commit=JSON.parse(String(init.body));return new Response('{"record_ids":["draft1"]}',{status:201});}
  return new Response('[]');
 }));
 const user=userEvent.setup();show(<AcademicImport/>);await user.click(screen.getByText('Import academic records'));
 await user.upload(screen.getByLabelText('CSV or JSON import file'),new File(['[]'],'synthetic.json',{type:'application/json'}));
 expect(screen.queryByRole('button',{name:'Commit validated batch'})).not.toBeInTheDocument();await user.click(screen.getByRole('button',{name:'Preview import'}));
 expect(await screen.findByText('Synthetic profile')).toBeInTheDocument();expect(mutations).toHaveLength(1);
 await user.click(screen.getByRole('button',{name:'Commit validated batch'}));await waitFor(()=>expect(commit).toEqual({preview_id:'preview1'}));expect(await screen.findByText('Import committed as drafts. Independent review is required.')).toBeInTheDocument();
});
it('shows invalid row feedback and offers no commit',async()=>{
 vi.stubGlobal('fetch',vi.fn(async(url:string)=>new Response(url.includes('/csrf/')?'{"csrfToken":"test"}':JSON.stringify({valid:false,preview_id:null,row_count:1,rows:[],errors:[{row:1,code:'BAD',errors:{payload:['Mission is required.']}}]}))));
 const user=userEvent.setup();show(<AcademicImport/>);await user.click(screen.getByText('Import academic records'));await user.upload(screen.getByLabelText('CSV or JSON import file'),new File(['[]'],'bad.json',{type:'application/json'}));await user.click(screen.getByRole('button',{name:'Preview import'}));expect(await screen.findByText(/Mission is required/)).toBeInTheDocument();expect(screen.queryByRole('button',{name:'Commit validated batch'})).not.toBeInTheDocument();
});
it('authors curriculum and NQF mappings in the qualification form',async()=>{
 const user=userEvent.setup();const view=render(<form><ProgramDocumentFields kind="qualification_description"/></form>);
 await user.type(screen.getByLabelText('Qualification name (English)'),'Synthetic degree');await user.selectOptions(screen.getByLabelText('Layout reference'),'qualification-ce');await user.click(screen.getByRole('button',{name:'Add curriculum course'}));await user.type(screen.getByLabelText('Course code'),'SYN101');await user.type(screen.getByLabelText('Outcome codes (comma separated)'),'P1,P2');await user.click(screen.getByRole('button',{name:'Add NQF alignment'}));await user.type(screen.getByLabelText('Outcome code'),'P1');await user.click(screen.getByLabelText('Knowledge and understanding'));
 const data=JSON.parse(String(new FormData(view.container.querySelector('form')!).get('program_document_fields')));expect(data).toMatchObject({qualification_name_en:'Synthetic degree',layout_source:'qualification-ce',curriculum:[{code:'SYN101',outcomes:['P1','P2']}],nqf_alignment:[{outcome_code:'P1',knowledge:true}]});
});
it('queues a program document for the selected record and reporting period',async()=>{
 let saved:unknown;
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{
  if(url.includes('/csrf/'))return new Response('{"csrfToken":"test"}');
  if(url.includes('/exports/')&&init?.method==='POST'){saved=JSON.parse(String(init.body));return new Response('{"id":"job1"}',{status:202});}
  if(url.includes('/datasets/'))return new Response(JSON.stringify([{id:'q2026',kind:'qualification_description',title:'Synthetic qualification',period:'2026',revision:2},{id:'q2025',kind:'qualification_description',title:'Prior qualification',period:'2025',revision:1}]));
  return new Response('[]');
 }));
 const user=userEvent.setup();show(<Publishing/>,{...study,workspace:undefined});await user.selectOptions(screen.getByLabelText('Document kind'),'qualification-description');await screen.findByRole('option',{name:/Synthetic qualification/});await user.selectOptions(screen.getByLabelText('Program record and period'),'q2026');await user.selectOptions(screen.getByLabelText('Format'),'docx');await user.click(screen.getByRole('button',{name:'Generate document'}));await waitFor(()=>expect(saved).toMatchObject({study_id:'s1',kind:'qualification-description',dataset_id:'q2026',format:'docx'}));
});

it('localizes nested record detail labels while preserving authored facts',async()=>{
 await i18n.changeLanguage('ar');const payload={layout_source:'qualification-cs',curriculum:[{code:'SYN101',title:'Original English course title',course_type:'Original course type',credit_hours:3,outcomes:['P1']}],nqf_alignment:[{outcome_code:'P1',knowledge:true}]};const original=JSON.stringify(payload);const view=render(<DatasetDetails payload={payload}/>);
 expect(screen.getByText('الخطة الدراسية')).toBeInTheDocument();expect(screen.getByText('نوع المقرر')).toBeInTheDocument();expect(screen.getByText('Original English course title')).toBeInTheDocument();expect(view.container.textContent).not.toContain('course_type');expect(view.container.textContent).not.toContain('nqf_alignment');expect(view.container.textContent).not.toContain('qualification-cs');expect(JSON.stringify(payload)).toBe(original);
});
