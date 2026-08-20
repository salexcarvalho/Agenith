# Feature Specification: GitHub Inbound Sync

**Feature Branch**: `033-github-inbound-sync`
**Created**: 2026-08-20
**Status**: Draft
**Input**: Inbound GitHub synchronization: webhooks trazendo estado de issues, PRs, commits e
checks para o Agenith como estado espelhado dos vínculos existentes, com regras de conflito do
ADR-0014 (reflexo, não escrita; divergência visível; movimento automático opt-in via 013).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Estado espelhado da issue no Kanban (Priority: P1)

Um membro do projeto vê, na Task vinculada a uma issue do GitHub, o estado real da issue
(aberta/fechada), PRs e commits que a referenciam e o status dos checks — atualizado por
webhooks, sem precisar abrir o GitHub.

**Why this priority**: é o valor central da feature — o Kanban de execução reflete a realidade
do repositório; tudo o mais (divergência, auto-move) depende deste espelho existir.

**Independent Test**: entregar um evento de webhook assinado para uma Task vinculada e verificar
o estado espelhado no detalhe da Task; nenhum campo de domínio da Task muda.

**Acceptance Scenarios**:

1. **Given** uma Task com issue vinculada, **When** chega webhook `issues.closed` assinado,
   **Then** o vínculo passa a exibir estado `closed` e o evento aparece na atividade da Task;
   título/descrição/coluna da Task permanecem intactos.
2. **Given** uma Task com issue vinculada, **When** chega webhook de PR que referencia a issue
   (`pull_request.opened`/`closed` com corpo/branch citando a issue) ou push com commits citando
   a issue, **Then** o vínculo lista o PR/commits com URL e estado.
3. **Given** um webhook com assinatura inválida, **When** entregue, **Then** é rejeitado e nada
   é registrado.
4. **Given** o mesmo delivery id entregue duas vezes, **When** reprocessado, **Then** o efeito
   não duplica (idempotência).

---

### User Story 2 - Divergência visível e resolução humana (Priority: P2)

Quando o estado do GitHub contradiz o estado da Task (issue fechada, Task fora da coluna
configurada como final), o membro vê a marcação de divergência na Task/board e resolve pela
ação humana existente (mover a Task) — o sistema nunca resolve sozinho.

**Why this priority**: torna o conflito do ADR-0014 operável; sem isso o espelho confunde em
vez de ajudar.

**Independent Test**: fechar a issue via webhook com a Task numa coluna não-final e verificar
o indicador `diverged`; mover a Task manualmente limpa a divergência.

**Acceptance Scenarios**:

1. **Given** issue espelhada como `closed` e Task em coluna não-final, **Then** o vínculo é
   marcado `diverged` e a UI da Task indica a divergência.
2. **Given** vínculo `diverged`, **When** um humano move a Task para a coluna final,
   **Then** a divergência é limpa.
3. **Given** issue `open` e Task em qualquer coluna, **Then** não há divergência.

---

### User Story 3 - Movimento automático opt-in sob política 013 (Priority: P3)

Um admin do projeto liga `auto_move_on_issue_close` escolhendo a coluna de destino. Com a
política INTERNAL_WRITE em AUTO, o fechamento de issue move a Task e registra a ação como
efeito do sistema; com HUMAN_REQUIRED, cria uma approval request e nada se move até aprovação.

**Why this priority**: conveniência sobre o espelho; padrão desligado por Constituição II/III.

**Independent Test**: ligar o ajuste, entregar `issues.closed` e verificar movimento (AUTO) ou
approval request pendente sem movimento (HUMAN_REQUIRED).

**Acceptance Scenarios**:

1. **Given** ajuste desligado (padrão), **When** issue fecha, **Then** nada se move (só espelho
   + possível divergência).
2. **Given** ajuste ligado + política AUTO, **When** issue fecha, **Then** Task move para a
   coluna configurada e a atividade registra o movimento como sincronização automática.
3. **Given** ajuste ligado + política HUMAN_REQUIRED, **When** issue fecha, **Then** surge
   approval request; aprovar executa o movimento; rejeitar mantém a Task e a divergência.

