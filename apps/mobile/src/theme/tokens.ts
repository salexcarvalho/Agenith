// Mirrors apps/web/src/theme/tokens.css's token names/values (FR-009) — same design tokens, a
// JS object since React Native has no CSS custom properties.
export interface ThemeTokens {
  colorSurfacePrimary: string;
  colorSurfaceSecondary: string;
  colorSurfaceTertiary: string;
  colorTextPrimary: string;
  colorTextSecondary: string;
  colorTextTertiary: string;
  colorTextInverted: string;
  colorBorder: string;
  colorFocusRing: string;
  colorAccent: string;
  colorAccentSecondary: string;
  colorSuccess: string;
  colorWarning: string;
  colorError: string;
}

export const lightTokens: ThemeTokens = {
  colorSurfacePrimary: '#ffffff',
  colorSurfaceSecondary: '#f5f5f5',
  colorSurfaceTertiary: '#eeeeee',
  colorTextPrimary: '#1a1a1a',
  colorTextSecondary: '#666666',
  colorTextTertiary: '#999999',
  colorTextInverted: '#ffffff',
  colorBorder: '#d9d9d9',
  colorFocusRing: '#0066cc',
  colorAccent: '#0066cc',
  colorAccentSecondary: '#e6f2ff',
  colorSuccess: '#27ae60',
  colorWarning: '#f39c12',
  colorError: '#e74c3c',
};

export const darkTokens: ThemeTokens = {
  colorSurfacePrimary: '#1a1a1a',
  colorSurfaceSecondary: '#2a2a2a',
  colorSurfaceTertiary: '#3a3a3a',
  colorTextPrimary: '#ffffff',
  colorTextSecondary: '#d0d0d0',
  colorTextTertiary: '#999999',
  colorTextInverted: '#1a1a1a',
  colorBorder: '#404040',
  colorFocusRing: '#4d94ff',
  colorAccent: '#4d94ff',
  colorAccentSecondary: '#0d2e5f',
  colorSuccess: '#2ecc71',
  colorWarning: '#f1c40f',
  colorError: '#e74c3c',
};
