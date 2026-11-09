import {useEffect,useState} from 'react';
import {Link,useNavigate} from 'react-router-dom';
import {uiText,useLocale} from '../../i18n/ui';
import {api,errorText} from '../../shared/api/client';
import {CourseRecord} from '../../shared/api/types';
import {AsyncButton,Notice,Field,control} from '../../shared/ui/Elements';
import {courseFieldRoute} from '../../utils/courseFieldNavigation';
import {useCourseData} from '../../context/CourseDataContext';
export interface EligiblePerson {id:string;username:string;first_name?:string;last_name?:string;write:boolean;approve:boolean;}
interface Stage {state:string;comment:string;approved_course_revision?:number|null;}
interface Issue {code:string;field_path:string;message:string;severity:string;}
interface Workflow {revision:number;assignment_revision:number;assigned_to:string|null;reviewer:string|null;due_at:string|null;eligible_people:EligiblePerson[];can_assign?:boolean;stages:Record<string,Stage>;issues:Record<string,Issue[]>;comments:{id:string;section:string;text:string;resolved:boolean}[];}
const stages=[['specification','Specification review'],['complete_file','Complete-file review']] as const;

export default function CourseWorkflowPanel({course,onUpdated,initialExpanded=false}:{course:CourseRecord;onUpdated?:()=>void;initialExpanded?:boolean}){
 useLocale();const {remoteCourse,saveRemoteCourse,openRemoteCourse}=useCourseData();const navigate=useNavigate();const [expanded,setExpanded]=useState(initialExpanded);const [reviewExpanded,setReviewExpanded]=useState(false);const [toolsExpanded,setToolsExpanded]=useState(false);const [data,setData]=useState<Workflow|null>(null);const [error,setError]=useState('');const [comment,setComment]=useState('');const [author,setAuthor]=useState('');const [reviewer,setReviewer]=useState('');const [due,setDue]=useState('');const [section,setSection]=useState('course_info');const [sectionComment,setSectionComment]=useState('');
 function apply(value:Workflow){setData(value);setAuthor(value.assigned_to||'');setReviewer(value.reviewer||'');setDue(value.due_at?new Date(new Date(value.due_at).getTime()-new Date(value.due_at).getTimezoneOffset()*60000).toISOString().slice(0,16):'');}
 useEffect(()=>{if(!expanded)return;let active=true;void api<Workflow>(`/courses/${course.id}/workflow/`).then(value=>{if(active)apply(value);}).catch(e=>{if(active)setError(errorText(e));});return()=>{active=false;};},[expanded,course.id,course.revision]);
 useEffect(()=>{if(initialExpanded)setExpanded(true);},[initialExpanded]);
 useEffect(()=>{const show=(event:Event)=>{if((event as CustomEvent).detail?.course_id!==course.id)return;setExpanded(true);setToolsExpanded(true);if((event as CustomEvent).detail?.section==='reviews')setReviewExpanded(true);window.setTimeout(()=>{const reviews=(event as CustomEvent).detail?.section==='reviews';const target=document.getElementById(`${reviews?'course-review':'course-overview'}-${course.id}`);target?.scrollIntoView?.({behavior:window.matchMedia?.('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});if(reviews)target?.querySelector('summary')?.focus({preventScroll:true});else target?.focus({preventScroll:true});},0);};window.addEventListener('galala:course-overview',show);return()=>window.removeEventListener('galala:course-overview',show);},[course.id]);
 async function openField(path:string){setError('');try{if(remoteCourse?.id!==course.id)await openRemoteCourse(await api<CourseRecord>(`/courses/${course.id}/`));navigate(courseFieldRoute(path));}catch(e){setError(errorText(e));}}
 function nextAction(){if(!data)return null;const specification=data.stages.specification?.state||'draft';const complete=data.stages.complete_file?.state||'draft';if(complete==='approved')return {label:'Generate the approved course package',path:'exports',route:'/generate'};if(!course.permissions?.write&&!course.permissions?.approve)return {label:'View course file'};if(complete==='submitted'||specification==='submitted')return {label:course.permissions?.approve?'Review the submitted course stage':'Await independent stage review'};if(!course.permissions?.write)return {label:'Await submitted work for review'};const active=specification==='approved'?'complete_file':'specification';const issue=data.issues[active]?.[0];if(issue)return {label:'Resolve the next blocking course item',path:issue.field_path};return {label:active==='specification'?'Submit the specification for review':'Submit the complete file for review'};}
  async function act(route:string,body:unknown){setError('');try{if(remoteCourse?.id===course.id)await saveRemoteCourse();const fresh=await api<CourseRecord>(`/courses/${course.id}/`);await api<Workflow>(`/courses/${course.id}/${route}/`,{method:'POST',headers:{'If-Match':String(fresh.revision)},body:JSON.stringify(body)});apply(await api<Workflow>(`/courses/${course.id}/workflow/`));onUpdated?.();}catch(e){setError(errorText(e));throw e;}}

 const next=nextAction();
 return <div className="mt-3 space-y-3">
  {!initialExpanded&&<button type="button" className="platform-button secondary" aria-expanded={expanded} aria-controls={`course-overview-${course.id}`} onClick={()=>setExpanded(value=>!value)}>{uiText(expanded?'Close course overview':course.permissions?.write?'Assign author / course overview':'Course overview')}</button>}
  {expanded&&<section id={`course-overview-${course.id}`} className="course-workflow-section" tabIndex={-1}>
   {!initialExpanded&&<><h2>{uiText('Course overview')}</h2><p className="platform-help">{course.course_code} · {uiText('Revision ')}{course.revision}</p></>}
   {error&&<Notice kind="error">{uiText(error)}</Notice>}
   {!data&&!error&&<p>{uiText('Loading course workflow…')}</p>}
   {data&&<>
    <div className="course-next-action"><strong>{uiText('Next action')}: </strong>{next?.path?<button type="button" className="underline" onClick={()=>next.route?void(async()=>{try{if(remoteCourse?.id!==course.id)await openRemoteCourse(await api<CourseRecord>(`/courses/${course.id}/`));navigate(next.route!);}catch(e){setError(errorText(e));}})():void openField(next.path!)}>{uiText(next.label)}</button>:<span>{uiText(next?.label)}</span>}</div>
    <details className="course-workflow-disclosure" open={toolsExpanded||!initialExpanded} onToggle={event=>setToolsExpanded(event.currentTarget.open)}><summary>{uiText('Course overview')}</summary><div className="course-workflow-tools"><details className="platform-section-disclosure"><summary>{uiText('Assignments & deadlines')}</summary>
     {data.can_assign?<div className="platform-form">
      <Field label={uiText('Assigned author')}><select aria-label={uiText('Assigned author')} disabled={!data.can_assign} className={control} value={author} onChange={e=>setAuthor(e.target.value)}><option value="">{uiText('Unassigned')}</option>{data.eligible_people.filter(p=>p.write).map(person=><option key={person.id} value={person.id}>{person.first_name||person.username} {person.last_name}</option>)}</select></Field>
      <Field label={uiText('Independent reviewer')}><select disabled={!data.can_assign} className={control} value={reviewer} onChange={e=>setReviewer(e.target.value)}><option value="">{uiText('Unassigned')}</option>{data.eligible_people.filter(p=>p.approve&&p.id!==author).map(person=><option key={person.id} value={person.id}>{person.first_name||person.username} {person.last_name}</option>)}</select></Field>
      <Field label={uiText('Due date')}><input disabled={!data.can_assign} type="datetime-local" className={control} value={due} onChange={e=>setDue(e.target.value)}/></Field>
     </div>:<p>{uiText('Assigned author')}: {data.eligible_people.find(person=>person.id===data.assigned_to)?.username||uiText('Unassigned')} · {uiText('Independent reviewer')}: {data.eligible_people.find(person=>person.id===data.reviewer)?.username||uiText('Unassigned')} · {uiText('Due date')}: {data.due_at?new Date(data.due_at).toLocaleString():'—'}</p>}
     {data.can_assign&&<div className="platform-actions"><AsyncButton className="secondary" action={()=>act('assignment',{assigned_to:author||null,reviewer:reviewer||null,due_at:due?new Date(due).toISOString():null,assignment_revision:data.assignment_revision})}>{uiText('Save responsibility and deadline')}</AsyncButton></div>}
     <p className="platform-help">{uiText('Assignment records responsibility; it does not grant membership or change academic content approval.')}</p>
    </details>
    <details id={`course-review-${course.id}`} className="platform-section-disclosure" open={reviewExpanded} onToggle={event=>setReviewExpanded(event.currentTarget.open)}><summary>{uiText('Review course stages')}</summary>
     {course.permissions?.approve&&<Field label={uiText('Review feedback')}><textarea className={control} value={comment} onChange={e=>setComment(e.target.value)}/></Field>}
     {stages.map(([key,label])=><details key={key} className="platform-section-disclosure" open={data.stages[key]?.state==='submitted'||data.stages[key]?.state==='returned'}>
      <summary><span className="course-stage-summary"><strong>{uiText(label)} · {uiText(data.stages[key]?.state||'draft')}</strong></span></summary>
      {data.stages[key]?.approved_course_revision&&<p>{uiText('Approved revision')}: {data.stages[key].approved_course_revision}</p>}
      {data.stages[key]?.comment&&<p dir="auto">{data.stages[key].comment}</p>}
      <ul>{data.issues[key]?.map((issue,index)=><li key={`${issue.code}-${index}`}><Link className="underline" to={courseFieldRoute(issue.field_path)} onClick={event=>{event.preventDefault();void openField(issue.field_path);}}>{uiText(issue.message)}</Link></li>)}</ul>
      <div className="platform-actions">
       {course.permissions?.write&&data.stages[key]?.state!=='submitted'&&data.stages[key]?.state!=='approved'&&<AsyncButton disabled={!!data.issues[key]?.length} action={()=>act('stage-submit',{stage:key})}>{uiText('Submit stage for review')}</AsyncButton>}
       {course.permissions?.approve&&data.stages[key]?.state==='submitted'&&<><AsyncButton action={()=>act('stage-review',{stage:key,approved:true,comment})}>{uiText('Approve stage')}</AsyncButton><AsyncButton className="secondary" disabled={!comment.trim()} action={()=>act('stage-review',{stage:key,approved:false,comment})}>{uiText('Return stage for changes')}</AsyncButton></>}
      </div>
     </details>)}
    </details>
    <details className="platform-section-disclosure"><summary>{uiText('Section comments')}</summary>
     {(course.permissions?.write||course.permissions?.approve)&&<div className="platform-form">
      <Field label={uiText('Comment section')}><select className={control} value={section} onChange={event=>setSection(event.target.value)}>{['course_info','clos','schedule','assessments','blueprint_written','course_report','_supporting_evidence'].map(key=><option key={key} value={key}>{uiText(({course_info:'Course Information',clos:'CLOs',schedule:'Weekly Schedule',assessments:'Assessment Methods',blueprint_written:'Exam Blueprint',course_report:'Course Report',_supporting_evidence:'Supporting Documents'} as Record<string,string>)[key])}</option>)}</select></Field>
      <Field label={uiText('Section comment')}><textarea className={control} value={sectionComment} onChange={event=>setSectionComment(event.target.value)}/></Field>
      <AsyncButton disabled={!sectionComment.trim()} action={async()=>{await act('workflow-comment',{section,text:sectionComment});setSectionComment('');}}>{uiText('Add section comment')}</AsyncButton>
     </div>}
     {data.comments.length>0&&<ul>{data.comments.map(item=><li key={item.id}>{item.section}: {item.text} · {uiText(item.resolved?'Resolved':'Unresolved')}{(course.permissions?.write||course.permissions?.approve)&&<AsyncButton className="secondary" action={()=>act('workflow-comment',{id:item.id,resolved:!item.resolved})}>{uiText(item.resolved?'Reopen comment':'Mark resolved')}</AsyncButton>}</li>)}</ul>}
    </details></div></details>
   </>}
  </section>}
 </div>;
}
