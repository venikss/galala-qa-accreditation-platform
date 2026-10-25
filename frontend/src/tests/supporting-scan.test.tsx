import { cleanup, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, it, expect, vi } from 'vitest';
import { CourseDataProvider, useCourseData } from '../context/CourseDataContext';
import { SupportingDocumentsProvider, useSupportingDocuments } from '../context/SupportingDocumentsContext';
import { createDefaultState } from '../types/course';
const payload=createDefaultState();payload._supporting_evidence={curriculum_vitae:[{evidence_id:'asset',version_id:'version',name:'cv.txt',mime:'text/plain'}]};
function Files(){const files=useSupportingDocuments();return <><p>{Object.values(files.uploads).reduce((count,items)=>count+(items?.length||0),0)} files loaded</p><p>{files.error}</p></>;}
function Harness(){const course=useCourseData();return <><button onClick={()=>course.openRemoteCourse({id:'course',study:'study',course_code:'SYN',title:'Synthetic course',revision:1,payload:payload as unknown as Record<string,unknown>})}>Open</button><SupportingDocumentsProvider><Files/></SupportingDocumentsProvider></>;}
afterEach(()=>{cleanup();vi.unstubAllGlobals();localStorage.clear();sessionStorage.clear();});
it('reloads an attachment when its pending scan becomes accepted',async()=>{
  let requests=0;
  vi.stubGlobal('fetch',vi.fn(async(url:string)=>{
    if(url.includes('/download/'))return new Response('accepted file');
    if(url==='/api/v1/evidence/asset/'){requests++;return new Response(JSON.stringify({id:'asset',versions:[{id:'version',scan_status:requests===1?'pending':'accepted'}]}));}
    throw new Error(`Unexpected request ${url}`);
  }));
  const user=userEvent.setup();render(<CourseDataProvider><Harness/></CourseDataProvider>);await user.click(screen.getByText('Open'));
  await waitFor(()=>expect(screen.getByText(/waiting for the evidence scanner/)).toBeInTheDocument());
  await waitFor(()=>expect(screen.getByText('1 files loaded')).toBeInTheDocument(),{timeout:5000});
  expect(requests).toBe(2);
});
