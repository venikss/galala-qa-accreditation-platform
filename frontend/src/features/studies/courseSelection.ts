import type {GenericRecord} from '../../shared/api/types';
export type CourseApprovalScope='specification'|'complete_file';
export function reviewedSourceFor(record:GenericRecord,resource:string,scope:CourseApprovalScope='specification'):{title:string;revision:number}|null{
 const source=record.reviewed_source as {title:string;revision:number;course_stages?:string[]}|null;
 const basic=source||(record.review_state==='reviewed'?{title:String(record.title),revision:Number(record.revision)}:null);
 if(resource!=='courses')return basic;
 const approved=record.approved_course_revisions as Partial<Record<CourseApprovalScope,number|null>>|undefined;
 const revision=approved?.[scope];
 if(revision)return {title:source?.title||String(record.title),revision};
 if(scope==='complete_file')return source?.course_stages?.includes('complete_file')?source:null;
 return basic;
}
