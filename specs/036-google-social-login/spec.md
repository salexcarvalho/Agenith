# Feature Specification: Google Social Login

**Feature Branch**: `036-google-social-login`
**Created**: 2026-08-20
**Status**: Draft
**Input**: Login social com Google via OIDC (authorization code + PKCE + state), com vínculo de
conta por e-mail verificado e criação de conta já verificada. Microsoft fica para fase futura
(mesma porta). Provedor sempre atrás de adapter (Constituição VII).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Entrar com Google (Priority: P1)

Um usuário clica "Continuar com Google" na tela de login, autoriza no Google e volta autenticado
ao Agenith — sem senha. Se é a primeira vez, a conta é criada já verificada (e-mail verificado
pelo Google); se o e-mail já existe verificado no Agenith, a identidade Google é vinculada à
conta existente; logins seguintes pela identidade entram direto.

**Why this priority**: é a feature; reduz fricção de entrada.

**Independent Test**: fluxo completo com provedor stubado: start → callback com code/state →
sessão criada; três variantes (nova conta, vínculo, identidade existente).

**Acceptance Scenarios**:

1. **Given** e-mail Google inexistente no Agenith, **When** callback válido, **Then** conta
   criada com e-mail verificado, sessão aberta, evento auditado.
2. **Given** conta Agenith existente com mesmo e-mail verificado, **When** callback válido,
   **Then** identidade Google vinculada a essa conta e sessão aberta (sem conta duplicada).
3. **Given** identidade Google já vinculada, **When** novo login, **Then** sessão aberta direto.
4. **Given** e-mail não verificado no Google, **Then** login rejeitado (`email_not_verified`),
   nada criado.
5. **Given** conta desativada, **Then** rejeitado como no login por senha
   (`account_deactivated`).

---

### User Story 2 - Proteções do fluxo (Priority: P1)

O fluxo resiste a CSRF/replay: `state` de uso único com validade curta; PKCE S256; troca do
code é sempre servidor-a-servidor; provedor não configurado desliga a feature sem vazar nada.

**Independent Test**: state inválido/replayado → 400; sem configuração → 503; nenhuma dessas
variantes cria usuário/sessão.

**Acceptance Scenarios**:

1. **Given** state desconhecido ou já usado, **Then** 400 `invalid_state`, zero efeitos.
2. **Given** provedor não configurado, **Then** start e callback respondem 503
   `social_login_unavailable`.
3. **Given** falha na troca do code no provedor, **Then** 502 `provider_error`, zero efeitos.

---

### Edge Cases

- E-mail existente no Agenith mas **não verificado**: vínculo recusado (`email_not_verified`)
  — evita tomada de conta por e-mail não confirmado; usuário resolve verificando o e-mail.
- Conta criada via Google não tem senha utilizável; login por senha nessa conta responde
  `invalid_credentials` normal (sem enumeração); "esqueci a senha" continua disponível.
- State expira em 10 minutos.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `POST /auth/google/start` DEVE retornar URL de autorização do Google contendo
  state opaco de uso único (validade 10min) e desafio PKCE S256 gerados no servidor.
- **FR-002**: `POST /auth/google/callback` DEVE validar e consumir o state, trocar o code por
  tokens no servidor (adapter), obter e-mail/subject verificados e abrir sessão com os mesmos
  cookies/CSRF do login por senha.
- **FR-003**: Vínculo: identidade (provider, subject) única; match por e-mail apenas quando o
  e-mail é verificado dos dois lados; nunca criar conta duplicada.
- **FR-004**: Conta nova criada via Google nasce verificada e ACTIVE, sem senha utilizável.
- **FR-005**: Provedor atrás de porta/adapter (Constituição VII); nenhuma chamada direta fora
  do adapter; sem configuração → 503 uniforme.
- **FR-006**: Eventos auditados: sucesso (novo/vínculo/retorno), falhas (state, provedor,
  e-mail não verificado, conta desativada).
- **FR-007**: Web: botão "Continuar com Google" no login + rota de callback; i18n pt-BR/en-US.

### Key Entities

- **UserIdentity**: provider ('google'), subject (sub), user_id, e-mail no provedor,
  created_at; unique(provider, subject).
- **OidcState**: state (PK), code_verifier, created_at; uso único com TTL.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 3 variantes de sucesso do US1 passam com provedor stubado; zero contas duplicadas.
- **SC-002**: 100% das variantes de falha (state, provedor, não-verificado, desativada,
  desconfigurado) terminam com zero usuários/sessões criados.
- **SC-003**: Login por senha existente intacto (testes 002 inalterados).

## Assumptions

- Microsoft/OIDC genérico ficam para depois pela mesma porta (`OidcProviderPort`).
- Endpoints Google fixos no adapter (accounts.google.com/o/oauth2/v2/auth,
  oauth2.googleapis.com/token, openidconnect.googleapis.com/v1/userinfo); userinfo via HTTPS
  substitui validação local de id_token nesta fase (canal TLS + code flow servidor-a-servidor).
- Redirect URI configurada por ambiente (`GOOGLE_OAUTH_REDIRECT_URL`).
