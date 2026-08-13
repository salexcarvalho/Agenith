import React from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';
import { useLocale } from './i18n/useLocale';
import { useTheme } from './theme/useTheme';
import { fetchLiveness, type LivenessStatus } from './api/health';

function App() {
  const { locale, setLocale, t } = useLocale();
  const { dark, toggle } = useTheme();
  const [apiStatus, setApiStatus] = React.useState<LivenessStatus | 'checking'>('checking');

  React.useEffect(() => {
    fetchLiveness().then(setApiStatus);
  }, []);

  const apiStatusLabels: Record<LivenessStatus | 'checking', string> = {
    checking: '…',
    ok: t.apiOk,
    unavailable: t.apiUnavailable,
  };
  const apiStatusLabel = apiStatusLabels[apiStatus];

  return (
    <main className="shell">
      <header>
        <strong>{t.title}</strong>
        <nav>
          <button onClick={() => setLocale(locale === 'pt-BR' ? 'en-US' : 'pt-BR')}>{locale}</button>
          <button onClick={toggle}>{dark ? t.themeLight : t.themeDark}</button>
        </nav>
      </header>
      <section className="hero">
        <h1>{t.title}</h1>
        <p>{t.subtitle}</p>
        <small>{t.foundationNote}</small>
        <p className="api-status">{apiStatusLabel}</p>
      </section>
    </main>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
