// Mirrors apps/api/src/agenith/tasks/domain/ordering.py's rank_between() — the mobile "move to
// column" action sheet (research.md Decision 1) always appends to the end of the target column,
// so it needs to compute the same append-to-end rank the server would, matching whatever a Web
// client would also have to do against this same 007 contract (no new backend logic introduced).
const ALPHABET = '0123456789abcdefghijklmnopqrstuvwxyz';
const BASE = ALPHABET.length;

export function rankBetween(lower: string | null, upper: string | null): string {
  const lowerStr = lower ?? '';
  const upperStr = upper ?? '';
  const result: string[] = [];
  let i = 0;
  // eslint-disable-next-line no-constant-condition
  while (true) {
    const lowerVal = i < lowerStr.length ? ALPHABET.indexOf(lowerStr[i]) : 0;
    const upperVal = i < upperStr.length ? ALPHABET.indexOf(upperStr[i]) : BASE;
    if (lowerVal + 1 < upperVal) {
      const mid = Math.floor((lowerVal + upperVal) / 2);
      result.push(ALPHABET[mid]);
      return result.join('');
    }
    result.push(ALPHABET[lowerVal]);
    i += 1;
  }
}

export function lastPositionInColumn(tasks: { column_id: string; position: string }[], columnId: string): string | null {
  const positions = tasks.filter((t) => t.column_id === columnId).map((t) => t.position);
  if (positions.length === 0) return null;
  return positions.sort().at(-1) ?? null;
}
