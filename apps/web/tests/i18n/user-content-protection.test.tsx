import { describe, it, expect, beforeEach } from 'vitest';
import { screen, fireEvent } from '@testing-library/react';
import { LanguageSwitcher } from '../../src/i18n/LanguageSwitcher';
import { useLocaleContext } from '../../src/i18n/LocaleProvider';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';

// A Project name that happens to collide with a translation-key string, standing in for
// FR-004's user-generated content (never translated, never altered by a locale switch).
const PROJECT_NAME = 'Boards';

function ProjectHeader() {
  const { t } = useLocaleContext();
  return (
    <div>
      <h1 data-testid="project-name">{PROJECT_NAME}</h1>
      <span data-testid="nav-label">{t.navBoards}</span>
    </div>
  );
}

describe('user-generated content is never translated (US1, FR-004)', () => {
  beforeEach(() => {
    mockUnauthenticatedFetch();
  });

  it('leaves the Project name untouched while the system chrome translates', () => {
    renderWithProviders(
      <>
        <LanguageSwitcher />
        <ProjectHeader />
      </>,
    );

    expect(screen.getByTestId('project-name').textContent).toBe(PROJECT_NAME);
    expect(screen.getByTestId('nav-label').textContent).toBe('Boards');

    fireEvent.change(screen.getByRole('combobox', { name: 'Language' }), {
      target: { value: 'pt-BR' },
    });

    expect(screen.getByTestId('project-name').textContent).toBe(PROJECT_NAME);
    expect(screen.getByTestId('nav-label').textContent).toBe('Quadros');
  });
});
