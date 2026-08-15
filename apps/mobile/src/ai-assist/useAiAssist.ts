import { useState } from 'react';
import { getRun, startRun } from './api';

export type AiAssistStatus = 'idle' | 'requesting' | 'suggested' | 'failed';

/**
 * The single "request → suggestion → accept/decline" flow shared by the Idea and Task editors
 * (research.md Decision 2). Suggested content is held ONLY in this hook's local state
 * (`suggestion`) — nothing is written to the target field until the caller explicitly reads
 * `suggestion` and applies it itself on accept() (FR-013, Constitution II/III: never auto-applied).
 */
export function useAiAssist(projectId: string, agentId: string, skillId: string) {
  const [status, setStatus] = useState<AiAssistStatus>('idle');
  const [suggestion, setSuggestion] = useState<string | null>(null);

  const request = async (requestContent: string) => {
    setStatus('requesting');
    setSuggestion(null);
    try {
      const run = await startRun(projectId, agentId, skillId, requestContent);
      if (run.status !== 'completed' && run.status !== 'partial') {
        setStatus('failed');
        return;
      }
      const timeline = await getRun(projectId, run.id);
      const content = timeline.artifacts[0]?.content;
      if (!content) {
        setStatus('failed');
        return;
      }
      setSuggestion(content);
      setStatus('suggested');
    } catch {
      // A failed/unavailable AI-assistance request never blocks manual editing (FR-014) — the
      // caller's editor remains fully usable regardless of this hook's status.
      setStatus('failed');
    }
  };

  const decline = () => {
    setSuggestion(null);
    setStatus('idle');
  };

  return { status, suggestion, request, decline };
}
