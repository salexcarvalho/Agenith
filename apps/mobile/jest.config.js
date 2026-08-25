module.exports = {
  preset: 'jest-expo',
  // CI runners and loaded dev machines make the 5s default flake on `waitFor`
  // in the screen tests; the suite itself finishes in ~10s.
  testTimeout: 20000,
  testPathIgnorePatterns: ['/node_modules/', '/__tests__/testUtils/'],
  transformIgnorePatterns: [
    'node_modules/(?!((jest-)?react-native|@react-native(-community)?)|expo(nent)?|@expo(nent)?/.*|@expo-google-fonts/.*|react-navigation|@react-navigation/.*|@unimodules/.*|unimodules|sentry-expo|native-base|react-native-svg)',
  ],
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
  },
  // Without this, Jest measures only the files a test happened to import, which reports the
  // covered subset instead of the app.
  collectCoverageFrom: ['src/**/*.{ts,tsx}', 'app/**/*.{ts,tsx}'],
  // Floors, not targets. Measured 2026-08-23: 83.2% statements, 74.2% branches, 86.4% functions,
  // 85.1% lines. Raise them when the numbers rise; never lower them to make CI pass.
  coverageThreshold: {
    global: { statements: 80, branches: 71, functions: 83, lines: 82 },
  },
};
