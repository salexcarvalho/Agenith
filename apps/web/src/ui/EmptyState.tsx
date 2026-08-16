import type { ReactNode } from 'react';
import type { Icon } from '@phosphor-icons/react';

interface EmptyStateProps {
  icon?: Icon;
  message: string;
  action?: ReactNode;
}

export function EmptyState({ icon: IconComponent, message, action }: EmptyStateProps) {
  return (
    <div className="state-empty ds-empty-state">
      {IconComponent && (
        <span className="ds-empty-state-icon" aria-hidden="true">
          <IconComponent size={32} weight="regular" />
        </span>
      )}
      <p>{message}</p>
      {action && <div className="ds-empty-state-action">{action}</div>}
    </div>
  );
}
