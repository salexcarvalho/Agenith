export interface SwitcherProject {
  id: string;
  name: string;
  workspace_id: string;
  visibility: string;
}

export async function fetchProjectSwitcher(): Promise<SwitcherProject[]> {
  const response = await fetch('/projects/switcher', { credentials: 'include' });

  if (!response.ok) {
    throw new Error(`Failed to fetch project switcher: ${response.statusText}`);
  }

  return response.json();
}
