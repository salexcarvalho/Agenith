import * as fs from 'fs';
import * as path from 'path';

const AUTH_DIR = path.join(__dirname, '../../src/auth');

function listFiles(dir: string): string[] {
  return fs.readdirSync(dir).flatMap((entry) => {
    const full = path.join(dir, entry);
    return fs.statSync(full).isDirectory() ? listFiles(full) : [full];
  });
}

describe('secureStore.ts is the only token storage path', () => {
  it('is the only src/auth file importing expo-secure-store', () => {
    const files = listFiles(AUTH_DIR).filter((f) => f.endsWith('.ts') || f.endsWith('.tsx'));
    const importers = files.filter((f) => fs.readFileSync(f, 'utf-8').includes('expo-secure-store'));
    expect(importers).toEqual([path.join(AUTH_DIR, 'secureStore.ts')]);
  });

  it('no file under src/auth references AsyncStorage', () => {
    const files = listFiles(AUTH_DIR).filter((f) => f.endsWith('.ts') || f.endsWith('.tsx'));
    const offenders = files.filter((f) => fs.readFileSync(f, 'utf-8').includes('AsyncStorage'));
    expect(offenders).toEqual([]);
  });
});
