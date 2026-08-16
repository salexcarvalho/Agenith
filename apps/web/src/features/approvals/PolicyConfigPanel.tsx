import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { getPolicy, PolicyDto, setPolicy } from './api/approvalsClient';

const AUTONOMY_LEVELS = ['READ_ONLY', 'AUTO', 'SUPERVISED', 'HUMAN_REQUIRED'];

interface PolicyConfigPanelProps {
  scopeType: 'project' | 'workspace' | 'organization';
  scopeId: string;
}

/** Configure the autonomy policy for each risk class within a scope (FR-002/FR-003). */
export function PolicyConfigPanel({ scopeType, scopeId }: PolicyConfigPanelProps) {
  const { t } = useLocaleContext();
  const [policies, setPolicies] = useState<PolicyDto[]>([]);
  const [error, setError] = useState<string | null>(null);

  const refresh = () => {
    getPolicy(scopeType, scopeId).then(setPolicies).catch(() => setPolicies([]));
  };

  useEffect(refresh, [scopeType, scopeId]);

  const save = async (riskClass: string, autonomyLevel: string) => {
    setError(null);
    try {
      await setPolicy(scopeType, scopeId, riskClass, autonomyLevel);
      refresh();
    } catch {
      setError(t.approvalsFloorViolationError);
    }
  };

  return (
    <section className="approvals-policy-panel">
      <h2>{t.approvalsPolicyTitle}</h2>
      {error && <p role="alert">{error}</p>}
      <div className="ds-table-wrap"><table className="ds-table">
        <thead>
          <tr>
            <th>{t.approvalsRiskClassLabel}</th>
            <th>{t.approvalsAutonomyLevelLabel}</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {policies.map((policy) => (
            <tr key={policy.risk_class}>
              <td>
                {policy.risk_class}
                {policy.is_default && <span> ({t.approvalsDefaultBadge})</span>}
              </td>
              <td>
                <select
                  aria-label={`${t.approvalsAutonomyLevelLabel} ${policy.risk_class}`}
                  defaultValue={policy.autonomy_level}
                  id={`autonomy-${policy.risk_class}`}
                >
                  {AUTONOMY_LEVELS.map((level) => (
                    <option key={level} value={level}>
                      {level}
                    </option>
                  ))}
                </select>
              </td>
              <td>
                <Button
                  variant="secondary"
                  onClick={() => {
                    const select = document.getElementById(`autonomy-${policy.risk_class}`) as HTMLSelectElement;
                    save(policy.risk_class, select.value);
                  }}
                >
                  {t.approvalsSaveLabel}
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table></div>
    </section>
  );
}
