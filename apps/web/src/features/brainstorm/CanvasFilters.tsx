import { useLocaleContext } from '../../i18n/LocaleProvider';

const IDEA_STATES = [
  'DRAFT',
  'PROPOSED',
  'IN_REVIEW',
  'APPROVED',
  'PLANNED',
  'IN_EXECUTION',
  'DONE',
  'REJECTED',
  'ARCHIVED',
];

interface CanvasFiltersProps {
  value: string | null;
  onChange: (value: string | null) => void;
}

export function CanvasFilters({ value, onChange }: CanvasFiltersProps) {
  const { t } = useLocaleContext();

  return (
    <label className="brainstorm-canvas-filters">
      {t.brainstormFilterLabel}
      <select
        value={value ?? ''}
        onChange={(event) => onChange(event.target.value === '' ? null : event.target.value)}
      >
        <option value="">{t.brainstormFilterAllOption}</option>
        {IDEA_STATES.map((state) => (
          <option key={state} value={state}>
            {state}
          </option>
        ))}
      </select>
    </label>
  );
}
