import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { api } from '../../shared/api/client';
import { ExportJob } from '../../shared/api/types';
import { AsyncButton, Badge } from '../../shared/ui/Elements';
import { uiText, useLocale } from '../../i18n/ui';
import {useStudy} from '../studies/hooks';
export default function SaveAsEvidence({job}:{job:ExportJob}){
  useLocale();const scope=useStudy();const qc=useQueryClient();const [saved,setSaved]=useState(false);
  if(job.status!=='succeeded'||job.kind==='study-backup')return null;
  if(job.evidence_id||saved)return <Badge>{uiText('Saved as evidence — scanning and review required')}</Badge>;
  if(!scope.permissions?.write)return null;
  return <AsyncButton className="secondary" action={async()=>{await api(`/exports/${job.id}/evidence/`,{method:'POST',body:'{}'});setSaved(true);await qc.invalidateQueries({queryKey:['evidence']});await qc.invalidateQueries({queryKey:['exports']});await qc.invalidateQueries({queryKey:['record-exports']});window.dispatchEvent(new Event('galala:changed'));}}>{uiText('Save as evidence')}</AsyncButton>;
}
