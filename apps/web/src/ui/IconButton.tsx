import type { Icon } from '@phosphor-icons/react';

interface IconButtonProps {
  icon: Icon;
  label: string;
  onClick?: () => void;
  danger?: boolean;
  type?: 'button' | 'submit' | 'reset';
  className?: string;
}

/** Compact icon-only row action (redesign phase 5). `label` is both the accessible name and
    the hover tooltip, so the intent stays discoverable without a visible text label. */
export function IconButton({ icon: IconComponent, label, onClick, danger = false, type = 'button', className }: IconButtonProps) {
  const classes = className ? `ds-icon-button${danger ? ' ds-icon-button-danger' : ''} ${className}` : `ds-icon-button${danger ? ' ds-icon-button-danger' : ''}`;
  return (
    <button type={type} onClick={onClick} className={classes} aria-label={label} title={label}>
      <IconComponent size={15} weight="regular" aria-hidden="true" />
    </button>
  );
}