# Feature Specification: Commit Before Response

**Feature Branch**: `044-commit-before-response`

**Created**: 2026-08-23

**Status**: Draft

**Input**: User description: "Nenhuma resposta 2xx da API pode ser entregue ao cliente antes do commit da transação que ela afirma ter feito. `get_db` commita no teardown da dependência `yield` do FastAPI, e esse teardown roda depois de a resposta ser entregue. Medido: 25 de 25 amostras com a linha só visível +0,7 a +3,3 ms DEPOIS de o cliente já ter o 200. Sintoma: `POST /auth/verify-email` responde 200 e um login imediato é recusado com `email_not_verified`. Atinge todos os ~150 endpoints mutantes. Precisa preservar o comportamento hoje deliberado em `HTTPException`. Mudança de arquitetura: exige ADR."

## Context: the measured defect

Esta feature não parte de uma hipótese. Em 2026-08-23 a ordenação foi medida com um poller de 2 ms
numa conexão de banco persistente, observando a linha enquanto a chamada HTTP corria
(`scripts/validate/g11_commit_timing_probe.py`):

```
samples=25 visible_after_response=25
min=+0.7ms median=+2.1ms max=+3.3ms
```

**25 de 25**: o dado gravado só ficou visível *depois* de o cliente já ter recebido
`200 {"status": "verified"}`.

Descartados com evidência: token errado (o token do e-mail é exatamente o usado, e a mensagem está
endereçada à conta certa), linha duplicada de usuário (`count(*)` = 1), token reaproveitado (uma
única linha, `used_at` preenchido) e o caminho de retry do rate limiter.

Registro completo em `docs/GAP-ANALYSIS.md` §2.3 e no brief
`specs/backlog/044-commit-before-response.md`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Uma conta nova consegue entrar logo depois de verificar o e-mail (Priority: P1)

Uma pessoa cria a conta, clica no link de verificação e entra em seguida. É a primeira coisa que
toda conta nova faz, e hoje ela pode ser recusada: o sistema diz "verificado" e a tentativa
imediata de login responde que o e-mail não está verificado. Tentar de novo alguns instantes depois
funciona, o que transforma um defeito determinístico numa falha aparentemente aleatória — a pior
categoria para suporte, porque não reproduz sob observação.

**Why this priority**: é o único caminho de entrada do produto. Uma pessoa recusada aqui não tem
conta, não tem sessão e não tem como pedir ajuda de dentro do produto. É também a primeira
impressão de confiabilidade que o sistema dá.

**Independent Test**: verificar um e-mail e, sem pausa artificial, tentar o login. Deve entrar.
Repetível sem depender de mais nada do produto.

**Acceptance Scenarios**:

1. **Given** uma conta registrada e não verificada, **When** a verificação responde sucesso e o
   login é tentado imediatamente a seguir, **Then** o login é aceito.
2. **Given** a mesma sequência executada muitas vezes seguidas, **When** nenhuma pausa é inserida
   entre as duas chamadas, **Then** nenhuma execução é recusada por e-mail não verificado.
3. **Given** um token de verificação inválido, **When** ele é submetido, **Then** a resposta
   continua sendo uma recusa explícita — a mudança não pode transformar erro em sucesso.

---

### User Story 2 - Uma ação confirmada está visível para a chamada seguinte (Priority: P1)

Qualquer cliente que encadeie duas chamadas — o SPA que cria um quadro e navega para ele, o app
mobile que grava um comentário e recarrega a lista, uma integração que cria e depois consulta —
precisa que o "pronto" da primeira chamada valha para a segunda. Hoje isso não é garantido em
nenhum dos ~150 endpoints que gravam dados; o defeito só aparece quando as duas chamadas ficam
próximas o suficiente, o que é justamente o caso de um cliente rápido ou de uma rede boa.

**Why this priority**: é a generalização da história 1 e o motivo pelo qual corrigir só o
`verify-email` não resolveria nada. A promessa "recebi 2xx, então foi gravado" é o contrato
implícito de toda a API.

**Independent Test**: para um endpoint de escrita qualquer, executar a escrita e a leitura
subsequente sem pausa, e observar o dado. Deve estar lá.

**Acceptance Scenarios**:

1. **Given** um recurso criado por uma requisição que respondeu sucesso, **When** a próxima
   requisição do mesmo cliente consulta esse recurso, **Then** ele existe.
2. **Given** uma sessão criada por um login bem-sucedido, **When** a requisição seguinte usa essa
   sessão, **Then** ela autentica.
3. **Given** um observador externo lendo o armazenamento diretamente, **When** a resposta de
   sucesso chega ao cliente, **Then** o dado correspondente já está visível para esse observador.

---

### User Story 3 - Uma rejeição intencional continua preservando o que foi gravado antes dela (Priority: P2)

Quando o sistema recusa uma requisição de propósito — um limite de tentativas atingido, uma
permissão negada, uma validação reprovada — o registro de auditoria feito antes da recusa precisa
sobreviver. Esse comportamento é deliberado hoje e não pode regredir: é o que permite investigar
uma sequência de tentativas bloqueadas.

**Why this priority**: é a restrição que mais facilmente se perde numa mudança de fronteira de
transação, porque a leitura ingênua ("erro, então desfaz tudo") apaga exatamente a trilha que
importa. Não é uma capacidade nova, é uma que precisa continuar valendo.

**Independent Test**: disparar uma recusa intencional que tenha registro de auditoria associado e
verificar que o registro existe depois.

**Acceptance Scenarios**:

1. **Given** um limite de tentativas de autenticação atingido, **When** a requisição é recusada,
   **Then** o evento de auditoria correspondente à recusa está gravado.
