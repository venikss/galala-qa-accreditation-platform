import type {Examination,FullCourseData} from '../types/course';
/** Structured intake is a proposal only; the caller must show it before adding a draft. */
export function parseExaminationImport(raw:string,state:FullCourseData):Examination {
 if(new TextEncoder().encode(raw).length>2*1024*1024)throw new Error('Blueprint import exceeds the 2 MB limit.');
 const item:unknown=JSON.parse(raw);
 if(!item||typeof item!=='object'||Array.isArray(item))throw new Error('Invalid examination blueprint structure.');
 const record=item as Record<string,unknown>;
 if(!Array.isArray(record.questions)||!record.questions.length||record.questions.length>1000)throw new Error('A structured blueprint requires between 1 and 1000 questions.');
 const text=(value:unknown)=>typeof value==='string'||typeof value==='number'?String(value):'';
 const questions=record.questions.map((value:unknown)=>{
   if(!value||typeof value!=='object'||Array.isArray(value))throw new Error('Invalid examination question.');
   const question=value as Record<string,unknown>;
   if(!['identifier','marks','format','cognitive_level'].every((key)=>typeof question[key]==='string'||typeof question[key]==='number'))throw new Error('Each imported question requires an identifier, marks, format and cognitive level.');
   return {id:crypto.randomUUID(),identifier:text(question.identifier),marks:text(question.marks),format:text(question.format),cognitive_level:text(question.cognitive_level),topic_id:state.schedule.some((topic)=>topic.id===question.topic_id&&topic.topic.trim())?text(question.topic_id):'',clo_ids:Array.isArray(question.clo_ids)?question.clo_ids.filter((id):id is string=>typeof id==='string'&&state.clos.some((clo)=>clo.id===id&&clo.clo_code.trim()&&clo.clo_text.trim())):[]};
 });
 return {id:crypto.randomUUID(),title:text(record.title),date:text(record.date),duration_minutes:text(record.duration_minutes),policy_reference:text(record.policy_reference),assessment_key:state.assessments.some((activity)=>activity.key===record.assessment_key&&!activity.archived)?text(record.assessment_key):'',questions,evidence:[]};
}
