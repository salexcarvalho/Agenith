# Feature Specification: Task Schedule Fields

**Feature Branch**: `034-task-schedule-fields`
**Created**: 2026-08-20
**Status**: Draft
**Input**: Campos aditivos de cronograma na Task (start_date, due_date já existente, estimativa,
marco, progresso) para habilitar a visão Gantt (035) sem tocar no domínio Kanban existente.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Planejar datas e esforço da Task (Priority: P1)

Um membro do projeto define, no detalhe da Task, data de início, estimativa em dias e marca a
Task como marco (milestone); a data de fim já existe (due_date). Os campos são opcionais e não
mudam nenhum comportamento do Kanban.

**Why this priority**: é a base de dados do Gantt (035); sem campos não há visão temporal.

**Independent Test**: PATCH da Task com os novos campos e leitura de volta; board/movimentos
continuam idênticos.

**Acceptance Scenarios**:

1. **Given** uma Task, **When** PATCH com `start_date`, `estimate_days`, `milestone`,
   **Then** o detalhe reflete os valores e `updated_at` avança.
2. **Given** `start_date` posterior à `due_date`, **When** PATCH, **Then** rejeitado com erro
   claro (`invalid_schedule`).
3. **Given** Task sem campos preenchidos, **Then** detalhe retorna null/false/0 — nenhum campo
   é obrigatório.

---

### User Story 2 - Acompanhar progresso (Priority: P2)

Um membro atualiza o percentual de progresso (0–100) da Task manualmente; o valor aparece no
detalhe e alimenta a barra do Gantt.

**Why this priority**: leitura de andamento no Gantt; independente do fluxo de colunas.

**Independent Test**: PATCH progress=60 → detalhe 60; valores fora de 0–100 rejeitados.

**Acceptance Scenarios**:

1. **Given** uma Task, **When** PATCH `progress: 60`, **Then** detalhe mostra 60.
2. **When** PATCH `progress: 101` ou negativo, **Then** 422.
3. **Given** Task movida para a última coluna do board, **Then** progresso NÃO muda sozinho
   (sem automação implícita; Constituição II).

---

### Edge Cases

- `estimate_days` zero ou negativo → 422 (mínimo 0.5, passo livre).
- Remover valor (null explícito) limpa o campo.
- `milestone` é flag visual; não altera validação de datas (marco pode ter início=fim).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Task DEVE aceitar `start_date` (data, opcional), `estimate_days` (decimal > 0,
  opcional), `milestone` (booleano, padrão false) e `progress` (inteiro 0–100, padrão 0),
  editáveis via atualização existente da Task e visíveis em toda leitura de Task.
- **FR-002**: `start_date` > `due_date` (quando ambas presentes) DEVE ser rejeitado com
  `invalid_schedule`; a validação vale nos dois sentidos (editar qualquer uma das duas).
- **FR-003**: Campos são aditivos: nenhuma mudança em movimento, WIP, ordenação ou RBAC
  existentes; capacidade de edição é a mesma da edição de Task.
- **FR-004**: UI do detalhe da Task DEVE expor os campos (pt-BR + en-US), incluindo limpar.
- **FR-005**: Nenhuma automação altera esses campos (sem progresso automático por coluna).

### Key Entities

- **Task (extensão aditiva)**: +start_date, +estimate_days, +milestone, +progress.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: PATCH + GET refletem os 4 campos em 100% dos casos de teste, sem regressão nos
  testes existentes de tasks.
- **SC-002**: 100% das combinações inválidas (start>due, progress fora de 0–100,
  estimate ≤ 0) rejeitadas com código claro.
- **SC-003**: Board e movimentos permanecem byte-idênticos nos testes existentes (nenhum teste
  de 007 alterado além de aditivos).

## Assumptions

- `due_date` existente permanece o "fim"; não se cria end_date paralela.
- Progresso é manual nesta fase (035 apenas lê).
- Dependências (007) continuam sendo a fonte de ligações para o Gantt; nada novo aqui.
