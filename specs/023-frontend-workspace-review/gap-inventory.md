# Frontend gap inventory after feature 023

This inventory satisfies FR-015. It names architecture/spec capabilities that still lack a
complete web surface after the workspace review; it does not imply that they belong in the
project navigation.

## Confirmed gaps

- **None of the three gaps originally found by feature 023 remain.** Feature 024 added a
  membership-protected Workspace→Organization resolver and composed `ConnectionPanel` in the
  organization administration surface; added complete Task detail hosting GitHub draft/status;
  and added Board/column/Task authoring. Their original text is preserved in git history and in
  feature 024's evidence baseline rather than left here as stale product truth.

## Intentionally outside this project workspace surface

- Organization AI administration (`ai-admin/*`, specs 010/011) is now a separate administration
  route. Project members still use Runs as the single project-facing AI surface.
- Mobile-specific navigation and interaction surfaces from specs 018–020 are not duplicated as
  web navigation items unless a web workflow is separately specified.
