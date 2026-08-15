export interface SwitcherProject {
  id: string;
  name: string;
  workspace_id: string;
  workspace_name: string;
  organization_id: string;
  organization_name: string;
}

export async function fetchProjectSwitcher(): Promise<SwitcherProject[]> {
  const response = await fetch('/projects/switcher', { credentials: 'include' });

  if (!response.ok) {
    throw new Error(`Failed to fetch project switcher: ${response.statusText}`);
  }

  const body = await response.json();
  return body.projects;
}
