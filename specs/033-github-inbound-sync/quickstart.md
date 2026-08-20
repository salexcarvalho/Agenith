# Quickstart — GitHub Inbound Sync (033)

## Prerequisites
`make dev-up`; 016 connection + repo link (stubbed live); webhook secret set for the org.

## Scenario 1 — Mirror (US1)
Signed `issues.closed` for a linked task → 202; mirror shows closed; task domain untouched;
activity has the delivery id. PR/push/check events add ref items. Replay same delivery → 202,
zero new effects. Bad signature → 401, zero effects. Unlinked issue → 202, zero effects.

## Scenario 2 — Divergence (US2)
Issue closed + task not in last column → link diverged, badge visible. Human moves task to
last column → divergence clears.

## Scenario 3 — Auto-move (US3)
Default OFF: nothing moves. ON + AUTO policy: task moves to target column, recorded as sync.
ON + HUMAN_REQUIRED: approval request created, zero moves; approve → move happens on next
mirror read/event.

## Expected Outcome
`scripts/validate/run.py 033` green: 401 uniforme, guard de segredo sem conexão, defaults
OFF + validação + RBAC das sync-settings ao vivo; caminhos assinados (espelho, dedup,
divergência, auto-move) ficam nos testes de integração com payloads assinados pelo
TestClient — o segredo só pode ser definido numa conexão ativa, que exige chamada GitHub
real (mesmo split do check_016).
