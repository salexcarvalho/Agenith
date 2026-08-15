import * as fs from 'fs';
import { messages as mobileMessages } from '../../src/i18n/messages';
import { lightTokens, darkTokens } from '../../src/theme/tokens';

// apps/web's own catalog — imported directly to prove mobile isn't a parallel/divergent set
// (FR-008/FR-009): shared keys must carry the same copy as Web's.
// eslint-disable-next-line @typescript-eslint/no-var-requires
const webMessages = require('../../../web/src/i18n/messages').messages;

describe('i18n reuses 005s key structure, not a parallel catalog', () => {
  it('shares key names with web catalog for overlapping keys, same copy', () => {
    const sharedKeys = ['title', 'loginTitle', 'loginSubmit', 'logoutSubmit', 'registerEmailLabel', 'registerPasswordLabel', 'errorInvalidCredentials', 'errorGeneric', 'errorRateLimited'];
    for (const key of sharedKeys) {
      expect(mobileMessages['en-US'][key as keyof (typeof mobileMessages)['en-US']]).toBe(webMessages['en-US'][key]);
      expect(mobileMessages['pt-BR'][key as keyof (typeof mobileMessages)['pt-BR']]).toBe(webMessages['pt-BR'][key]);
    }
  });

  it('has both pt-BR and en-US with identical key sets', () => {
    expect(Object.keys(mobileMessages['en-US']).sort()).toEqual(Object.keys(mobileMessages['pt-BR']).sort());
  });
});

describe('theme reuses 005s token structure', () => {
  it('light and dark tokens expose the same token names', () => {
    expect(Object.keys(lightTokens).sort()).toEqual(Object.keys(darkTokens).sort());
  });

  it('token names match the CSS custom-property names web defines (camelCase of the same words)', () => {
    const cssTokens = fs
      .readFileSync(require.resolve('../../../web/src/theme/tokens.css'), 'utf-8')
      .match(/--color-[a-z-]+/g)!
      .map((v) => v.replace('--', ''))
      .map((v) => v.replace(/-([a-z])/g, (_, c) => c.toUpperCase()));
    const uniqueCssTokens = [...new Set(cssTokens)];
    expect(Object.keys(lightTokens).sort()).toEqual(uniqueCssTokens.sort());
  });
});
