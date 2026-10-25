import {cleanup,fireEvent,screen,waitFor,within} from '@testing-library/react';
import {afterEach,beforeEach,expect,it,vi} from 'vitest';
import CourseOfficialSources,{sourceUpdateImpact} from '../components/CourseOfficialSources';
import {readState,remote,result,show,validCourse} from './course-audit/helpers';
import i18n from '../i18n';

beforeEach(async()=>{localStorage.clear();sessionStorage.clear();await i18n.changeLanguage('en');});
afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals();});

it('compares official values and mapping impact without mutating until explicit confirmation',async()=>{
 const original=validCourse();original.sources={program_revision:'old-program'};
 const program={id:'new-program',record_id:'program',revision:2,title:'New reviewed program',period:'2026/2027',payload:{plos:[{code:'A1',text:'Changed official wording'}]}};
 vi.stubGlobal('fetch',vi.fn(async(url:string)=>url.includes('/course-sources/')?result({catalogs:[{id:'catalog',title:'New catalog',period:'2026/2027',revision:2,payload:{courses:[{code:'SYN101',title:'New official course title'}]}}],programs:[program],policies:[]}):url.includes('/csrf/')?result({csrfToken:'test'}):result(remote('course-a',original))));
 show(<CourseOfficialSources/>,{course:remote('course-a',original)});
 await screen.findByRole('option',{name:'New reviewed program — 2026/2027 (Revision 2)'});
 fireEvent.change(screen.getByLabelText('Reviewed catalog edition'),{target:{value:'catalog'}});
 fireEvent.change(screen.getByLabelText('Official course'),{target:{value:'SYN101'}});
 fireEvent.change(screen.getByLabelText('Reviewed program specification'),{target:{value:'new-program'}});
 fireEvent.click(screen.getByRole('button',{name:'Compare and apply sources'}));
 const preview=screen.getByRole('region',{name:'Source update comparison'});
 expect(within(preview).getByText('Synthetic course')).toBeInTheDocument();
 expect(within(preview).getByText('New official course title')).toBeInTheDocument();
 expect(within(preview).getByText('C1 → A1')).toBeInTheDocument();
 expect(readState().sources?.program_revision).toBe('old-program');
 expect(readState().course_info.course_name).toBe('Synthetic course');
 fireEvent.click(within(preview).getByRole('button',{name:'Confirm reviewed source update'}));
 await waitFor(()=>expect(readState().sources?.program_revision).toBe('new-program'));
 expect(readState().course_info.course_name).toBe('New official course title');
 expect(readState().clos[0].po_text).toBe('Synthetic approved outcome');
});

it('compares wording as well as codes and leaves matching multiple mappings unchanged',()=>{
 const state=validCourse();state.clos[0].plo_links=[{code:'P1',text:'Same wording'},{code:'P2',text:'Original wording'}];
 const impact=sourceUpdateImpact(state,{id:'p',record_id:'p',revision:2,title:'Program',period:'2026/2027',payload:{plos:[{code:'P1',text:'Same wording'},{code:'P2',text:'Revised wording'}]}});
 expect(impact.affected).toEqual(['C1 → P2']);
 expect(state.clos[0].plo_links[1].text).toBe('Original wording');
});

it('flags a mapping pinned to the previous edition even when its wording is unchanged',()=>{
 const state=validCourse();state.clos[0].plo_links=[{code:'P1',text:'Same wording',source_revision:'previous-edition'}];
 expect(sourceUpdateImpact(state,{id:'new-edition',record_id:'p',revision:2,title:'Program',period:'2026/2027',payload:{plos:[{code:'P1',text:'Same wording'}]}}).affected).toEqual(['C1 → P1']);
});
