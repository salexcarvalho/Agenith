# Approval Engine

## Autonomy levels

| Level | Meaning |
|---|---|
| READ_ONLY | analysis only; no mutation |
| AUTO | low-risk internal operation may execute automatically |
| SUPERVISED | workflow may progress but stops at configured gates |
| HUMAN_REQUIRED | action cannot execute until an eligible human approves |

## Risk classes

- READ
- GENERATE
- INTERNAL_WRITE
- EXTERNAL_WRITE
- DESTRUCTIVE
- SECURITY_SENSITIVE

## Default policy examples

| Action | Default |
|---|---|
| validate idea | AUTO |
| suggest title/description | AUTO |
| generate draft artifact | AUTO |
| save explicitly requested internal draft | SUPERVISED |
| publish GitHub Issue | SUPERVISED/HUMAN_REQUIRED by project policy |
| change integration credentials | HUMAN_REQUIRED |
| delete project/data | HUMAN_REQUIRED |
| cross-project memory access | HUMAN_REQUIRED or explicit standing policy |

## Domain flow

```text
Action requested
  -> resolve user/project capability
  -> classify action risk
  -> resolve policy
  -> create AgentRun step
  -> if approval needed: create ApprovalRequest
  -> eligible human decides
  -> execute idempotent side effect
  -> persist result + AuditEvent
```

## Multi-approval

Data model supports required approval count and eligible approver policy. First release defaults to one approval.

## Security invariant

A model/agent recommendation can never grant approval to itself.
