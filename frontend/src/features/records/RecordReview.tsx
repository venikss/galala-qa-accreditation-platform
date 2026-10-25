import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { uiText, useLocale } from '../../i18n/ui';
import { api } from '../../shared/api/client';
import { AsyncButton, Badge } from '../../shared/ui/Elements';
import { useStudy } from '../studies/hooks';

interface Reviewable {permissions?:{write:boolean;approve:boolean};id:string;revision?:number;submitted_revision?:number|null;approved_revision?:number|null;review_state?:string;review_feedback?:string;}
export default function RecordReview({record,resource}:{record:Reviewable;resource:string}) {
  useLocale();const scope=useStudy();const qc=useQueryClient();const[comment,setComment]=useState('');
  if(!scope.workspace)return null;
  const permissions=record.permissions||scope.permissions;
  const state=record.approved_revision===record.revision?'reviewed':record.submitted_revision===record.revision?'in_review':'draft';
  async function transition(action:string) {
    await api(`/${resource}/${record.id}/${action}/`,{method:'POST',headers:{'If-Match':String(record.revision)},body:JSON.stringify({comment})});
    await qc.invalidateQueries({queryKey:[resource,scope.id]});
    await qc.invalidateQueries({queryKey:['record-review-queue']});
    await qc.invalidateQueries({queryKey:['my-record-work']});
    await qc.invalidateQueries({queryKey:['my-review-work']});
  }
  return <div className="platform-actions" style={{marginTop:8}}><Badge>{uiText(state)}</Badge>
    {permissions?.write&&state==='draft'&&<AsyncButton className="secondary" action={()=>transition('submit-record')}>{uiText('Submit record for review')}</AsyncButton>}
    {permissions?.approve&&state==='in_review'&&<AsyncButton className="secondary" action={()=>transition('review-record')}>{uiText('Review & approve record')}</AsyncButton>}{permissions?.approve&&state==='in_review'&&<><input aria-label={uiText('Required changes')} className="platform-control" style={{maxWidth:280}} value={comment} onChange={e=>setComment(e.target.value)} placeholder={uiText('Explain the changes required…')}/><AsyncButton className="secondary" disabled={!comment.trim()} action={()=>transition('return-record')}>{uiText('Return for changes')}</AsyncButton></>}{record.review_feedback&&<p className="platform-help" dir="auto">{record.review_feedback}</p>}
  </div>;
}
