import type { ReactNode } from 'react';
import type { Icon } from '@phosphor-icons/react';

interface CardProps {
  title?: string;
  icon?: Icon;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Card({ title, icon: IconComponent, actions, children, className }: CardProps) {
  const classes = className ? `ds-card ${className}` : 'ds-card';
  return (
    <section className={classes}>
      {(title || actions) && (
        <div className="ds-card-header">
          {title && (
            <h2>
              {IconComponent && (
                <span className="ds-card-icon" aria-hidden="true">
                  <IconComponent size={18} weight="regular" />
                </span>
              )}
              {title}
            </h2>
          )}
          {actions && <div className="ds-card-actions">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  );
}
