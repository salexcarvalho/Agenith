import * as fs from 'fs';
import * as path from 'path';

function listFiles(dir: string): string[] {
  return fs.readdirSync(dir).flatMap((entry) => {
    const full = path.join(dir, entry);
    return fs.statSync(full).isDirectory() ? listFiles(full) : [full];
  });
}

const APP_FILES = listFiles(path.join(__dirname, '../app')).filter((f) => f.endsWith('.tsx') || f.endsWith('.ts'));
const SRC_FILES = listFiles(path.join(__dirname, '../src')).filter((f) => f.endsWith('.tsx') || f.endsWith('.ts'));
const ALL_FILES = [...APP_FILES, ...SRC_FILES];

describe('no Board-administration UI exists anywhere in the mobile app (FR-015)', () => {
  it('no screen calls the column-create/WIP-limit-config endpoints (PATCH/DELETE .../columns)', () => {
    for (const file of ALL_FILES) {
      const source = fs.readFileSync(file, 'utf-8');
      expect(source).not.toMatch(/\/boards\/[^'"`]*\/columns/);
    }
  });

  it('no column-administration testID exists', () => {
    for (const file of APP_FILES) {
      const source = fs.readFileSync(file, 'utf-8');
      expect(source).not.toMatch(/column-create|column-admin|wip-limit-config/i);
    }
  });
});

describe('no spatial brainstorm-canvas UI exists anywhere in the mobile app (FR-016)', () => {
  it('no screen references a spatial/canvas brainstorm view', () => {
    for (const file of ALL_FILES) {
      const source = fs.readFileSync(file, 'utf-8');
      expect(source).not.toMatch(/brainstorm.*canvas|spatial.*canvas/i);
    }
  });
});
