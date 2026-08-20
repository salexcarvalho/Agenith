import { useEffect, useState } from 'react';
import type { Messages } from '../i18n/messages';
import { getErrorMessageKey } from '../i18n/messages';
import {
  AuthApiError,
  confirmPasswordReset,
  googleLoginCallback,
  googleLoginStart,
  listSessions,
  login,
  logout,
  logoutAll,
  reactivateAccount,
  register,
  requestPasswordReset,
  revokeSession,
  verifyEmail,
  type SessionInfo,
} from './api/authClient';

type View =
  | 'verify'
  | 'login'
  | 'register'
  | 'forgot-password'
  | 'reset-password'
  | 'reactivate'
  | 'sessions';

interface AuthShellProps {
  t: Messages;
  onAuthenticated?: () => void;
}

interface PasswordFieldProps {
  label: string;
  value: string;
  onChange: (value: string) => void;
  t: Messages;
  show: boolean;
  onToggleShow: () => void;
}

function EyeIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7Z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  );
}

function EyeOffIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M9.88 9.88a3 3 0 1 0 4.24 4.24" />
      <path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 11 7 11 7a13.16 13.16 0 0 1-1.67 2.68" />
      <path d="M6.61 6.61A13.53 13.53 0 0 0 1 12s4 7 11 7a9.74 9.74 0 0 0 5.39-1.61" />
      <line x1="1" y1="1" x2="23" y2="23" />
    </svg>
  );
}

