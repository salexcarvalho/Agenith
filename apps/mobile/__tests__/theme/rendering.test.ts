import { render, screen } from '@testing-library/react-native';
import React from 'react';
import { Text } from 'react-native';
import { ThemeProvider, useAppTheme } from '../../src/theme/ThemeProvider';

jest.mock('../../src/theme/colorScheme');
const { __setColorScheme } = jest.requireMock('../../src/theme/colorScheme') as typeof import('../../src/theme/__mocks__/colorScheme');

function ThemeHarness({ initialMode }: { initialMode: 'light' | 'dark' | 'system' }) {
  const theme = useAppTheme();
  React.useEffect(() => {
    theme.setMode(initialMode);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return React.createElement(Text, { testID: 'effective-theme' }, theme.effectiveTheme);
}

describe('theme parity (FR-009, SC-005)', () => {
  it('explicit dark preference renders the dark theme', async () => {
    await render(React.createElement(ThemeProvider, null, React.createElement(ThemeHarness, { initialMode: 'dark' })));
    expect(screen.getByTestId('effective-theme').props.children).toBe('dark');
  });

  it('explicit light preference renders the light theme', async () => {
    await render(React.createElement(ThemeProvider, null, React.createElement(ThemeHarness, { initialMode: 'light' })));
    expect(screen.getByTestId('effective-theme').props.children).toBe('light');
  });

  it('system preference follows the OS color scheme', async () => {
    __setColorScheme('dark');
    await render(React.createElement(ThemeProvider, null, React.createElement(ThemeHarness, { initialMode: 'system' })));
    expect(screen.getByTestId('effective-theme').props.children).toBe('dark');
  });
});
