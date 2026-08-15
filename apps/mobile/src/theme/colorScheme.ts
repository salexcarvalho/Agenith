// Thin re-export so tests can mock just this module instead of all of 'react-native' (whose
// jest mock chain is too fragile to wholesale-replace for controlling OS theme-change tests).
export { useColorScheme } from 'react-native';
