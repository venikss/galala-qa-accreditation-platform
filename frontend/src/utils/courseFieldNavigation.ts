const fieldAliases:Record<string,string>={"course-info":"course_info","course-report":"course_report",assessment:"assessments","course-matrix":"course_matrix","teaching-matrix":"teaching_matrix","assessment-matrix":"assessment_matrix",blueprint:"blueprint_written"};
export function canonicalCourseFieldPath(fieldPath:string){
 const [head,...rest]=fieldPath.split(".");
 const canonical=fieldAliases[head]||head;
 if(["teaching-matrix","assessment-matrix","blueprint"].includes(head)&&/^\d+$/.test(rest[0]||"")&&/^\d+$/.test(rest[1]||""))rest.splice(1,0,"rows");
 return [canonical,...rest].join(".");
}
/** Stable field routes shared by milestone validation and editor navigation. */
export function courseFieldRoute(fieldPath:string, fallback='/course-info'){
 fieldPath=canonicalCourseFieldPath(fieldPath);
 const section=fieldPath.split('.')[0];
 const routes:Record<string,string>={course_info:'/course-info',sources:'/course-info',policy:'/course-info',clos:'/clos',schedule:'/schedule',timetable:'/schedule',assessments:'/assessment',resources:'/resources',course_matrix:'/course-matrix',teaching_matrix:'/teaching-matrix',teaching_topics:'/teaching-matrix',assessment_matrix:'/assessment-matrix',assessment_topics:'/assessment-matrix',blueprint_written:'/blueprint',examinations:'/blueprint',course_report:'/course-report',_supporting_evidence:'/supporting-documents',_evidence_na:'/supporting-documents'};
 return `${routes[section]||fallback}#${encodeURIComponent(fieldPath)}`;
}
export function focusCourseField(fieldPath:string):HTMLElement|null{
 const candidates=Array.from(document.querySelectorAll<HTMLElement>('[data-course-path]'));
 let path=canonicalCourseFieldPath(fieldPath);
 while(path){
  const target=candidates.find(element=>element.dataset.coursePath===path)||document.getElementById(`course-field-${path}`);
  if(target){
   target.scrollIntoView?.({block:'center',behavior:'smooth'});
   const focusable=target.matches('input,textarea,select,button,a[href]')?target:target.querySelector<HTMLElement>('input:not([disabled]),textarea:not([disabled]),select:not([disabled]),button:not([disabled]),a[href]');
   if(focusable)focusable.focus();else{target.tabIndex=-1;target.focus();}
   return target;
  }
  const dot=path.lastIndexOf('.');if(dot<0)break;path=path.slice(0,dot);
 }
 return null;
}
