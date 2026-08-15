import { describe, it, expect, beforeEach, vi } from 'vitest';
import { screen, fireEvent, waitFor } from '@testing-library/react';
import { LanguageSwitcher } from '../../src/i18n/LanguageSwitcher';
import { renderWithProviders, mockUnauthenticatedFetch } from '../test-utils';

describe('unauthenticated locale choice is session-scoped only (US1, FR-003)', () => {
  beforeEach(() => {
    mockUnauthenticatedFetch();
  });

  it('never calls the persistence endpoint for an unauthenticated visitor', async () => {
    renderWithProviders(<LanguageSwitcher />);

    const putSpy = vi.spyOn(global, 'fetch');

    fireEvent.change(screen.getByRole('combobox', { name: 'Language' }), {
      target: { value: 'pt-BR' },
    });

    await waitFor(() => {
      expect(screen.getByRole('combobox', { name: 'Idioma' })).toBeTruthy();
    });

    const putCalls = putSpy.mock.calls.filter(([, init]) => init?.method === 'PUT');
    expect(putCalls).toHaveLength(0);
  });
});
