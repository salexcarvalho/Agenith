import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { ContextBuilder } from '../../src/features/speckit/ContextBuilder';
import { renderWithProviders } from '../test-utils';
import { mockSpeckitFetch } from './mockSpeckitFetch';

describe('ContextBuilder', () => {
  it('assembles a context and reports it via callback', async () => {
    mockSpeckitFetch();
    const onAssembled = vi.fn();
    const user = userEvent.setup();
    renderWithProviders(<ContextBuilder projectId="proj1" onAssembled={onAssembled} />);

    await user.type(screen.getByLabelText('Idea IDs (comma-separated)'), 'idea1');
    await user.click(screen.getByRole('button', { name: 'Assemble context' }));

    expect(onAssembled).toHaveBeenCalled();
  });
});
