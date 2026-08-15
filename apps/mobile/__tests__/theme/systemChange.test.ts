import { act, render, screen } from '@testing-library/react-native';
import React from 'react';
import { Text } from 'react-native';
import { ThemeProvider, useAppTheme } from '../../src/theme/ThemeProvider';

jest.mock('../../src/theme/colorScheme');
const { __setColorScheme } = jest.requireMock('../../src/theme/colorScheme') as typeof import('../../src/theme/__mocks__/colorScheme');

function SystemThemeHarness() {
  const { effectiveTheme } = useAppTheme();
  return React.createElement(Text, { testID: 'effective-theme' }, effectiveTheme);
}

describe('OS theme change while running reflects without restart (Edge Cases)', () => {
  it('switching the OS scheme updates the rendered theme for a "system"-mode account', async () => {
    __setColorScheme('light');

    await render(React.createElement(ThemeProvider, null, React.createElement(SystemThemeHarness)));
    expect(screen.getByTestId('effective-theme').props.children).toBe('light');

    await act(() => __setColorScheme('dark'));
    expect(screen.getByTestId('effective-theme').props.children).toBe('dark');
  });
});
