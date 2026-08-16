import type { ReactNode } from 'react';
import type { Icon } from '@phosphor-icons/react';

interface PageHeaderProps {
  icon?: Icon;
  title: string;
  description?: string;
  actions?: ReactNode;
}

export function PageHeader({ icon: IconComponent, title, description, actions }: PageHeaderProps) {
  return (
    <header className="page-header">
      <div className="page-header-heading">
        {IconComponent && (
          <span className="page-header-icon" aria-hidden="true">
            <IconComponent size={22} weight="regular" />
          </span>
        )}
        <div>
          <h1>{title}</h1>
          {description && <p className="page-header-description">{description}</p>}
        </div>
      </div>
      {actions && <div className="page-header-actions">{actions}</div>}
    </header>
  );
}
