import { uiText, useLocale } from '../../i18n/ui';
import { FormEvent, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { errorText, post } from '../../shared/api/client';
import { GenericRecord, ResponseRecord } from '../../shared/api/types';
import { Card, Empty, Notice } from '../../shared/ui/Elements';
import { useStudy, useStudyResource } from '../studies/hooks';

export default function RequirementWaivers() {useLocale();
  const study = useStudy();
  const responses = useStudyResource<ResponseRecord>('responses');
  const decisions = useStudyResource<GenericRecord>('waivers');
  const query = useQueryClient();
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const proposed = (responses.data ?? []).flatMap(response =>
    Object.entries(response.requirement_answers ?? {}).filter(([, answer]) => answer.not_applicable)
      .map(([requirement, answer]) => ({ indicator: response.indicator_id, requirement, reason: answer.reason ?? '' })));

  async function decide(event: FormEvent, item: typeof proposed[number], approved: boolean) {
    event.preventDefault(); setError(''); setBusy(item.requirement);
    try {
      await post('/waivers/', { study: study.id, indicator_id: item.indicator, requirement_id: item.requirement, reason: item.reason, approved });
      await Promise.all(['waivers', 'readiness', 'study'].map(resource => query.invalidateQueries({queryKey: [resource, study.id]})));
    } catch (error) { setError(errorText(error)); }
    finally { setBusy(''); }
  }

  return <Card><h2>{uiText("Requirement applicability decisions")}</h2>
    <p className="platform-help">{uiText("An author may propose that evidence does not apply. An independent reviewer must accept that exact justification before it satisfies readiness. Changing the justification requires a new decision.")}</p>
    {error && <Notice kind="error">{uiText(error)}</Notice>}
    {!proposed.length ? <Empty>{uiText("No requirement exclusions proposed.")}</Empty> : <ul className="platform-list">{proposed.map(item => {
      const latest = decisions.data?.filter(value => value.indicator_id === item.indicator && value.requirement_id === item.requirement)
        .sort((a,b) => String(b.created_at).localeCompare(String(a.created_at)))[0];
      return <li key={item.requirement} style={{display:'block'}}><strong>{item.indicator} / {item.requirement}</strong><p dir="auto">{item.reason}</p>
        <p>{latest && latest.reason === item.reason ? latest.approved ? uiText("Reviewer accepted") : uiText("Reviewer rejected") : uiText("Awaiting independent decision")}</p>
        {study.permissions?.approve && <div className="platform-actions"><button className="platform-button" disabled={Boolean(busy)} onClick={event => decide(event,item,true)}>{uiText("Accept justification")}</button><button className="platform-button secondary" disabled={Boolean(busy)} onClick={event => decide(event,item,false)}>{uiText("Reject justification")}</button></div>}
      </li>;
    })}</ul>}
  </Card>;
}
