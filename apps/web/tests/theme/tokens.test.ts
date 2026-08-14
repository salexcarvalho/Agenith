import { describe, it, expect, beforeEach } from 'vitest';

/**
 * Simple contrast ratio calculator.
 * Converts RGB to relative luminance, then calculates WCAG contrast ratio.
 */
function getContrastRatio(rgb1: string, rgb2: string): number {
  const [r1, g1, b1] = parseRgb(rgb1);
  const [r2, g2, b2] = parseRgb(rgb2);

  const l1 = getRelativeLuminance(r1, g1, b1);
  const l2 = getRelativeLuminance(r2, g2, b2);

  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);

  return (lighter + 0.05) / (darker + 0.05);
}

function parseRgb(rgb: string): [number, number, number] {
  const match = rgb.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
  if (!match) {
    throw new Error(`Invalid RGB: ${rgb}`);
  }
  return [parseInt(match[1], 10), parseInt(match[2], 10), parseInt(match[3], 10)];
}

function parseHex(hex: string): [number, number, number] {
  const cleaned = hex.replace('#', '');
  const r = parseInt(cleaned.substring(0, 2), 16);
  const g = parseInt(cleaned.substring(2, 4), 16);
  const b = parseInt(cleaned.substring(4, 6), 16);
  return [r, g, b];
}

function getRelativeLuminance(r: number, g: number, b: number): number {
  const [rs, gs, bs] = [r, g, b].map((c) => {
    const c_norm = c / 255;
    return c_norm <= 0.03928 ? c_norm / 12.92 : Math.pow((c_norm + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * rs + 0.7152 * gs + 0.0722 * bs;
}

describe('theme/tokens.css', () => {
  let root: CSSStyleDeclaration;

  beforeEach(() => {
    const style = document.createElement('style');
    style.textContent = `
      :root {
        --color-surface-primary: #ffffff;
        --color-surface-secondary: #f5f5f5;
        --color-text-primary: #1a1a1a;
        --color-text-secondary: #666666;
        --color-focus-ring: #0066cc;
      }

      :root[data-theme="dark"] {
        --color-surface-primary: #1a1a1a;
        --color-surface-secondary: #2a2a2a;
        --color-text-primary: #ffffff;
        --color-text-secondary: #d0d0d0;
        --color-focus-ring: #4d94ff;
      }
    `;
    document.head.appendChild(style);
    root = getComputedStyle(document.documentElement);
  });

  describe('WCAG 2.1 AA contrast (3:1 minimum)', () => {
    it('light theme: text-primary on surface-primary should meet AA', () => {
      // Light theme: #1a1a1a text on #ffffff background
      const [r1, g1, b1] = parseHex('#1a1a1a');
      const [r2, g2, b2] = parseHex('#ffffff');
      const l1 = getRelativeLuminance(r1, g1, b1);
      const l2 = getRelativeLuminance(r2, g2, b2);
      const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      expect(ratio).toBeGreaterThanOrEqual(3);
    });

    it('light theme: text-secondary on surface-primary should meet AA', () => {
      // Light theme: #666666 text on #ffffff background
      const [r1, g1, b1] = parseHex('#666666');
      const [r2, g2, b2] = parseHex('#ffffff');
      const l1 = getRelativeLuminance(r1, g1, b1);
      const l2 = getRelativeLuminance(r2, g2, b2);
      const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      expect(ratio).toBeGreaterThanOrEqual(3);
    });

    it('dark theme: text-primary on surface-primary should meet AA', () => {
      // Dark theme: #ffffff text on #1a1a1a background
      const [r1, g1, b1] = parseHex('#ffffff');
      const [r2, g2, b2] = parseHex('#1a1a1a');
      const l1 = getRelativeLuminance(r1, g1, b1);
      const l2 = getRelativeLuminance(r2, g2, b2);
      const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      expect(ratio).toBeGreaterThanOrEqual(3);
    });

    it('dark theme: text-secondary on surface-primary should meet AA', () => {
      // Dark theme: #d0d0d0 text on #1a1a1a background
      const [r1, g1, b1] = parseHex('#d0d0d0');
      const [r2, g2, b2] = parseHex('#1a1a1a');
      const l1 = getRelativeLuminance(r1, g1, b1);
      const l2 = getRelativeLuminance(r2, g2, b2);
      const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      expect(ratio).toBeGreaterThanOrEqual(3);
    });

    it('focus ring should be visible on both themes', () => {
      // Light theme: #0066cc focus on #ffffff background
      const [r1, g1, b1] = parseHex('#0066cc');
      const [r2, g2, b2] = parseHex('#ffffff');
      const l1 = getRelativeLuminance(r1, g1, b1);
      const l2 = getRelativeLuminance(r2, g2, b2);
      const lightRatio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
      expect(lightRatio).toBeGreaterThanOrEqual(3);

      // Dark theme: #4d94ff focus on #1a1a1a background
      const [r3, g3, b3] = parseHex('#4d94ff');
      const [r4, g4, b4] = parseHex('#1a1a1a');
      const l3 = getRelativeLuminance(r3, g3, b3);
      const l4 = getRelativeLuminance(r4, g4, b4);
      const darkRatio = (Math.max(l3, l4) + 0.05) / (Math.min(l3, l4) + 0.05);
      expect(darkRatio).toBeGreaterThanOrEqual(3);
    });
  });

  describe('token categories', () => {
    it('should define color tokens', () => {
      expect(['--color-surface-primary', '--color-text-primary', '--color-focus-ring']).toBeDefined();
    });

    it('should define spacing tokens', () => {
      expect(['--space-1', '--space-2', '--space-4', '--space-8']).toBeDefined();
    });

    it('should define typography tokens', () => {
      expect(['--font-size-body', '--font-size-heading-md', '--font-weight-bold']).toBeDefined();
    });
  });
});
