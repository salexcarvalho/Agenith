export type LivenessStatus = 'ok' | 'unavailable';

export async function fetchLiveness(timeoutMs = 3000): Promise<LivenessStatus> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch('/health/live', { signal: controller.signal });
    if (!response.ok) return 'unavailable';
    const body = await response.json();
    return body.status === 'ok' ? 'ok' : 'unavailable';
  } catch {
    return 'unavailable';
  } finally {
    clearTimeout(timeout);
  }
}
