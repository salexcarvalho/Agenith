# Feature Specification: Guest Scoped Invite

**Feature Branch**: `037-guest-scoped-invite`
**Created**: 2026-08-20
**Status**: Draft
**Input**: Papel GUEST de projeto, concedido pelo fluxo de convite existente (027), com escopo
restrito ao brainstorm (ADR-0015): ver board, criar/editar cartões, comentar ideias. Todo o
resto negado fail-closed.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Convidar um guest para o brainstorm (Priority: P1)

Um PROJECT_MANAGER propõe convite com papel GUEST; após aprovação (027), o convidado acessa o
projeto vendo apenas o brainstorm: cria cartões, edita cartões e comenta ideias.

**Independent Test**: convite GUEST completo → guest cria cartão com sucesso; capacidade
verificada na matriz.

**Acceptance Scenarios**:

1. **Given** convite GUEST aprovado, **When** guest abre o brainstorm, **Then** vê o board e
   cria cartão.
2. **Given** guest, **When** comenta uma ideia, **Then** comentário aceito.
3. **Given** seletor de papel na UI de membros/convites, **Then** GUEST é opção.

---

### User Story 2 - Tudo o mais negado (Priority: P1)

O guest não vê nem opera boards/tasks, arquivos, agentes, aprovações, memória, SpecKit,
GitHub ou settings — respostas de não-enumeração (404/403) idênticas às de quem não tem a
capacidade.

**Independent Test**: bateria de negações sobre as superfícies principais.

**Acceptance Scenarios**:

1. **Given** guest, **When** tenta criar board/task, listar arquivos, iniciar run, decidir
   aprovação, gerenciar memória ou criar issue GitHub, **Then** negado fail-closed.
2. **Given** guest, **When** tenta transicionar/criar/arquivar ideia, **Then** negado
   (só comentário é permitido).
3. **Given** reatribuição de papel GUEST→MEMBER (fluxo 004 existente), **Then** acessos de
   MEMBER passam a valer (elevação é decisão humana normal).

---

### Edge Cases

- Matriz fail-closed: capacidade nova futura não concedida a GUEST por omissão.
- Guest não pode propor/aprovar convites nem ver governança.
- Contagem de membros/listagens continuam incluindo o guest (é membro do projeto, papel restrito).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Novo papel de projeto GUEST aceito em convites (027) e reatribuição (004), com
  persistência e auditoria idênticas aos demais papéis.
- **FR-002**: Matriz concede a GUEST exatamente: brainstorm:view, brainstorm:card:create,
  brainstorm:card:edit, idea:comment (ADR-0015 §2-§3). Nada mais.
- **FR-003**: Superfícies não concedidas respondem com o mesmo contrato de negação já usado
  (404 não-enumeração ou 403 conforme a rota).
- **FR-004**: UI: GUEST nos seletores de papel de convite/atribuição (pt-BR/en-US usam o
  próprio identificador, como os demais papéis).

### Key Entities

- **ProjectRole (extensão)**: +GUEST (ALTER TYPE aditivo).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Testes de matriz cobrem permitido (4 capacidades) e negado (amostra de todas as
  demais) para GUEST.
- **SC-002**: Fluxo de convite GUEST end-to-end passa; bateria de negação integração passa.
- **SC-003**: Nenhum teste existente de RBAC/027 alterado além de aditivos.

## Assumptions

- Edição restrita a cartões próprios fica para iteração futura (ADR-0015).
- Sem quota/expiração específica de guest nesta fase; revogação usa o fluxo 004 existente.
