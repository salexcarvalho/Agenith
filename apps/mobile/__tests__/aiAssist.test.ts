import { fireEvent, screen, waitFor } from '@testing-library/react-native';
import React from 'react';
import { AiAssistTrigger } from '../src/ai-assist/AiAssistTrigger';
import { renderWithProviders } from './testUtils/renderWithProviders';

jest.mock('expo-secure-store');

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status }));
}

describe('AiAssistTrigger holds suggestions in local state until explicit acceptance (FR-013, CHK006)', () => {
  it('does not call onAccept until the Accept button is pressed', async () => {
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes('/agents/runs/run-1')) {
        return jsonResponse({
          id: 'run-1', status: 'completed', agent_id: 'idea-analyst', skill_id: 'analyze_idea',
          requested_by: 'u1', created_at: new Date(0).toISOString(), model_provider: null, model_id: null,
          request_content: 'help', context_summary: null, final_outcome_summary: null, steps: [],
          artifacts: [{ id: 'a1', step_id: 's1', kind: 'text', content: 'Suggested draft content' }],
        });
      }
      if (url.includes('/agents/runs')) {
        return jsonResponse({ id: 'run-1', status: 'completed', agent_id: 'idea-analyst', skill_id: 'analyze_idea', requested_by: 'u1', created_at: new Date(0).toISOString() }, 201);
      }
      return jsonResponse({});
    });

    const onAccept = jest.fn();
    await renderWithProviders(React.createElement(AiAssistTrigger, { projectId: 'p1', agentId: 'idea-analyst', skillId: 'analyze_idea', onAccept }));

    await fireEvent.changeText(screen.getByTestId('ai-assist-prompt'), 'draft a title');
    await fireEvent.press(screen.getByTestId('ai-assist-request'));

    await waitFor(() => expect(screen.getByTestId('ai-assist-suggestion')).toBeTruthy());
    expect(onAccept).not.toHaveBeenCalled();

    await fireEvent.press(screen.getByTestId('ai-assist-accept'));
    expect(onAccept).toHaveBeenCalledWith('Suggested draft content');
  });

  it('declining clears the suggestion without ever calling onAccept', async () => {
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes('/agents/runs/run-2')) {
        return jsonResponse({
          id: 'run-2', status: 'completed', agent_id: 'idea-analyst', skill_id: 'analyze_idea',
          requested_by: 'u1', created_at: new Date(0).toISOString(), model_provider: null, model_id: null,
          request_content: 'help', context_summary: null, final_outcome_summary: null, steps: [],
          artifacts: [{ id: 'a1', step_id: 's1', kind: 'text', content: 'Draft B' }],
        });
      }
      if (url.includes('/agents/runs')) {
        return jsonResponse({ id: 'run-2', status: 'completed', agent_id: 'idea-analyst', skill_id: 'analyze_idea', requested_by: 'u1', created_at: new Date(0).toISOString() }, 201);
      }
      return jsonResponse({});
    });

    const onAccept = jest.fn();
    await renderWithProviders(React.createElement(AiAssistTrigger, { projectId: 'p1', agentId: 'idea-analyst', skillId: 'analyze_idea', onAccept }));

    await fireEvent.press(screen.getByTestId('ai-assist-request'));
    await waitFor(() => expect(screen.getByTestId('ai-assist-suggestion')).toBeTruthy());

    await fireEvent.press(screen.getByTestId('ai-assist-decline'));
    expect(screen.queryByTestId('ai-assist-suggestion')).toBeNull();
    expect(onAccept).not.toHaveBeenCalled();
  });

  it('a simulated gateway failure (011) during assistance never blocks the trigger from being usable again (FR-014)', async () => {
    global.fetch = jest.fn().mockImplementation((url: string) => {
      if (url.includes('/agents/runs')) {
        return jsonResponse({ error: { code: 'agent_not_enabled' } }, 400);
      }
      return jsonResponse({});
    });

    await renderWithProviders(React.createElement(AiAssistTrigger, { projectId: 'p1', agentId: 'idea-analyst', skillId: 'analyze_idea', onAccept: jest.fn() }));

    await fireEvent.press(screen.getByTestId('ai-assist-request'));

    await waitFor(() => expect(screen.getByTestId('ai-assist-failed')).toBeTruthy());
    expect(screen.getByTestId('ai-assist-prompt')).toBeTruthy();
    expect(screen.getByTestId('ai-assist-request')).toBeTruthy();
  });
});
