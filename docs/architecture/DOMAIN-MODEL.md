# Domain Model

## Core aggregate relationships

```mermaid
erDiagram
  ORGANIZATION ||--o{ WORKSPACE : contains
  WORKSPACE ||--o{ PROJECT : contains
  USER ||--o{ ORGANIZATION_MEMBER : belongs
  USER ||--o{ WORKSPACE_MEMBER : belongs
  USER ||--o{ PROJECT_MEMBER : belongs
  PROJECT ||--o{ IDEA : has
  PROJECT ||--o{ BOARD : has
  BOARD ||--o{ BOARD_COLUMN : has
  PROJECT ||--o{ TASK : has
  PROJECT ||--o{ AGENT_RUN : scopes
  AGENT_RUN ||--o{ AGENT_RUN_STEP : has
  AGENT_RUN ||--o{ APPROVAL : requests
  AGENT_RUN ||--o{ ARTIFACT : produces
  PROJECT ||--o{ INTEGRATION_CONNECTION : connects
```

## Identity/Tenancy

- User
- UserSession
- Organization
- OrganizationMember
- Workspace
- WorkspaceMember
- Project
- ProjectMember
- ProjectInvitation

## Work management

- BrainstormBoard/Canvas
- BrainstormNode
- BrainstormEdge
- Idea
- Board
- BoardColumn
- Task
- TaskAssignee
- TaskDependency
- Checklist/ChecklistItem
- Comment
- Attachment

## AI/Agentic

- AIProviderCredential
- AIModelCatalogEntry
- AIUsageRecord
- AgentDefinition
- SkillDefinition
- AgentSkillAssignment
- AgentRun
- AgentRunStep
- AgentArtifact
- ApprovalRequest
- ApprovalDecision
- ProjectMemoryEntry / MemoryReference

## Integrations

- IntegrationConnection
- ProjectRepository
- ExternalItemLink
- ExternalSyncAttempt

## Notifications

- Notification
- NotificationPreference
- DeviceRegistration
- DeliveryAttempt

## Audit

- AuditEvent
- ActivityEvent

### Design note

Audit events and activity events are related but not identical: audit is authoritative/security-oriented; activity is user-facing chronology.
