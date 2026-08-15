import { Redirect } from 'expo-router';
import React from 'react';
import { useAuth } from '../src/auth/AuthProvider';

// Entry redirect: Stack.Protected (root _layout.tsx) already gates which group is reachable —
// this just picks that group's default screen so "/" itself resolves to something.
export default function Index() {
  const { status } = useAuth();
  if (status === 'signedIn') return <Redirect href="/organizations" />;
  return <Redirect href="/sign-in" />;
}
