import {cleanup,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {QueryClient,QueryClientProvider} from '@tanstack/react-query';
import {MemoryRouter} from 'react-router-dom';
import {beforeEach,afterEach,it,expect,vi} from 'vitest';
import CollectionPlan from '../features/studies/CollectionPlan';
import SelectedRecords from '../features/studies/SelectedRecords';
import SaveAsEvidence from '../features/publishing/SaveAsEvidence';
import Home from '../features/records/Home';
import {StudyContext} from '../features/studies/hooks';
import {Study,ExportJob} from '../shared/api/types';
import i18n from '../i18n';
const study:Study={id:'study',faculty:'faculty',program:'program',academic_year:'2026',cycle:'synthetic',framework:'framework',profile:'full',title:'Synthetic study',status:'draft',revision:9,permissions:{write:true,approve:true}};
function wrap(view:React.ReactNode){return render(<QueryClientProvider client={new QueryClient({defaultOptions:{queries:{retry:false}}})}><MemoryRouter><StudyContext.Provider value={study}>{view}</StudyContext.Provider></MemoryRouter></QueryClientProvider>);}
beforeEach(async()=>{await i18n.changeLanguage('en');});afterEach(()=>{cleanup();vi.unstubAllGlobals();});
it('saves exact record codes and source periods with revision protection',async()=>{
 let saved:Record<string,unknown>|undefined;let revision='';
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{
  if(url.includes('/csrf/'))return new Response(JSON.stringify({csrfToken:'test'}));
  if(url.includes('/collection-plan/')&&init?.method==='PUT'){saved=JSON.parse(String(init.body));revision=new Headers(init.headers).get('If-Match')||'';return new Response(JSON.stringify({configured:true,number:1,rules:saved?.rules,confirmed:false}));}
  if(url.includes('/collection-plan/'))return new Response(JSON.stringify({configured:false,required:true,number:0,rules:[],confirmed:false}));
  if(url.includes('/frameworks/'))return new Response(JSON.stringify({catalog:{standards:[{id:'S1',code:'1',titleEn:'Standard',titleAr:'معيار',indicators:[]}]}}));
  return new Response('[]');
 }));
 const user=userEvent.setup();wrap(<CollectionPlan/>);await user.click(await screen.findByRole('button',{name:'Configure collection plan'}));await user.type(screen.getByLabelText('Academic basis and coverage rationale'),'Synthetic curriculum inventory');await user.click(screen.getByRole('button',{name:'Add collection requirement'}));await user.type(screen.getByLabelText('Requirement title'),'Fall course files');await user.type(screen.getByLabelText(/^Required record codes/),'SYN101, SYN102');await user.selectOptions(screen.getByLabelText('Semester'),'fall');await user.selectOptions(screen.getByLabelText('Required course approval scope'),'complete_file');await user.click(screen.getByRole('button',{name:'Save plan for independent confirmation'}));
 await waitFor(()=>expect(saved).toMatchObject({rationale:'Synthetic curriculum inventory',rules:[{resource:'courses',course_stage:'complete_file',codes:['SYN101','SYN102'],periods:[{academic_year:'2026',semester:'fall'}]}]}));expect(revision).toBe('9');
});
it('shows missing code and period details without claiming coverage is complete',async()=>{
 vi.stubGlobal('fetch',vi.fn(async(url:string)=>new Response(JSON.stringify(url.includes('/collection-plan/')?{configured:true,required:true,number:1,rules:[],rationale:'Synthetic inventory',confirmed:true}:[]))));
 wrap(<CollectionPlan results={[{key:'courses',title:'Course files',resource:'courses',period:{academic_year:'2025',semester:'spring'},minimum:2,matched_count:1,missing_count:1,missing_codes:['SYN102'],unreviewed_ids:[],ready:false}]}/>);
 expect(await screen.findByText('Missing records')).toBeInTheDocument();expect(screen.getByText(/SYN102/)).toBeInTheDocument();expect(screen.getByRole('link',{name:'Complete required records'})).toHaveAttribute('href',expect.stringContaining('year=2025'));
});
it('previews a reviewed revision before explicitly applying it',async()=>{
 const select=vi.fn(async()=>{});
 vi.stubGlobal('fetch',vi.fn(async()=>new Response(JSON.stringify({selected_revision:1,proposed_revision:3,limit:200,changes:[{field:'title',before:'Old title',after:'New title'}]}))));
 const user=userEvent.setup();wrap(<SelectedRecords rows={[{id:'pin',resource:'courses',record_id:'original',title:'Original',revision:1,latest_revision:4,latest_reviewed_revision:3,reviewed:true}]} select={select} refresh={async()=>{}}/>);
 expect(screen.queryByRole('button',{name:'Select newer reviewed version'})).not.toBeInTheDocument();await user.click(screen.getByRole('button',{name:'Compare reviewed versions'}));await screen.findByText('"New title"');expect(select).not.toHaveBeenCalled();await user.click(screen.getByRole('button',{name:'Select newer reviewed version'}));expect(select).toHaveBeenCalledWith('courses','original',3,true,'specification');
});
it('unselects with the current study revision and refreshes without deleting the source',async()=>{
 const calls:string[]=[];let revision='';const refresh=vi.fn(async()=>{});
 vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{if(url.includes('/csrf/'))return new Response(JSON.stringify({csrfToken:'test'}));calls.push(url);revision=new Headers(init?.headers).get('If-Match')||'';return new Response(null,{status:204});}));
 const user=userEvent.setup();wrap(<SelectedRecords rows={[{id:'pin',resource:'courses',record_id:'original',title:'Original',revision:1,latest_revision:1,latest_reviewed_revision:1,reviewed:true}]} select={async()=>{}} refresh={refresh}/>);
 await user.click(screen.getByRole('button',{name:'Unselect record'}));await waitFor(()=>expect(refresh).toHaveBeenCalled());expect(calls).toEqual(['/api/v1/studies/study/records/pin/']);expect(revision).toBe('9');
});
it('registers a finished export once and displays its pending scan and review state',async()=>{
 let posts=0;vi.stubGlobal('fetch',vi.fn(async(url:string)=>{if(url.includes('/csrf/'))return new Response(JSON.stringify({csrfToken:'test'}));posts++;return new Response(JSON.stringify({evidence_id:'evidence'}),{status:201});}));
 const user=userEvent.setup();wrap(<SaveAsEvidence job={{id:'job',study:'study',kind:'course-spec',status:'succeeded',created_at:''} as ExportJob}/>);await user.click(screen.getByRole('button',{name:'Save as evidence'}));await screen.findByText('Saved as evidence — scanning and review required');expect(posts).toBe(1);expect(screen.queryByRole('button',{name:'Save as evidence'})).not.toBeInTheDocument();
});
it('shows assigned records and overdue owned actions with direct workspace links',async()=>{
 vi.stubGlobal('fetch',vi.fn(async(url:string)=>new Response(JSON.stringify(url.includes('/auth/me/')?{id:'me',username:'synthetic-author'}:url.includes('/actions/?mine=true')?[{id:'action',title:'Synthetic overdue action',workspace:'period',status:'open',deadline:'2020-01-01'}]:url==='/api/v1/courses/'?[{id:'course',title:'Synthetic assigned course',course_code:'SYN101',workspace:'period',study:null,payload:{course_info:{academic_year:'2026/2027',academic_program:'Synthetic program'}},review_state:'draft',created_by:'other-author',permissions:{write:true,approve:false},workflow_summary:{assigned_to:'me',assigned_to_name:'Synthetic author',reviewer:null,due_at:null,specification_state:'draft',complete_file_state:'draft'}}]:[]))));
 wrap(<Home/>);await screen.findAllByText('Synthetic overdue action');expect(await screen.findByText(/Synthetic assigned course/)).toBeInTheDocument();expect(screen.getByRole('heading',{name:'Overdue improvement actions'})).toBeInTheDocument();expect(screen.getByRole('link',{name:'Open course overview'})).toHaveAttribute('href','/records/courses?workspace=period&course_id=course');
});
