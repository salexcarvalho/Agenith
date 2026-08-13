# Mobile Architecture

## Stack

React Native + Expo + Expo Router (final package versions are selected during the mobile foundation spec).

## First-release capabilities

- auth/session;
- organizations/workspaces/projects;
- project overview;
- ideas;
- tasks;
- board/card movement;
- comments;
- approvals;
- AI assistance;
- notification inbox and push;
- agent run summaries.

## Web-first capability

The complete spatial brainstorm canvas is Web-first. Mobile receives a simplified list/card/editor experience until a dedicated mobile canvas spec justifies the complexity.

## Shared contracts

Mobile consumes the same versioned API contracts as Web. Do not duplicate business rules in the app.
