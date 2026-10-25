import { useLocale } from '../i18n/ui';
interface Props {
  value: number;
}

function ProgressIndicator({ value }: Props) {useLocale();
  const pct = Math.max(0, Math.min(100, Math.round(value * 100)));
  return (
    <div className="w-full rounded-full bg-white/20">
      <div
        className="h-2 rounded-full bg-galala-green transition-all"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

export default ProgressIndicator;
