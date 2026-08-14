import { describe, it, expect } from 'vitest';
import { messages, DEFAULT_LOCALE, type Locale } from '../../src/i18n/messages';

describe('i18n/messages', () => {
  describe('catalog structure', () => {
    it('should have en-US and pt-BR locales', () => {
      expect(messages).toHaveProperty('en-US');
      expect(messages).toHaveProperty('pt-BR');
    });

    it('should have all required keys in en-US (default locale)', () => {
      const enMessages = messages['en-US'];
      const requiredKeys = [
        'title',
        'subtitle',
        'foundationNote',
        'apiOk',
        'apiUnavailable',
        'themeLight',
        'themeDark',
        'themeSystem',
        'registerTitle',
        'loginTitle',
        'logoutSubmit',
        'errorGeneric',
        'navOverview',
        'navMembers',
        'notYetAvailable',
      ];

      for (const key of requiredKeys) {
        expect(enMessages).toHaveProperty(key);
      }
    });
  });

  describe('fallback behavior (FR-005)', () => {
    it('should provide values for all keys in both locales', () => {
      const enMessages = messages['en-US'];
      const ptMessages = messages['pt-BR'];

      const enKeys = Object.keys(enMessages) as (keyof typeof enMessages)[];

      for (const key of enKeys) {
        expect(ptMessages, `Missing key "${key}" in pt-BR locale`).toHaveProperty(key);
      }
    });

    it('all locales should have same key structure as default locale', () => {
      const defaultLocale = DEFAULT_LOCALE;
      const defaultKeys = new Set(Object.keys(messages[defaultLocale]));

      for (const locale of Object.keys(messages) as Locale[]) {
        if (locale === defaultLocale) continue;
        const localeKeys = new Set(Object.keys(messages[locale]));
        expect(localeKeys).toEqual(defaultKeys);
      }
    });
  });

  describe('locale validation', () => {
    it('should accept only supported locales', () => {
      const supported: Locale[] = ['en-US', 'pt-BR'];
      expect((Object.keys(messages) as Locale[]).sort()).toEqual([...supported].sort());
    });
  });
});
