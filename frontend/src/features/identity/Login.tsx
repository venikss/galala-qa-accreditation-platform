import { uiText, useLocale } from '../../i18n/ui';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { ArrowRight, BookOpen, FileText, FolderCheck, LockKeyhole, UserRound } from 'lucide-react';
import { z } from 'zod';
import { csrf, errorText, post } from '../../shared/api/client';
import { Field, Notice, control } from '../../shared/ui/Elements';
import { useLabels } from '../platform/i18n';
import './login.css';
import LanguageToggle from '../../components/LanguageToggle';

const schema = z.object({
  username: z.string().min(1, 'Enter your username.'),
  password: z.string().min(1, 'Enter your password.'),
});

export default function Login({ onSuccess }: { onSuccess: () => Promise<unknown> }) {useLocale();
  const { label } = useLabels();
  const [error, setError] = useState('');
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
  });

  const signIn = handleSubmit(async (data) => {
    setError('');
    try {
      await csrf();
      await post('/auth/login/', data);
      await csrf();
      await onSuccess();
    } catch (error) {
      setError(errorText(error));
    }
  });

  return (
    <main className="platform-login">
      <div className="platform-login-shell">
        <aside className="platform-login-intro" aria-labelledby="login-workspace-title">
          <div className="platform-login-intro-label">{uiText("QUALITY & ACCREDITATION")}</div>
          <div className="platform-login-intro-copy">
            <h2 id="login-workspace-title">{uiText("From the beginning")}<br /> {uiText(" to ")}<span>{uiText("self-study.")}</span></h2>
            <p>{uiText("A shared workspace for your faculty’s academic quality and accreditation work.")}</p>
          </div>
          <ul className="platform-login-features">
            <li>
              <span className="platform-login-feature-icon"><BookOpen size={19} strokeWidth={1.5} aria-hidden="true" /></span>
              <div><strong>{uiText("Course files")}</strong><p>{uiText("Specifications, reports and learning outcomes.")}</p></div>
            </li>
            <li>
              <span className="platform-login-feature-icon"><FolderCheck size={19} strokeWidth={1.5} aria-hidden="true" /></span>
              <div><strong>{uiText("Evidence")}</strong><p>{uiText("Keep your records connected to the standards.")}</p></div>
            </li>
            <li>
              <span className="platform-login-feature-icon"><FileText size={19} strokeWidth={1.5} aria-hidden="true" /></span>
              <div><strong>{uiText("Self-study")}</strong><p>{uiText("Write, review and publish your faculty’s report.")}</p></div>
            </li>
          </ul>
          <div className="platform-login-intro-footer"><span />{uiText("FACULTY · PROGRAM · COURSE")}</div>
        </aside>
      <section className="platform-card platform-login-card" aria-labelledby="platform-sign-in-title">
        <div className="platform-login-language"><LanguageToggle/></div><header className="platform-login-header">
          <div className="platform-login-logo">
            <img src="/GREEN.png" alt={uiText("Galala University")} />
          </div>
          <div className="platform-login-university">{uiText("GALALA UNIVERSITY")}</div>
          <h1 id="platform-sign-in-title">{label('Quality assurance')}</h1>
        </header>

        {error && <Notice kind="error">{uiText(error)}</Notice>}

        <form className="platform-login-form" onSubmit={signIn}>
          <Field label={label('Username')}>
            <span className="platform-login-input">
              <UserRound size={17} strokeWidth={1.7} aria-hidden="true" />
              <input
                className={control}
                autoComplete="username"
                spellCheck={false}
                autoCapitalize="none"
                aria-invalid={!!errors.username}
                aria-describedby={errors.username ? 'login-username-error' : undefined}
                {...register('username')}
              />
            </span>
            {errors.username && <small id="login-username-error" role="alert">{uiText(errors.username.message)}</small>}
          </Field>

          <Field label={label('Password')}>
            <span className="platform-login-input">
              <LockKeyhole size={17} strokeWidth={1.7} aria-hidden="true" />
              <input
                className={control}
                type="password"
                autoComplete="current-password"
                aria-invalid={!!errors.password}
                aria-describedby={errors.password ? 'login-password-error' : undefined}
                {...register('password')}
              />
            </span>
            {errors.password && <small id="login-password-error" role="alert">{uiText(errors.password.message)}</small>}
          </Field>

          <button className="platform-button platform-login-submit" disabled={isSubmitting}>
            <span>{isSubmitting ? uiText("Signing in…") : label('Sign in')}</span>
            <ArrowRight size={16} strokeWidth={1.8} aria-hidden="true" />
          </button>
        </form>

        <p className="spaced"><a className="platform-link" href="/forgot-password">{uiText("Forgot password?")}</a></p>
        <p className="platform-login-note">{uiText("Use an account created by your platform administrator.")}</p>
      </section>
      </div>
    </main>
  );
}
