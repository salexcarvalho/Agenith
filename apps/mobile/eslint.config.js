import js from '@eslint/js';
import globals from 'globals';
import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['node_modules/**', '.expo/**', 'android/**', 'ios/**'] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: ['**/*.{ts,tsx}'],
    languageOptions: {
      ecmaVersion: 2023,
      globals: { ...globals.node, ...globals.es2023, fetch: 'readonly', __DEV__: 'readonly' },
    },
    plugins: { 'react-hooks': reactHooks },
    rules: {
      ...reactHooks.configs.recommended.rules,
      '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_' }],
    },
  },
  {
    files: ['__tests__/**/*.{ts,tsx}', '__mocks__/**/*.{ts,tsx}', 'jest.setup.*'],
    languageOptions: { globals: { ...globals.jest } },
    // Jest module mocking legitimately needs `require` to control evaluation order.
    rules: { '@typescript-eslint/no-require-imports': 'off' },
  },
  {
    // Tooling configs are CommonJS, evaluated by babel/jest rather than bundled.
    files: ['babel.config.js', 'jest.config.js', 'jest.setup.js'],
    languageOptions: { sourceType: 'commonjs', globals: { ...globals.node } },
  },
);
