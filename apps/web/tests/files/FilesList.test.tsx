import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { FilesList } from '../../src/features/files/FilesList';
import { renderWithProviders } from '../test-utils';
import { mockFilesFetch } from './mockFilesFetch';

describe('FilesList (feature 023 — was previously unreachable)', () => {
  it('shows an empty state when the project has no files', async () => {
    mockFilesFetch();
    renderWithProviders(<FilesList />);
    expect(await screen.findByText('No files yet.')).toBeTruthy();
  });

  it('uploads, lists, downloads, and deletes a file', async () => {
    const state = mockFilesFetch();
    window.open = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(<FilesList />);

    await screen.findByText('No files yet.');
    const file = new File(['hello'], 'notes.txt', { type: 'text/plain' });
    const input = screen.getByLabelText('Upload file') as HTMLInputElement;
    await user.upload(input, file);

    expect(await screen.findByText('notes.txt')).toBeTruthy();
    expect(state.files).toHaveLength(1);

    await user.click(screen.getByRole('button', { name: 'Download' }));
    expect(window.open).toHaveBeenCalledWith('https://storage.test/download', '_blank', 'noopener,noreferrer');

    await user.click(screen.getByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(screen.queryByText('notes.txt')).toBeNull());
  });
});
