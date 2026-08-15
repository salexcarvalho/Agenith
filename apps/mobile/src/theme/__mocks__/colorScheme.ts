import { useEffect, useState } from 'react';

let current: 'light' | 'dark' | null = 'light';
const listeners = new Set<(scheme: 'light' | 'dark' | null) => void>();

export function useColorScheme() {
  const [scheme, setScheme] = useState(current);
  useEffect(() => {
    listeners.add(setScheme);
    return () => {
      listeners.delete(setScheme);
    };
  }, []);
  return scheme;
}

export function __setColorScheme(scheme: 'light' | 'dark' | null) {
  current = scheme;
  listeners.forEach((listener) => listener(current));
}
