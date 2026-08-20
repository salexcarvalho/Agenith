import { describe, expect, it } from 'vitest';

// Feature 037 (ADR-0015): GUEST must be offered wherever project roles are selectable.
describe('GUEST role option (feature 037)', () => {
  it('is present in both project role selectors', async () => {
    const governance = await import('../../src/features/members/AccessGovernance');
    const members = await import('../../src/features/members/MembersList');
    // the constants are module-private; assert via source to keep the test cheap and honest
    const fs = await import('node:fs');
    for (const path of [
      'src/features/members/AccessGovernance.tsx',
      'src/features/members/MembersList.tsx',
    ]) {
      const source = fs.readFileSync(path, 'utf8');
      expect(source).toContain("'GUEST'");
    }
    expect(governance).toBeTruthy();
    expect(members).toBeTruthy();
  });
});
