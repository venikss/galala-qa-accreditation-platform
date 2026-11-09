import { MouseEvent } from 'react';
import { uiText, useLocale } from '../i18n/ui';

/** Disclosure controls affect presentation only; every topic stays mounted. */
export default function CourseTopicControls() {
  useLocale();
  function setExpanded(event: MouseEvent<HTMLButtonElement>, open: boolean) {
    event.currentTarget.closest('.course-page')?.querySelectorAll<HTMLDetailsElement>('.course-topic-section')
      .forEach(section => { section.open = open; });
  }
  return <div className="course-topic-tools flex flex-wrap items-center justify-end gap-2">
    <button type="button" className="platform-button secondary" onClick={event => setExpanded(event, true)}>{uiText('Expand all topics')}</button>
    <button type="button" className="platform-button secondary" onClick={event => setExpanded(event, false)}>{uiText('Collapse all topics')}</button>
  </div>;
}
