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
  /** Boundary of a control whose fill matches the surface behind it — WCAG 1.4.11 wants 3:1
   *  there, which `colorBorder` (a grouping hairline) does not reach. */
  colorBorderStrong: string;
  colorFocusRing: string;
  colorAccent: string;
  colorAccentSecondary: string;
  /** The accent as *text*. `colorAccent` is calibrated as a fill; as ink on
   *  `colorAccentSecondary` it falls short of 4.5:1. */
  colorAccentStrong: string;
  /** Pressed and hover fills. Light darkens the accent, dark lightens it — mixing toward
   *  black in dark mode drops the control's own label below 4.5:1. */
  colorAccentHover: string;
  colorAccentActive: string;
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
  colorBorderStrong: '#7d7d7d',
  colorFocusRing: '#0066cc',
  colorAccent: '#0066cc',
  colorAccentSecondary: '#e6f2ff',
  colorAccentStrong: '#0057ad',
  colorAccentHover: '#005ebc',
  colorAccentActive: '#004d99',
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
  colorBorderStrong: '#858585',
  colorFocusRing: '#4d94ff',
  colorAccent: '#4d94ff',
  colorAccentSecondary: '#0d2e5f',
  colorAccentStrong: '#6ba7ff',
  colorAccentHover: '#5f9fff',
  colorAccentActive: '#71a9ff',
  colorSuccess: '#2ecc71',
  colorWarning: '#f1c40f',
  colorError: '#e74c3c',
};
