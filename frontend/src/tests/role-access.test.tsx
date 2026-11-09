import { cleanup, render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { StudyContext } from '../features/studies/hooks';
import Standards from '../features/studies/Standards';
import Assignments from '../features/studies/Assignments';
import Reviews from '../features/reviews/Reviews';
import { Study } from '../shared/api/types';
import i18n from '../i18n';
const base: Study={id:'study',faculty:'faculty',program:'program',framework:'framework',academic_year:'2026',cycle:'2026',profile:'full',title:'Synthetic role study',status:'in_review',revision:1};
const catalog={standards:[{id:'S1',code:'1',titleEn:'Assigned standard',titleAr:'معيار',indicators:[{id:'I1',code:'1.1',titleEn:'Assigned indicator',titleAr:'مؤشر',requirements:[]}]},{id:'S2',code:'2',titleEn:'Other standard',titleAr:'معيار آخر',indicators:[{id:'I2',code:'2.1',titleEn:'Other indicator',titleAr:'مؤشر آخر',requirements:[]}]}]};
function mount(view:React.ReactNode,permissions:Study['permissions'],indicator='I1'){
 const client=new QueryClient({defaultOptions:{queries:{retry:false}}});
 return render(<QueryClientProvider client={client}><StudyContext.Provider value={{...base,permissions}}><MemoryRouter initialEntries={[`/studies/study/indicators/${indicator}`]}><Routes><Route path="/studies/:studyId/indicators/:indicatorId" element={view}/></Routes></MemoryRouter></StudyContext.Provider></QueryClientProvider>);
}
beforeEach(async()=>{await i18n.changeLanguage('en');vi.stubGlobal('fetch',vi.fn(async(url:string)=>new Response(JSON.stringify(url.includes('/frameworks/')?{catalog}:[]))));});
afterEach(()=>{cleanup();vi.unstubAllGlobals();});
it('allows an owner to edit their standard while leaving another standard read-only',async()=>{
 const permissions={write:true,approve:false,editable_standard_ids:['S1']};
 const view=mount(<Standards/>,permissions);expect(await screen.findByLabelText('Narrative')).toBeEnabled();expect(screen.getByRole('button',{name:'Save evaluation'})).toBeInTheDocument();view.unmount();
 mount(<Standards/>,permissions,'I2');expect(await screen.findByLabelText('Narrative')).toBeDisabled();expect(screen.getByText('This standard is read-only for your account.')).toBeInTheDocument();expect(screen.queryByRole('button',{name:'Save evaluation'})).not.toBeInTheDocument();
});
it('requires an explicit standard grant even for a general Author writer',async()=>{
 mount(<Standards/>,{write:true,approve:false});expect(await screen.findByLabelText('Narrative')).toBeDisabled();expect(screen.queryByRole('button',{name:'Save evaluation'})).not.toBeInTheDocument();
});
it('gives a reviewer decisions and feedback without author submit or amendment',async()=>{
 mount(<Reviews/>,{write:false,approve:true,editable_standard_ids:[]});expect(await screen.findByRole('button',{name:'Approve & freeze revision'})).toBeInTheDocument();expect(screen.getByRole('button',{name:'Record feedback'})).toBeInTheDocument();expect(screen.queryByRole('button',{name:'Submit for review'})).not.toBeInTheDocument();expect(screen.queryByRole('button',{name:'Start amendment'})).not.toBeInTheDocument();
});
it('gives a viewer read access without authoring or review decisions',async()=>{
 mount(<Reviews/>,{write:false,approve:false,editable_standard_ids:[]});expect(await screen.findByRole('button',{name:'Show approved snapshots'})).toBeInTheDocument();expect(screen.queryByRole('button',{name:'Approve & freeze revision'})).not.toBeInTheDocument();expect(screen.queryByRole('button',{name:'Submit for review'})).not.toBeInTheDocument();expect(screen.queryByRole('button',{name:'Record feedback'})).not.toBeInTheDocument();
});
it('reserves assignment controls for a scope administrator',async()=>{
 const view=mount(<Assignments/>,{write:true,approve:true,manage_assignments:false});expect(await screen.findByRole('heading',{name:'Assignments & deadlines'})).toBeInTheDocument();expect(screen.queryByRole('button',{name:'Add Assignments & deadlines'})).not.toBeInTheDocument();view.unmount();
 mount(<Assignments/>,{write:true,approve:true,manage_assignments:true});expect(await screen.findByRole('button',{name:'Add Assignments & deadlines'})).toBeInTheDocument();
});
