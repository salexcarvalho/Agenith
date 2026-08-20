# Feature Specification: OpenRouter + Model Policy

**Feature Branch**: `038-openrouter-model-policy`
**Created**: 2026-08-20
**Status**: Draft
**Input**: (1) OpenRouter como provedor adicional do catálogo (010/011) — só entrada no
registro + adapter, Constituição VII; (2) política de modelos por workspace: modelo padrão,
modelo de fallback e overrides por agente, respeitando o catálogo administrado (invariante:
usuários só escolhem modelos habilitados pelo admin).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - OpenRouter no catálogo (Priority: P1)

Um admin de organização cadastra credencial OpenRouter (formato `sk-or-...`), registra modelos
e os habilita; o gateway invoca OpenRouter como qualquer outro provedor, com uso/custo
registrados.

**Independent Test**: credencial formato-validada; invocação via gateway com transporte
stubado retorna resposta normalizada + usage record.

**Acceptance Scenarios**:

1. **Given** chave `sk-or-...`, **When** cadastrada, **Then** aceita; formato inválido rejeitado.
2. **Given** modelo OpenRouter habilitado, **When** gateway invoca, **Then** resposta
   normalizada e uso registrado, igual aos demais provedores.

---

### User Story 2 - Política de modelos do workspace (Priority: P1)

Um admin do workspace define: modelo padrão (usado por runs de agentes), fallback (tentado uma
vez quando a chamada com o padrão falha) e overrides por agente (agente X usa modelo Y).
Somente entradas habilitadas do catálogo efetivo são elegíveis.

**Independent Test**: PUT da política; run de agente usa override>padrão; falha do padrão com
fallback configurado → uma retentativa com fallback, registrada no run.

**Acceptance Scenarios**:

1. **Given** política com padrão B (catálogo tem A,B), **Then** run usa B (não mais "primeira
   entrada").
2. **Given** override do agente X para C, **Then** run do X usa C; outros agentes usam o padrão.
3. **Given** fallback D e provedor do padrão falhando, **Then** exatamente uma retentativa com
   D; passo do run registra que o fallback foi usado; sucesso do fallback = run completo.
4. **Given** entrada desabilitada/inexistente na política, **Then** PUT rejeitado
   (`entry_not_eligible`).
5. **Given** sem política, **Then** comportamento atual (primeira entrada habilitada) permanece.

---

### Edge Cases

- Fallback igual ao padrão: aceito, mas não gera segunda tentativa.
- Entrada da política desabilitada depois: resolução ignora a política inválida e cai no
  comportamento padrão (fail-safe, sem crash).
- Override para agente desconhecido: rejeitado.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Registro de provedores ganha `openrouter` (formato `sk-or-`) e adapter próprio
  atrás da mesma porta normalizada; nenhum outro provedor alterado.
- **FR-002**: Política por workspace: default_entry, fallback_entry (opcional), overrides
  por agente (map agent_id→entry). CRUD via GET/PUT, capacidade AI_OVERRIDE_MANAGE.
- **FR-003**: Validação: toda entrada referenciada deve estar no catálogo efetivo e habilitada;
  agente do override deve existir no catálogo de agentes.
- **FR-004**: Resolução de modelo do run: override do agente → default da política → primeira
  entrada habilitada (compatibilidade). Fallback: uma única retentativa quando a invocação
  primária falha, registrada de forma auditável no passo do run.
- **FR-005**: UI de settings de IA expõe a política (padrão, fallback, overrides) em
  pt-BR/en-US, listando apenas entradas habilitadas.

### Key Entities

- **WorkspaceModelPolicy**: workspace único, default_entry_id, fallback_entry_id?.
- **AgentModelOverride**: (workspace, agent_id) único → entry_id.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Suite 010/011 existente inalterada e verde com o provedor novo adicionado.
- **SC-002**: Cenários 1-5 do US2 cobertos por testes; retentativa de fallback ocorre no
  máximo uma vez (contagem de chamadas verificada).
- **SC-003**: Política inválida nunca derruba um run (fail-safe testado).

## Assumptions

- Fallback aplica-se a runs de agentes (012) — único caminho de invocação em produção hoje.
- Sem prioridade de custo/latência nesta fase; fallback é explícito, não automático por saúde.