function PasswordField({ label, value, onChange, t, show, onToggleShow }: PasswordFieldProps) {
  return (
    <label>
      {label}
      <span className="password-field">
        <input
          type={show ? 'text' : 'password'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          required
        />
        <button
          type="button"
          className="password-field-toggle"
          onClick={onToggleShow}
          aria-label={show ? t.authHidePassword : t.authShowPassword}
          title={show ? t.authHidePassword : t.authShowPassword}
        >
          {show ? <EyeOffIcon /> : <EyeIcon />}
        </button>
      </span>
    </label>
  );
}

export function AuthShell({ t, onAuthenticated }: AuthShellProps) {
  const [view, setView] = useState<View>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [token, setToken] = useState('');
  const [message, setMessage] = useState<string | null>(null);
  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [showPassword, setShowPassword] = useState(false);

  function handleError(error: unknown) {
    if (error instanceof AuthApiError) {
      setMessage(t[getErrorMessageKey(error.code)]);
    } else {
      setMessage(t.errorGeneric);
    }
  }

  async function loadSessions() {
    try {
      setSessions(await listSessions());
      setView('sessions');
    } catch (error) {
      handleError(error);
    }
  }

  useEffect(() => {
    if (view === 'sessions') {
      loadSessions();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view]);

  // Feature 036 — finish the Google OIDC redirect: ?code&state present means we're back
  // from the provider; exchange happens server-side, then normal session flow.
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const code = params.get('code');
    const state = params.get('state');
    if (!code || !state) return;
    window.history.replaceState(null, '', window.location.pathname);
    googleLoginCallback(state, code)
      .then(() => {
        onAuthenticated?.();
      })
      .catch(handleError);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function onGoogleLogin() {
    setMessage(null);
    try {
      const { authorization_url } = await googleLoginStart();
      window.location.assign(authorization_url);
    } catch (error) {
      if (error instanceof AuthApiError && error.code === 'social_login_unavailable') {
        setMessage(t.googleLoginUnavailable);
        return;
      }
      handleError(error);
    }
  }

  async function onVerifySubmit(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    try {
      await verifyEmail(token);
      setMessage(t.verifySuccess);
      setView('login');
    } catch (error) {
      handleError(error);
    }
  }

  async function onLoginSubmit(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    try {
      await login(email, password);
      await loadSessions();
      onAuthenticated?.();
    } catch (error) {
      if (error instanceof AuthApiError && error.code === 'account_deactivated') {
        setView('reactivate');
      }
      handleError(error);
    }
  }

  async function onRegisterSubmit(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    try {
      await register(email, password);
      setMessage(t.registerSuccess);
      setView('verify');
    } catch (error) {
      handleError(error);
    }
  }

  async function onReactivateSubmit(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    try {
      await reactivateAccount(email);
      setMessage(t.lifecycleReactivateSent);
      setView('login');
    } catch (error) {
      handleError(error);
    }
  }

  async function onLogout() {
    setMessage(null);
    try {
      await logout();
      setView('login');
    } catch (error) {
      handleError(error);
    }
  }

  async function onLogoutAll() {
    setMessage(null);
    try {
      await logoutAll();
      setView('login');
    } catch (error) {
      handleError(error);
    }
  }

  async function onForgotPasswordSubmit(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    try {
      await requestPasswordReset(email);
      setMessage(t.forgotPasswordSuccess);
    } catch (error) {
      handleError(error);
    }
  }

  async function onResetPasswordSubmit(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    try {
      await confirmPasswordReset(token, password);
      setMessage(t.resetPasswordSuccess);
      setView('login');
    } catch (error) {
      handleError(error);
    }
  }

  async function onRevoke(sessionId: string) {
    setMessage(null);
    try {
      await revokeSession(sessionId);
      await loadSessions();
    } catch (error) {
      handleError(error);
    }
  }

  return (
    <section className="auth-shell">
      {message && <p role="status">{message}</p>}

      {view === 'verify' && (
        <form onSubmit={onVerifySubmit}>
          <h2>{t.verifyTitle}</h2>
          <label>
            Token
            <input value={token} onChange={(e) => setToken(e.target.value)} required />
          </label>
          <button type="submit">{t.verifySubmit}</button>
        </form>
      )}

      {view === 'login' && (
        <form onSubmit={onLoginSubmit}>
          <h2>{t.loginTitle}</h2>
          <label>
            {t.registerEmailLabel}
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <PasswordField
            label={t.registerPasswordLabel}
            value={password}
            onChange={setPassword}
            t={t}
            show={showPassword}
            onToggleShow={() => setShowPassword((v) => !v)}
          />
          <button type="submit">{t.loginSubmit}</button>
          <button type="button" onClick={() => setView('forgot-password')}>
            {t.forgotPasswordLink}
          </button>
          <button type="button" onClick={() => setView('register')}>
            {t.authNoAccountLink}
          </button>
          <button type="button" className="auth-google-button" onClick={onGoogleLogin}>
            {t.googleLoginButton}
          </button>
        </form>
      )}

      {view === 'register' && (
        <form onSubmit={onRegisterSubmit}>
          <h2>{t.registerTitle}</h2>
          <label>
            {t.registerEmailLabel}
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <PasswordField
            label={t.registerPasswordLabel}
            value={password}
            onChange={setPassword}
            t={t}
            show={showPassword}
            onToggleShow={() => setShowPassword((v) => !v)}
          />
          <button type="submit">{t.registerSubmit}</button>
          <button type="button" onClick={() => setView('login')}>
            {t.authHaveAccountLink}
          </button>
        </form>
      )}

      {view === 'reactivate' && (
        <form onSubmit={onReactivateSubmit}>
          <h2>{t.lifecycleReactivateTitle}</h2>
          <label>
            {t.lifecycleReactivateEmailLabel}
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <button type="submit">{t.lifecycleReactivateAction}</button>
          <button type="button" onClick={() => setView('login')}>
            {t.loginTitle}
          </button>
        </form>
      )}

      {view === 'forgot-password' && (
        <form onSubmit={onForgotPasswordSubmit}>
          <h2>{t.forgotPasswordTitle}</h2>
          <label>
            {t.registerEmailLabel}
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <button type="submit">{t.forgotPasswordSubmit}</button>
          <button type="button" onClick={() => setView('reset-password')}>
            {t.resetPasswordTitle}
          </button>
        </form>
      )}

      {view === 'reset-password' && (
        <form onSubmit={onResetPasswordSubmit}>
          <h2>{t.resetPasswordTitle}</h2>
          <label>
            Token
            <input value={token} onChange={(e) => setToken(e.target.value)} required />
          </label>
          <PasswordField
            label={t.registerPasswordLabel}
            value={password}
            onChange={setPassword}
            t={t}
            show={showPassword}
            onToggleShow={() => setShowPassword((v) => !v)}
          />
          <button type="submit">{t.resetPasswordSubmit}</button>
        </form>
      )}

      {view === 'sessions' && (
        <div>
          <h2>{t.sessionsTitle}</h2>
          <ul>
            {sessions.map((session) => (
              <li key={session.id}>
                {session.client_descriptor ?? session.id}
                {session.is_current && ` (${t.sessionsCurrent})`}
                {!session.is_current && (
                  <button type="button" onClick={() => onRevoke(session.id)}>
                    {t.sessionsRevoke}
                  </button>
                )}
              </li>
            ))}
          </ul>
          <button type="button" onClick={onLogout}>
            {t.logoutSubmit}
          </button>
          <button type="button" onClick={onLogoutAll}>
            {t.logoutAllSubmit}
          </button>
        </div>
      )}
    </section>
  );
}