---

### Edge Cases

- Webhook para issue sem vínculo com Task do projeto: ignorado silenciosamente (202), sem log de erro.
- Evento fora de ordem (reabertura chegando após fechamento antigo): o estado espelhado segue o
  evento mais recente por timestamp do GitHub; eventos mais antigos que o estado atual são descartados.
- Coluna de destino do auto-move removida depois de configurada: ajuste é tratado como desligado
  e a divergência aparece normalmente.
- Repositório desvinculado do projeto: webhooks subsequentes para ele são ignorados.
- Payload de evento não suportado (ex.: `issues.labeled`): aceito (202) e descartado.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O sistema DEVE expor um endpoint público de webhook por organização que valide a
  assinatura HMAC (`X-Hub-Signature-256`) com segredo armazenado de forma cifrada; assinatura
  inválida é rejeitada sem efeito.
- **FR-002**: O sistema DEVE deduplicar entregas por `X-GitHub-Delivery`; reentrega não duplica efeito.
- **FR-003**: Eventos `issues` (opened/closed/reopened) DEVEM atualizar o estado espelhado do
  vínculo issue↔Task; nenhum campo de domínio da Task é alterado (ADR-0014 §1).
- **FR-004**: Eventos de PR e push que referenciam a issue vinculada DEVEM ser registrados como
  itens espelhados (tipo, número/sha, URL, estado) consultáveis a partir da Task.
- **FR-005**: Status de checks do PR espelhado DEVE ser refletido (pending/success/failure).
- **FR-006**: O sistema DEVE marcar o vínculo como `diverged` quando issue espelhada está
  `closed` e a Task não está na coluna final configurada do board; mover a Task limpa a marca.
- **FR-007**: Todo evento aplicado DEVE gerar entrada de atividade auditável na Task (evento,
  delivery id, resultado).
- **FR-008**: O ajuste `auto_move_on_issue_close` (por projeto, padrão OFF, coluna de destino
  configurável) DEVE, quando ligado, tratar o movimento como INTERNAL_WRITE do 013: AUTO move e
  registra; HUMAN_REQUIRED cria approval request e só move após aprovação (ADR-0014 §3).
- **FR-009**: Webhooks para issues/repositórios sem vínculo DEVEM retornar 202 sem efeito.
- **FR-010**: A UI da Task DEVE exibir o espelho (estado da issue, PRs, commits, checks) e o
  indicador de divergência em pt-BR e en-US.

### Key Entities

- **WebhookDelivery**: registro idempotente de entrega (delivery id, evento, recebido em, resultado).
- **GithubMirror (extensão de task_github_refs)**: estado espelhado da issue (open/closed,
  atualizado em), flag `diverged`.
- **GithubRefItem**: PR/commit/check espelhado vinculado ao ref (tipo, identificador, URL, estado).
- **ProjectSyncSettings**: `auto_move_on_issue_close` + coluna de destino, por projeto.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Um evento assinado e vinculado reflete no espelho da Task em até 5s do
  processamento, sem alterar nenhum campo de domínio da Task.
- **SC-002**: Reentrega do mesmo delivery id produz zero efeitos adicionais (contagem de
  atividade e estado inalterados).
- **SC-003**: 100% dos cenários de divergência do US2 exibem o indicador e são resolvíveis por
  ação humana existente, sem endpoint novo de "resolver".
- **SC-004**: Com HUMAN_REQUIRED, zero movimentos de Task ocorrem antes da aprovação (verificável
  por teste de política).
- **SC-005**: Assinatura inválida nunca gera efeito (0 registros) e não vaza existência de
  recurso (resposta uniforme).

## Assumptions

- O segredo do webhook é configurado por organização junto à conexão GitHub existente (016).
- "Coluna final" é a última coluna do board por posição, salvo configuração explícita do auto-move.
- Correlação PR/commit→issue usa referências textuais padrão do GitHub (`#N`, URLs) presentes no
  payload; não há chamada outbound para enriquecer dados nesta fase.
- Fechamento de issue ao mover Task (sentido Agenith→GitHub) permanece fora de escopo (ADR-0014).
