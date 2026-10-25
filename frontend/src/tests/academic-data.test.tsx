import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { afterEach, it, expect, vi } from 'vitest';
import { StudyContext } from '../features/studies/hooks';
import AcademicData from '../features/academic-data/AcademicData';
import { Study } from '../shared/api/types';
const study:Study={id:'study',workspace:'study',faculty:'faculty',program:null,framework:'framework',academic_year:'2026',cycle:'synthetic',profile:'full',title:'Synthetic study',status:'draft',revision:1,permissions:{write:true,approve:false}};
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
it('creates a structured profile draft with its period and source',async()=>{
  let saved:Record<string,unknown>|undefined;
  vi.stubGlobal('fetch',vi.fn(async(url:string,init?:RequestInit)=>{
    if(url.includes('/csrf/'))return new Response(JSON.stringify({csrfToken:'csrf-test'}));
    if(init?.method==='POST'){saved=JSON.parse(String(init.body));return new Response(JSON.stringify({...saved,id:'dataset',revision:1}),{status:201});}
    if(url.includes('/academic-summary/'))return new Response(JSON.stringify({results:[],unmapped_plos:[],stale_course_datasets:[],invalid_source_datasets:[],unapproved_dataset_count:0}));
    return new Response('[]');
  }));
  const query=new QueryClient({defaultOptions:{queries:{retry:false}}});
  render(<QueryClientProvider client={query}><StudyContext.Provider value={study}><AcademicData/></StudyContext.Provider></QueryClientProvider>);
  const user=userEvent.setup();await user.click(screen.getByText('Add record'));
  await user.type(screen.getByLabelText('Record code'),'PROFILE');await user.type(screen.getByLabelText('Title'),'Synthetic profile');await user.type(screen.getByLabelText('Reporting period'),'2026');await user.type(screen.getByLabelText('Mission'),'Synthetic mission');await user.type(screen.getByLabelText('Source and collection / calculation method'),'Reviewed synthetic source');await user.click(screen.getByText('Save draft for review'));
  await waitFor(()=>expect(saved).toMatchObject({workspace:'study',kind:'profile',period:'2026',payload:{mission:'Synthetic mission',source:'Reviewed synthetic source',evidence_versions:[]}}));
  expect(saved).not.toHaveProperty('approved_revision');
});
