# Tasks: OpenRouter + Model Policy

## Phase 1: US1 — OpenRouter
- [X] T001 [US1] Registry +openrouter (sk-or-) in apps/api/src/agenith/ai/domain/provider_registry.py
- [X] T002 [US1] openrouter_adapter.py + gateway map entry in apps/api/src/agenith/ai/domain/
- [X] T003 [P] [US1] Tests: key format + gateway invocation via MockTransport in apps/api/tests/ai/test_openrouter.py

## Phase 2: US2 — Policy
- [X] T004 Migration 0029: workspace_model_policies + agent_model_overrides in apps/api/migrations/versions/
- [X] T005 Models + policy repository in apps/api/src/agenith/ai/infrastructure/
- [X] T006 [US2] model_policy.py get/update with FR-003 validation + routes GET/PUT /workspaces/{id}/ai/model-policy in apps/api/src/agenith/ai/
- [X] T007 [US2] resolve_model_for_agent (override→default→first-enabled, fail-safe) + fallback pair in apps/api/src/agenith/agents/application/resolve_model.py & start_run.py
- [X] T008 [US2] Fallback single retry recorded on the step in apps/api/src/agenith/agents/application/execute_step.py
- [X] T009 [P] [US2] Tests: policy CRUD+validation, resolution order, fallback exactly-once, fail-safe in apps/api/tests/ai/test_model_policy.py & tests/agents/test_model_fallback.py
- [ ] T010 [US2] Web: ModelPolicyPanel in AI settings + i18n in apps/web/src/features/ai/settings/
- [ ] T011 [P] [US2] Web tests in apps/web/tests/ai/ModelPolicy.test.tsx

## Phase 3: Polish
- [ ] T012 [P] check_038_model_policy.py registered in scripts/validate/run.py
- [ ] T013 Full gates + quickstart
