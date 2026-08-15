import React from 'react';
import { Text } from 'react-native';

// Minimal expo-router mock for unit-testing leaf screens directly (not through real file-based
// routing) — tests set params via __setMockParams before rendering a screen.
let mockParams: Record<string, string> = {};

export function __setMockParams(params: Record<string, string>) {
  mockParams = params;
}

export function useLocalSearchParams<T>(): T {
  return mockParams as unknown as T;
}

export function Link({ href, asChild, children }: { href: unknown; asChild?: boolean; children: React.ReactNode }) {
  const target = typeof href === 'string' ? href : JSON.stringify(href);
  if (asChild && React.isValidElement(children)) {
    return React.cloneElement(children as React.ReactElement<{ accessibilityHint?: string }>, { accessibilityHint: target });
  }
  return <Text accessibilityHint={target}>{children}</Text>;
}

export function Redirect({ href }: { href: string }) {
  return <Text testID="redirect">{href}</Text>;
}

function PassThrough({ children }: { children?: React.ReactNode }) {
  return <>{children}</>;
}

export const Stack = Object.assign(PassThrough, {
  Screen: PassThrough,
  Protected: PassThrough,
});
