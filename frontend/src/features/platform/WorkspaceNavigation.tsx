import { Link, NavLink, useLocation } from 'react-router-dom';
import { uiText, useLocale } from '../../i18n/ui';
import { Study } from '../../shared/api/types';
import { Badge } from '../../shared/ui/Elements';

const studyStages = [
  ['preparation', 'Prepare'],
  ['standards', 'Evaluate'],
  ['self-study', 'Write'],
  ['reviews', 'Review'],
  ['publishing', 'Publish'],
] as const;

const studyRecords = [
  ['courses', 'Course files'],
  ['evidence', 'Evidence'],
  ['academic-data', 'Academic data'],
  ['metrics', 'Metrics & surveys'],
  ['improvement', 'Improvement'],
] as const;

function NavigationMenu({ title, active, children }: { title: string; active: boolean; children: React.ReactNode }) {
  return (
    <details className={`workspace-nav-menu${active ? ' active' : ''}`}
      onClick={event => {
        if (event.target instanceof Element && event.target.closest('a')) event.currentTarget.open = false;
      }}
      onKeyDown={event => {
        if (event.key === 'Escape' && event.currentTarget.open) {
          event.currentTarget.open = false;
          event.currentTarget.querySelector('summary')?.focus();
          event.preventDefault();
        }
      }}>
      <summary>{uiText(title)}</summary>
      <div className="workspace-nav-menu-links">{children}</div>
    </details>
  );
}

export function StudyNavigation({ study }: { study: Study }) {
  useLocale();
  const location = useLocation();
  const base = `/studies/${study.id}`;
  const section = location.pathname.slice(base.length + 1).split('/')[0];

  return (
    <section className="workspace-navigation" aria-label={uiText('Study workspace')}>
      <div className="workspace-context">
        <div className="workspace-context-summary">
          <span className="workspace-context-label">{uiText('Study workspace')}</span>
          <strong>{study.title}</strong>
          <span className="workspace-context-meta">{study.academic_year} · {study.cycle}</span>
        </div>
        <Badge>{uiText(study.status)} · {uiText('Revision ')}{study.revision}</Badge>
      </div>
      <nav className="workspace-stage-nav" aria-label={uiText('Study stages')}>
        {studyStages.map(([path, title], index) => {
          const active = section === path || (path === 'standards' && section === 'indicators');
          return <Link key={path} to={`${base}/${path}`} className={`workspace-stage-link${active ? ' active' : ''}`} aria-current={active ? 'page' : undefined}>
            <span className="workspace-stage-number" aria-hidden="true">{index + 1}</span>{uiText(title)}
          </Link>;
        })}
      </nav>
      <nav className="workspace-support-nav" aria-label={uiText('Study supporting tools')}>
        <NavigationMenu title="Study records" active={studyRecords.some(([path]) => section === path)}>
          {studyRecords.map(([path, title]) => <NavLink key={path} to={`${base}/${path}`}>{uiText(title)}</NavLink>)}
        </NavigationMenu>
        <NavLink to={base} end>{uiText('Study details & team')}</NavLink>
        <Link to="/studies">{uiText('All studies')}</Link>
      </nav>
    </section>
  );
}

export function RecordNavigation({ workspace, returnStudy }: { workspace: string; returnStudy: string | null }) {
  useLocale();
  const { pathname } = useLocation();
  const section = pathname.split('/')[2];
  const destination = (path: string) => `/records/${path}?workspace=${workspace}${returnStudy ? `&study=${returnStudy}` : ''}`;

  return (
    <nav className="workspace-stage-nav workspace-record-nav" aria-label={uiText('Academic record tools')}>
      {[
        ['courses', 'Course files'],
        ['evidence', 'Evidence library'],
        ['academic-data', 'Academic data'],
      ].map(([path, title]) => <NavLink className="workspace-stage-link" key={path} to={destination(path)}>{uiText(title)}</NavLink>)}
      <NavigationMenu title="Metrics & improvement" active={['metrics', 'improvement'].includes(section)}>
        <NavLink to={destination('metrics')}>{uiText('Metrics & surveys')}</NavLink>
        <NavLink to={destination('improvement')}>{uiText('Improvement')}</NavLink>
      </NavigationMenu>
      <NavigationMenu title="Reviews & downloads" active={['reviews', 'exports'].includes(section)}>
        <NavLink to={destination('reviews')}>{uiText('Record reviews')}</NavLink>
        <NavLink to={destination('exports')}>{uiText('Record exports')}</NavLink>
      </NavigationMenu>
    </nav>
  );
}
