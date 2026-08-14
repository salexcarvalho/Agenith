export interface PreferencesResponse {
  locale: string;
  theme: string;
}

export interface PreferencesRequest {
  locale?: string;
  theme?: string;
}

export async function getPreferences(): Promise<PreferencesResponse> {
  const response = await fetch('/users/me/preferences', {
    method: 'GET',
    credentials: 'include',
  });

  if (!response.ok) {
    throw new Error(`Failed to get preferences: ${response.statusText}`);
  }

  return response.json();
}

export async function updatePreferences(req: PreferencesRequest): Promise<PreferencesResponse> {
  const response = await fetch('/users/me/preferences', {
    method: 'PUT',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(req),
  });

  if (!response.ok) {
    throw new Error(`Failed to update preferences: ${response.statusText}`);
  }

  return response.json();
}
