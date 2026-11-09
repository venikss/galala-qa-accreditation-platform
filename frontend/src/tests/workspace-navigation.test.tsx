import { cleanup, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, useLocation } from 'react-router-dom';
import { afterEach, beforeEach, expect, it } from 'vitest';
import { RecordNavigation, StudyNavigation } from '../features/platform/WorkspaceNavigation';
import { Study } from '../shared/api/types';
import i18n from '../i18n';

const study: Study = {
  id: 'study-one', title: 'Faculty annual study', faculty: 'faculty-one', program: null,
  academic_year: '2026/2027', cycle: 'renewal', framework: 'framework-one', profile: 'full',
  status: 'approved', revision: 9, permissions: { write: false, approve: false },
};

function Location() {
  const location = useLocation();
  return <output aria-label="Current route">{location.pathname}{location.search}</output>;
}

function open(view: React.ReactNode, route: string) {
  return render(<MemoryRouter initialEntries={[route]}>{view}<Location /></MemoryRouter>);
}

beforeEach(async () => { await i18n.changeLanguage('en'); });
afterEach(cleanup);

it('keeps all study stages navigable for an approved read-only study and orients an indicator within Evaluate', async () => {
  const user = userEvent.setup();
  open(<StudyNavigation study={study} />, '/studies/study-one/indicators/IND-02');
  const stages = screen.getByRole('navigation', { name: 'Study stages' });
  expect(within(stages).getByRole('link', { name: 'Evaluate' })).toHaveAttribute('aria-current', 'page');
  expect(screen.getByText('Faculty annual study')).toBeVisible();
  expect(screen.getByText('2026/2027 · renewal')).toBeVisible();
  expect(screen.getByText(/approved.*Revision 9/i)).toBeVisible();

  for (const [label, path] of [
    ['Prepare', 'preparation'], ['Evaluate', 'standards'], ['Write', 'self-study'],
    ['Review', 'reviews'], ['Publish', 'publishing'],
  ]) {
    await user.click(within(stages).getByRole('link', { name: label }));
    expect(screen.getByRole('status', { name: 'Current route' })).toHaveTextContent(`/studies/study-one/${path}`);
    expect(within(stages).getByRole('link', { name: label })).toHaveAttribute('aria-current', 'page');
  }
});

it('retains every study record destination and team details through the supporting navigation', async () => {
  const user = userEvent.setup();
  open(<StudyNavigation study={study} />, '/studies/study-one/preparation');
  for (const [label, path] of [
    ['Course files', 'courses'], ['Evidence', 'evidence'], ['Academic data', 'academic-data'],
    ['Metrics & surveys', 'metrics'], ['Improvement', 'improvement'],
  ]) {
    await user.click(screen.getByText('Study records', { selector: 'summary' }));
    const link = screen.getByRole('link', { name: label });
    expect(link).toBeVisible();
    await user.click(link);
    expect(screen.getByRole('status', { name: 'Current route' })).toHaveTextContent(`/studies/study-one/${path}`);
    expect(screen.getByText('Study records', { selector: 'summary' }).closest('details')).not.toHaveAttribute('open');
  }
  await user.click(screen.getByRole('link', { name: 'Study details & team' }));
  expect(screen.getByRole('status', { name: 'Current route' })).toHaveTextContent('/studies/study-one');
  await user.click(screen.getByRole('link', { name: 'All studies' }));
  expect(screen.getByRole('status', { name: 'Current route' }).textContent).toBe('/studies');
});

it('preserves reporting-period and return-study context when moving between all record tools', async () => {
  const user = userEvent.setup();
  open(<RecordNavigation workspace="period-one" returnStudy="study-one" />, '/records/courses?workspace=period-one&study=study-one');
  for (const [label, path, menu] of [
    ['Course files', 'courses', ''], ['Evidence library', 'evidence', ''], ['Academic data', 'academic-data', ''],
    ['Metrics & surveys', 'metrics', 'Metrics & improvement'], ['Improvement', 'improvement', 'Metrics & improvement'],
    ['Record reviews', 'reviews', 'Reviews & downloads'], ['Record exports', 'exports', 'Reviews & downloads'],
  ]) {
    if (menu) await user.click(screen.getByText(menu, { selector: 'summary' }));
    await user.click(screen.getByRole('link', { name: label }));
    expect(screen.getByRole('status', { name: 'Current route' }).textContent)
      .toBe(`/records/${path}?workspace=period-one&study=study-one`);
  }
});

it('lets keyboard users dismiss a supporting menu and return focus without navigating', async () => {
  const user = userEvent.setup();
  open(<RecordNavigation workspace="period-one" returnStudy={null} />, '/records/reviews?workspace=period-one');
  const summary = screen.getByText('Reviews & downloads', { selector: 'summary' });
  await user.click(summary);
  const exportsLink = screen.getByRole('link', { name: 'Record exports' });
  exportsLink.focus();
  await user.keyboard('{Escape}');
  expect(summary.closest('details')).not.toHaveAttribute('open');
  expect(summary).toHaveFocus();
  expect(screen.getByRole('status', { name: 'Current route' }).textContent).toBe('/records/reviews?workspace=period-one');
  await user.click(summary);
  await user.click(screen.getByRole('link', { name: 'Record exports' }));
  expect(screen.getByRole('status', { name: 'Current route' }).textContent).toBe('/records/exports?workspace=period-one');
});
