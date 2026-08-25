# Feature 021 — quickstart drill, 2026-08-23

Execução de T045 (`tasks.md:150`): os quatro cenários do `quickstart.md`, com o profile
`observability` desligado e ligado, contra a stack local do Compose.

## Como foi executado

- Cenários 1 e 3 (profile desligado): `python3 scripts/validate/run.py 021` →
  `check_021_observability.py`, **18 passed, 0 failed**. Passa a rodar em toda execução do harness.
- Cenários 2 e 4 (profile ligado): `python3 scripts/validate/drill_021_observability.py` →
  **15 passed, 0 failed**, incluindo o teardown.

## Defeitos encontrados e corrigidos

### 1. O log de acesso vazava dado pessoal (FR-009)

O único log por requisição era o do uvicorn, que **não passa pela cadeia de processadores do
`agenith.logging`**: sem correlation id, texto puro mesmo em produção (contra FR-001) e sem
`redact_log_event`. Ele imprimia a linha de requisição inteira, query string incluída — então
`GET /projects/{id}/invitations/lookup?email=…` colocava endereços de e-mail em claro no log.
Verificado no stream real:

```
INFO: 192.168.65.1:49672 - "GET /projects/…/invitations/lookup?email=t27email-…@example.com HTTP/1.1" 200 OK
```

Corrigido: `CorrelationIdMiddleware` emite `http_request` (método, **path sem query**, status,
duração) via structlog, e o uvicorn sobe com `--no-access-log` nos dois Dockerfiles. Regressão em
`apps/api/tests/observability/test_access_log.py` (3 testes) e no check vivo.

### 2. O profile não subia — dois containers morriam no start

- `grafana/tempo` chegou na 3.0 e rejeita o bloco `compactor`:
  `failed to parse configFile /etc/tempo.yaml: field compactor not found in type app.Config`.
- `opentelemetry-collector-contrib` 0.159 removeu o exporter `loki`:
  `'exporters' unknown type: "loki"`.

Ambos são drift de `:latest`. Corrigido o `tempo.yaml` (sem `compactor`, retenção padrão) e o
`otel-collector-config.yml` (exporter `otlphttp/loki` apontando para `http://loki:3100/otlp`, o
caminho suportado desde o Loki 3.0). **Todas as sete imagens do profile foram pinadas** nas
versões verificadas nesta execução — a mesma razão pela qual a 022 exige artefatos versionados.

### 3. O comando do quickstart derruba a stack de desenvolvimento

`docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile observability up`
reconcilia **todos** os serviços dos arquivos informados: rodado sobre uma stack de `make dev-up`,
ele recria api/web/postgres sem o overlay de dev e as portas publicadas somem — a stack fica
inacessível do host. Descoberto na primeira execução do drill, que derrubou a própria stack.
O cabeçalho do `docker-compose.observability.yml` agora documenta a forma correta.

## Versões pinadas nesta execução

| Serviço | Imagem |
|---|---|
| otel-collector | `otel/opentelemetry-collector-contrib:0.159.0` |
| prometheus | `prom/prometheus:v3.14.0` |
| grafana | `grafana/grafana:13.2.0` |
| loki | `grafana/loki:3.7.6` |
| tempo | `grafana/tempo:3.0.0` |
| postgres-exporter | `prometheuscommunity/postgres-exporter:v0.17.1` |
| redis-exporter | `oliver006/redis_exporter:v1.89.0` |

## O que ficou fora

Cenário 2 passo 5 (correlacionar a execução de um AgentRun no Grafana) não foi verificado pela
interface do Grafana. A correlação em si é asserida em
`apps/api/tests/observability/test_agentrun_correlation.py`; o que falta é a inspeção visual.
