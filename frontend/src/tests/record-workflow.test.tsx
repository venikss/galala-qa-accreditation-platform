import { cleanup,render,screen,waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient,QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter,Route,Routes } from 'react-router-dom';
import { beforeEach,afterEach,it,expect,vi } from 'vitest';
import Records from '../features/records/Records';
import StudyList from '../features/studies/StudyList';
import Preparation from '../features/studies/Preparation';
import { CourseDataProvider } from '../context/CourseDataContext';
import { StudyContext } from '../features/studies/hooks';
import { Study } from '../shared/api/types';
import i18n from '../i18n';
const workspace={id:'w1',faculty:'f1',program:'p1',academic_year:'2026',semester:'fall',permissions:{write:true,approve:false}};
const study:Study={id:'s1',faculty:'f1',program:'p1',academic_year:'2026',cycle:'2026',framework:'fw1',profile:'full',title:'Synthetic study',status:'draft',revision:7,permissions:{write:true,approve:false}};
function wrapper(view:React.ReactNode,route:string){const query=new QueryClient({defaultOptions:{queries:{retry:false}}});return render(<QueryClientProvider client={query}><CourseDataProvider><MemoryRouter initialEntries={[route]}><Routes><Route path="/records/*" element={view}/><Route path="/studies" element={view}/><Route path="/studies/s1/preparation" element={view}/><Route path="/course-info" element={<p>Editor opened</p>}/><Route path="/studies/new-study/preparation" element={<p>Preparation opened</p>}/></Routes></MemoryRouter></CourseDataProvider></QueryClientProvider>);}
beforeEach(async()=>{localStorage.clear();sessionStorage.clear();await i18n.changeLanguage('en');});afterEach(()=>{cleanup();vi.unstubAllGlobals();});
function defaults(url:string){if(url.includes('/auth/me/'))return {id:'user',username:'author',first_name:'',last_name:'',is_staff:true,memberships:[]};if(url.includes('/faculties/'))return [{id:'f1',name:'Synthetic faculty',code:'F'}];if(url.includes('/programs/'))return [{id:'p1',faculty:'f1',name:'Synthetic program',code:'P'}];if(url.includes('/csrf/'))return {csrfToken:'test'};return [];}
it('creates a course offering from Records without creating a study',async()=>{
 let scopeCreated=false;let postedCourse:Record<string,unknown>|undefined;const studyPosts:string[]=[];
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{
  if(init?.method==='POST'&&url.includes('/studies/'))studyPosts.push(url);
  if(url.includes('/record-workspaces/resolve/')){scopeCreated=true;return new Response(JSON.stringify(workspace),{status:201});}
  if(url.endsWith('/record-workspaces/w1/'))return new Response(JSON.stringify(workspace));
  if(url.endsWith('/record-workspaces/'))return new Response(JSON.stringify(scopeCreated?[workspace]:[]));
  if(url.endsWith('/courses/')&&init?.method==='POST'){postedCourse=JSON.parse(String(init.body));return new Response(JSON.stringify({...postedCourse,id:'course',revision:1}),{status:201});}
  return new Response(JSON.stringify(defaults(url)));
 }));
 const user=userEvent.setup();wrapper(<Records/>,'/records/courses');await screen.findByRole('option',{name:'Synthetic program'});await user.selectOptions(screen.getByLabelText('Program'),'p1');await user.click(screen.getByRole('button',{name:'Open records'}));await user.click(await screen.findByRole('button',{name:'Create course file'}));await user.type(screen.getByLabelText('Course title'),'Synthetic algorithms');await user.type(screen.getByLabelText('Course code'),'SYN101');await user.click(screen.getByRole('button',{name:'Create & open editor'}));
 expect(await screen.findByText('Editor opened')).toBeInTheDocument();expect(postedCourse).toMatchObject({workspace:'w1',course_code:'SYN101'});expect(postedCourse).not.toHaveProperty('study');expect(studyPosts).toEqual([]);
});
it('starts study preparation before records exist and applies the configured compatible defaults',async()=>{
 let created:Record<string,unknown>|undefined;
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{
  if(url.endsWith('/studies/')&&init?.method==='POST'){created=JSON.parse(String(init.body));return new Response(JSON.stringify({...created,id:'new-study'}),{status:201});}
  if(url.includes('/study-setup/'))return new Response(JSON.stringify([{kind:'program',framework:'fw1',template:null,profile:'full'}]));
  if(url.includes('/frameworks/'))return new Response(JSON.stringify([{id:'fw1',type:'program',version:'2025',title:'Program framework',catalog:{titleEn:'Program framework',standards:[]}}]));
  return new Response(JSON.stringify(defaults(url)));
 }));
 const user=userEvent.setup();wrapper(<StudyList/>,'/studies');await user.click(await screen.findByRole('button',{name:'Create study'}));await user.selectOptions(screen.getByLabelText('Study type'),'program');await screen.findByRole('option',{name:'Synthetic program'});await user.click(screen.getByRole('button',{name:'Continue'}));expect(screen.queryByRole('combobox',{name:'Framework edition'})).not.toBeInTheDocument();await user.click(await screen.findByRole('button',{name:'Create preparation workspace'}));
 expect(await screen.findByText('Preparation opened')).toBeInTheDocument();expect(created).toMatchObject({faculty:'f1',program:'p1',framework:'fw1',template:null,profile:'full'});expect(created?.title).toContain('Synthetic program');
});
it('selects a reviewed version through the study checklist with a revision check',async()=>{
 let selection:Record<string,unknown>|undefined;let revision='';
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{
  if(url.endsWith('/studies/s1/records/')&&init?.method==='POST'){selection=JSON.parse(String(init.body));revision=new Headers(init.headers).get('If-Match')||'';return new Response(JSON.stringify({id:'selection'}),{status:201});}
  if(url.includes('/readiness/'))return new Response(JSON.stringify({total:1,ready_count:0,missing_sections:['profile'],unreviewed_or_stale_datasets:[],indicators:[]}));
  if(url.includes('/record-workspaces/'))return new Response(JSON.stringify([workspace]));
  if(url.includes('/courses/?workspace='))return new Response(JSON.stringify([{id:'reviewed-course',title:'Newer draft',revision:5,review_state:'draft',reviewed_source:{title:'Reviewed course',revision:4}},{id:'draft-course',title:'Unreviewed course',revision:2,review_state:'draft'}]));
  return new Response(JSON.stringify(defaults(url)));
 }));
 const user=userEvent.setup();wrapper(<StudyContext.Provider value={study}><Preparation/></StudyContext.Provider>,'/studies/s1/preparation');await screen.findByRole('option',{name:/2026/});await user.selectOptions(screen.getByLabelText('Source academic period'),'w1');await user.click(await screen.findByRole('button',{name:'Select reviewed version'}));await waitFor(()=>expect(selection).toMatchObject({resource:'courses',record_id:'reviewed-course',revision:4,replace:false}));expect(revision).toBe('7');expect(screen.queryByText('Unreviewed course')).not.toBeInTheDocument();expect(screen.queryByText('Newer draft')).not.toBeInTheDocument();
});
