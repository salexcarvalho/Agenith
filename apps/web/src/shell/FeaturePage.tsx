import { AgentsPage } from '../features/agents/AgentsPage';
import { Canvas } from '../features/brainstorm/Canvas';
import { IdeasList } from '../features/ideas/IdeasList';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { useTenancyContext } from './useTenancyContext';
import type { NavItem } from './routes';

interface FeaturePageProps {
  item: NavItem;
}

export function FeaturePage({ item }: FeaturePageProps) {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const projectId = status === 'ready' && current ? current.id : null;

  if (item.available && item.path === '/brainstorm') {
    return <Canvas />;
  }
  if (item.available && item.path === '/ideas') {
    return <IdeasList />;
  }
  if (item.available && item.path === '/runs' && projectId) {
    return <AgentsPage projectId={projectId} />;
  }

  return (
    <section className="shell-feature-page">
      <h1>{t[item.labelKey]}</h1>
      {!item.available && <p>{t.notYetAvailable}</p>}
    </section>
  );
}
