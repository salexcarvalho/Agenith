# Feature Specification: Gantt View

**Feature Branch**: `035-gantt-view`
**Created**: 2026-08-20
**Status**: Draft
**Input**: Visão Gantt sobre as mesmas Tasks do board Kanban, lendo os campos de cronograma
(034) e as dependências (007). Somente leitura na linha do tempo nesta fase; edição continua
no detalhe da Task.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Linha do tempo do board (Priority: P1)

Um membro abre a visão Gantt de um board e vê cada Task com datas como uma barra na linha do
tempo (início→término), com preenchimento proporcional ao progresso; marcos aparecem como
losango na data. Tasks sem datas ficam numa lista "sem cronograma".

**Why this priority**: é a visão em si; entrega o valor temporal prometido pela 034.

**Independent Test**: board com 3 tasks (com datas, marco, sem datas) → Gantt renderiza barra,
losango e lista de sem-cronograma.

**Acceptance Scenarios**:

1. **Given** task com start 01/09 e due 10/09 e progress 40, **Then** barra cobre o intervalo
   com 40% preenchido e o título visível.
2. **Given** task milestone com datas iguais, **Then** losango na data, sem barra.
3. **Given** task sem datas, **Then** aparece na seção "Sem cronograma", fora da grade.
4. **Given** board sem nenhuma task com datas, **Then** estado vazio orienta a preencher o
   cronograma no detalhe da Task.

---

### User Story 2 - Dependências visíveis (Priority: P2)

Na linha da Task, o membro vê indicação de bloqueios (quantas tasks ela bloqueia / por quantas
é bloqueada), com os títulos acessíveis, para ler o encadeamento do plano.

**Why this priority**: dependências já existem (007); expô-las na visão temporal fecha a
leitura de plano sem criar editor novo.

**Independent Test**: A bloqueia B → linha de B indica "bloqueada por A"; endpoint em lote
retorna a aresta.

**Acceptance Scenarios**:

1. **Given** dependência A→B no board, **Then** leitura em lote do board retorna a aresta e a
   linha de B exibe o indicador com o título de A.
2. **Given** board sem dependências, **Then** nenhum indicador aparece.

---

### Edge Cases

- Task só com due_date (sem start): barra de 1 dia na data de término.
- Task só com start_date: barra de 1 dia no início.
- Intervalo do gráfico deriva do min(start)/max(due) das tasks com datas; padding de 1 dia.
- RBAC: mesma capacidade de leitura do board; sem rota nova de escrita.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Sistema DEVE expor leitura em lote das dependências de um board (arestas
  blocking→blocked restritas às tasks do board), com a mesma autorização da leitura do board.
- **FR-002**: Web DEVE oferecer visão Gantt por board acessível a partir do board, com barras
  (início→término), preenchimento por progresso, losango para marcos e seção "sem cronograma".
- **FR-003**: Visão é somente leitura; navegação da linha leva ao detalhe da Task.
- **FR-004**: Indicador de dependências por linha (bloqueada por / bloqueia) com títulos.
- **FR-005**: i18n pt-BR + en-US; estados vazio e de carregamento.

### Key Entities

- Nenhuma nova; leitura de Task (034) + TaskDependency (007).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Board com tasks datadas renderiza 100% delas como barra/losango corretos nos testes.
- **SC-002**: Endpoint de dependências em lote retorna exatamente as arestas do board (nem mais,
  nem menos) nos testes de integração.
- **SC-003**: Zero rotas de escrita novas; testes existentes de boards/tasks inalterados.

## Assumptions

- Sem zoom/scroll temporal nesta fase; escala diária calculada do intervalo das tasks.
- Sem arrastar barras (edição fica no detalhe da Task).
- Ordem das linhas: por coluna e posição (mesma do board).
