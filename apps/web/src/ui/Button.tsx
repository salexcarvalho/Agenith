import type { ReactNode } from 'react';

interface ButtonProps {
  children: ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  /** Shows a busy indicator and blocks activation. Also sets `aria-busy`. */
  loading?: boolean;
  type?: 'button' | 'submit' | 'reset';
  variant?: 'primary' | 'secondary' | 'tertiary' | 'danger';
  className?: string;
}

/** The single button vocabulary for the app.
 *
 *  Styling lives in `.ds-button*` classes rather than an inline `style` object: pseudo-classes
 *  cannot be expressed inline, so the earlier inline version could never render a hover,
 *  active or disabled state — an inline `background-color` also outranks any rule a stylesheet
 *  might add later. Every state the product register requires (default, hover, focus, active,
 *  disabled, loading) is therefore defined in `shell.css` against the same design tokens. */
export function Button({
  children,
  onClick,
  disabled = false,
  loading = false,
  type = 'button',
  variant = 'primary',
  className,
}: ButtonProps) {
  const classes = ['ds-button', `ds-button-${variant}`, className].filter(Boolean).join(' ');
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={classes}
    >
      {loading && <span className="ds-button-spinner" aria-hidden="true" />}
      {children}
    </button>
  );
}
