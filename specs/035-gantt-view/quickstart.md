# Quickstart — Gantt View (035)

## Scenario 1 — Timeline (US1)
Board com task datada (progress 40), marco (datas iguais) e task sem datas → Gantt: barra com
40% de preenchimento, losango, seção "Sem cronograma". Board vazio → estado vazio orientando.

## Scenario 2 — Dependencies (US2)
A bloqueia B → GET /boards/{id}/dependencies retorna exatamente a aresta; linha de B mostra
"bloqueada por A". Aresta de outro board não aparece.

## Expected Outcome
`scripts/validate/run.py 035` verde (totalmente ao vivo).
