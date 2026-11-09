import type { Meta, StoryObj } from '@storybook/react-vite';
import { Dialog } from 'radix-ui';
import { Check } from 'lucide-react';
import { motion, useReducedMotion } from 'motion/react';
import { Bar, BarChart, CartesianGrid, XAxis, YAxis, Tooltip } from 'recharts';
import { Button } from './Button';
import { Badge, Card, Field, Notice } from './Elements';
import { uiText } from '../../i18n/ui';

const meta = { title: 'UI Toolkit/Foundations', tags: ['autodocs'] } satisfies Meta;
export default meta;
type Story = StoryObj<typeof meta>;

export const Buttons: Story = {
  render: () => <div className="toolkit-row">
    <Button><Check size={18} aria-hidden="true" />{uiText("Save changes")}</Button>
    <Button variant="secondary">{uiText("Cancel")}</Button>
    <Button disabled>{uiText("Unavailable")}</Button>
  </div>,
};

function DialogExample({ arabic = false }: { arabic?: boolean }) {
  return <Dialog.Root>
    <Dialog.Trigger asChild><Button>{arabic ? 'فتح المعاينة' : 'Open preview'}</Button></Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="toolkit-overlay" />
      <Dialog.Content className="toolkit-dialog" dir={arabic ? 'rtl' : 'ltr'} lang={arabic ? 'ar' : 'en'}>
        <Dialog.Title>{arabic ? 'معاينة المكونات' : 'Component preview'}</Dialog.Title>
        <Dialog.Description>{arabic ? 'مثال تجريبي لا يغيّر السجلات الأكاديمية.' : 'A demonstration that does not change academic records.'}</Dialog.Description>
        <Dialog.Close asChild><Button variant="secondary">{arabic ? 'إغلاق' : 'Close preview'}</Button></Dialog.Close>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}

export const AccessibleDialog: Story = { render: () => <DialogExample /> };
export const ArabicDialog: Story = { globals: { locale: 'ar' }, render: () => <DialogExample arabic /> };

export const ExistingComponents: Story = {
  render: () => <div className="toolkit-stack">
    <Card><h2>{uiText("Academic record controls")}</h2><Field label="Title" hint="Component preview only"><input className="platform-control" defaultValue="Example record" /></Field></Card>
    <Notice kind="success">{uiText("Preview ready.")}</Notice>
    <div><Badge>{uiText("Draft")}</Badge></div>
  </div>,
};

const sampleData = [{ period: 'A', total: 12 }, { period: 'B', total: 18 }, { period: 'C', total: 15 }];
export const Chart: Story = {
  render: () => <figure className="toolkit-chart">
    <figcaption>{uiText("Chart component — synthetic demonstration data")}</figcaption>
    <div style={{ overflowX: 'auto' }}>
      <BarChart width={520} height={260} data={sampleData} accessibilityLayer title="Synthetic totals by period">
        <CartesianGrid strokeDasharray="3 3" /><XAxis dataKey="period" /><YAxis /><Tooltip />
        <Bar dataKey="total" fill="#223a6b" isAnimationActive={false} />
      </BarChart>
    </div>
    <table><caption>{uiText("Values shown in the chart")}</caption><thead><tr><th scope="col">{uiText("Period")}</th><th scope="col">{uiText("Total")}</th></tr></thead>
      <tbody>{sampleData.map(row => <tr key={row.period}><th scope="row">{row.period}</th><td>{row.total}</td></tr>)}</tbody>
    </table>
  </figure>,
};

function MotionExample() {
  const reduceMotion = useReducedMotion();
  return <motion.div className="toolkit-motion-card" initial={false}
    whileHover={reduceMotion ? undefined : { y: -3 }} transition={{ duration: .15 }}>
    <h2>{uiText("Motion preview")}</h2><p>{uiText("Hover to preview a subtle lift. Reduced motion preferences are respected.")}</p>
  </motion.div>;
}
export const Motion: Story = { render: () => <MotionExample /> };
