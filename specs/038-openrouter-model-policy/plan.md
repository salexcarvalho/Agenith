# Implementation Plan: OpenRouter + Model Policy

**Branch**: `038-openrouter-model-policy` (from main) | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary
Provider add per Constitution VII (registry entry + OpenRouter adapter on the OpenAI-compatible
endpoint). Workspace model policy (default/fallback/per-agent) as two additive tables; run
model resolution becomes override → policy default → first-enabled; fallback is one recorded
retry inside the agent step when the primary invocation fails.

## Technical Context
Migration 0029 (down_revision 0021, re-point note): workspace_model_policies,
agent_model_overrides (FKs to ai_model_catalog_entries). Routes GET/PUT
/workspaces/{id}/ai/model-policy (AI_OVERRIDE_MANAGE). resolve_model_for_agent in
agents/application/resolve_model.py; fallback pair threaded into execute_steps; step
description carries "(fallback model used: ...)" for auditability (XII).

## Constitution Check
VII PASS (adapter-only provider add). X PASS (additive). XII PASS (fallback recorded on the
step; usage records unchanged). XIII PASS (settings UI i18n). Invariant "admin-managed
catalog only" enforced by FR-003 validation. No violations.

## Project Structure
```
apps/api/migrations/versions/0029_model_policy.py
apps/api/src/agenith/ai/domain/provider_registry.py          # +openrouter
apps/api/src/agenith/ai/domain/adapters/openrouter_adapter.py
apps/api/src/agenith/ai/domain/gateway.py                    # +adapter entry
apps/api/src/agenith/ai/infrastructure/models.py|repository.py  # +2 models + policy repo
apps/api/src/agenith/ai/application/model_policy.py          # get/update + validation
apps/api/src/agenith/ai/api/router.py                        # +2 routes
apps/api/src/agenith/agents/application/resolve_model.py     # resolve_model_for_agent
apps/api/src/agenith/agents/application/execute_step.py      # fallback retry
apps/web/src/features/ai/settings/ModelPolicyPanel.tsx
scripts/validate/check_038_model_policy.py
```

## Complexity Tracking
*(empty)*
