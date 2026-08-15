import * as Localization from 'expo-localization';

// Thin wrapper so tests can mock just this module instead of all of 'expo-localization' (whose
// jest/native interaction proved unreliable to mock wholesale).
export function getDeviceLocaleTag(): string | undefined {
  return Localization.getLocales()[0]?.languageTag;
}