2. **Given** uma requisição negada por falta de permissão, **When** ela é recusada, **Then** o
   evento de autorização negada está gravado.
3. **Given** uma falha inesperada no meio do processamento, **When** a requisição termina em erro
   não intencional, **Then** as escritas parciais daquela requisição não são preservadas.

---

### Edge Cases

- **Resposta longa ou transmitida em partes**: se o corpo da resposta não é entregue de uma vez, a
  garantia continua sendo sobre o início da entrega — nada do corpo pode sair antes do commit.
- **Trabalho agendado para depois da resposta**: se uma requisição agenda trabalho que roda após
  ela responder, esse trabalho não pode depender de uma transação já encerrada, e o que ele mesmo
  gravar precisa de fronteira própria.
- **Requisição sem escrita nenhuma**: a maioria das requisições só lê. A garantia não pode custar
  a elas um trabalho de commit desnecessário.
- **Falha no próprio commit**: se a gravação falhar no momento em que a resposta seria enviada, o
  cliente precisa receber um erro, nunca um 2xx que mentiu.
- **Duas chamadas concorrentes do mesmo cliente**: a garantia é por requisição; nada aqui promete
  ordenação entre requisições que o cliente disparou em paralelo.
- **Requisição interrompida pelo cliente**: se a conexão cai antes da resposta, o resultado
  precisa ser determinado — ou tudo gravado, ou nada — e não um estado intermediário.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Nenhuma resposta de sucesso (2xx) pode começar a ser entregue ao cliente antes de a
  transação que ela representa estar durável.
- **FR-002**: A garantia da FR-001 vale para **toda** operação de escrita da API, não para um
  conjunto selecionado de endpoints, e não pode depender de o autor de um endpoint novo lembrar de
  aplicá-la.
- **FR-003**: Escritas realizadas antes de uma recusa intencional (rejeições de negócio como
  limite de tentativas, permissão negada ou validação reprovada) MUST continuar persistidas, como
  hoje — em particular os eventos de auditoria dessas recusas (Constitution XII).
- **FR-004**: Escritas de uma requisição que termina em falha não intencional MUST NOT ser
  persistidas.
- **FR-005**: Se a gravação falhar no ponto em que a resposta seria entregue, o cliente MUST
  receber uma resposta de erro, nunca uma de sucesso.
- **FR-006**: Requisições que não escrevem nada MUST NOT ter latência adicional perceptível por
  causa desta garantia.
- **FR-007**: O sistema MUST ter uma verificação executável que meça a ordenação real entre a
  entrega da resposta e a visibilidade do dado, e que reprove quando a ordem estiver invertida.
- **FR-008**: A decisão de fronteira de transação adotada MUST ser registrada como ADR
  (Constitution: mudanças de arquitetura exigem ADR).
- **FR-009**: A mudança MUST NOT alterar nenhum contrato público da API — mesmos caminhos, mesmos
  códigos de status, mesmos corpos de resposta (Constitution XVII).

### Key Entities

- **Unidade de trabalho de uma requisição**: o conjunto de escritas que uma requisição realiza e
  que precisa ser confirmado, ou descartado, como um todo antes de a resposta sair.
- **Resultado da requisição**: o que o cliente recebe — sucesso, recusa intencional ou falha — e
  que determina se a unidade de trabalho é confirmada ou descartada.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Numa medição de pelo menos 25 amostras, **zero** apresenta o dado ficando visível
  depois da entrega da resposta — hoje são 25 de 25 invertidas.
- **SC-002**: Verificar o e-mail e entrar em seguida, sem qualquer pausa, funciona em 100 de 100
  execuções.
- **SC-003**: A suíte de aceitação existente contra o ambiente vivo continua passando por inteiro,
  sem nenhuma nova espera, pausa ou repetição adicionada para acomodar a mudança.
- **SC-004**: A verificação da FR-007 reprova quando a ordem está invertida — demonstrado
  executando-a contra o comportamento anterior.
- **SC-005**: Os eventos de auditoria de recusas intencionais continuam presentes em 100% dos
  casos verificados.
- **SC-006**: A latência de requisições somente-leitura não piora de forma perceptível.

## Assumptions

- O armazenamento continua sendo o mesmo sistema transacional de hoje; esta feature muda **quando**
  a confirmação acontece, não onde os dados vivem.
- O comportamento atual em recusas intencionais (preservar escritas anteriores) é deliberado e
  desejado — é tratado como requisito a preservar, não como defeito a corrigir.
- Nenhuma resposta hoje depende de trabalho que só acontece depois de a requisição terminar; se
  alguma depender, isso é tratado como caso de borda a resolver, não como comportamento a manter.
- A verificação da FR-007 pode usar observação direta do armazenamento durante a chamada, já que a
  ordenação não é observável só pelas respostas HTTP.
- O trabalho não introduz nem remove endpoints, e não muda nenhum contrato.

## Dependencies

- `001-foundation-monorepo-infra` — a fronteira de transação atual nasce ali.
- `002-identity-authentication` — os dois sintomas observados (verificação de e-mail e sessão de
  login) estão nesse fluxo, e servem de caso de aceite mais direto.
- `scripts/validate/check_044_commit_visibility.py` e
  `scripts/validate/g11_commit_timing_probe.py` — os instrumentos de medição já existem; o primeiro
  hoje reporta um resultado inconclusivo com a medição e deve passar a reprovar/aprovar.

## Out of Scope

- Trocar o modelo de acesso a dados para assíncrono.
- Introduzir uma unidade de trabalho explícita em cada caso de uso.
- Qualquer mudança de contrato de API.
- Garantias de ordenação **entre** requisições concorrentes de um mesmo cliente.
