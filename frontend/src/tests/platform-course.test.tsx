import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { CourseDataProvider, useCourseData } from '../context/CourseDataContext';
import { createDefaultState } from '../types/course';
import { STORAGE_KEY } from '../utils/constants';
const course={id:'remote-course',study:'study-a',title:'Algorithms',course_code:'CS301',revision:7,payload:createDefaultState() as unknown as Record<string,unknown>};
function Harness(){const c=useCourseData();return <><button onClick={()=>c.openRemoteCourse(course)}>Open remote</button><button onClick={()=>c.updateValue(['course_info','course_name'],'Revised algorithms')}>Edit course</button><button onClick={()=>void c.saveRemoteCourse().catch(()=>{})}>Save remote</button><p>{c.state.course_info.course_name}</p><p>{c.saveStatus}</p>{c.saveError&&<div role="alert">{c.saveError}</div>}</>;}
beforeEach(()=>{localStorage.clear();sessionStorage.clear();});afterEach(()=>{cleanup();vi.unstubAllGlobals();});
describe('Persistent course bridge',()=>{
  it('saves the selected course with its revision and leaves the legacy browser draft intact',async()=>{
    const local=createDefaultState();local.course_info.course_name='Existing browser draft';const raw=JSON.stringify(local);localStorage.setItem(STORAGE_KEY,raw);
    const fetchMock=vi.fn(async(url:string,init?:RequestInit)=>url.includes('/csrf/')?new Response(JSON.stringify({csrfToken:'csrf'})):new Response(JSON.stringify({...course,revision:8,payload:JSON.parse(String(init?.body)).payload})));
    vi.stubGlobal('fetch',fetchMock);const user=userEvent.setup();render(<CourseDataProvider><Harness/></CourseDataProvider>);
    await user.click(screen.getByText('Open remote'));await user.click(screen.getByText('Edit course'));await user.click(screen.getByText('Save remote'));
    await waitFor(()=>expect(screen.getByText('Saved revision 8')).toBeInTheDocument());const call=fetchMock.mock.calls.find(([url])=>url.includes('/courses/'));expect(call?.[0]).toBe('/api/v1/courses/remote-course/');expect(new Headers(call?.[1]?.headers).get('If-Match')).toBe('7');expect(localStorage.getItem(STORAGE_KEY)).toBe(raw);
  });
  it('keeps unsaved course text visible when the server rejects a stale revision',async()=>{
    vi.stubGlobal('fetch',vi.fn(async(url:string)=>url.includes('/csrf/')?new Response(JSON.stringify({csrfToken:'csrf'})):new Response(JSON.stringify({detail:'Revision mismatch'}),{status:409})));
    const user=userEvent.setup();render(<CourseDataProvider><Harness/></CourseDataProvider>);await user.click(screen.getByText('Open remote'));await user.click(screen.getByText('Edit course'));await user.click(screen.getByText('Save remote'));
    await waitFor(()=>expect(screen.getByRole('alert')).toHaveTextContent('Reload before saving'));expect(screen.getByText('Revised algorithms')).toBeInTheDocument();expect(screen.getByText('Save failed — changes remain in this tab')).toBeInTheDocument();
  });
});
