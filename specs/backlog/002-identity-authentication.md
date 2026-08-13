# 002 — Identity & Authentication

**Planned SpecKit name:** `002-identity-authentication`  
**Status:** BACKLOG / NOT MATERIALIZED

## Objective

Implement account identity, secure authentication, email verification, password reset, session management and account security foundations.

## Dependencies

- `001-foundation-monorepo-infra`

## In scope

- User registration and login
- Email verification via SMTP adapter
- Forgot/reset password with expiring single-use token
- Refresh/session lifecycle and logout
- Session/device listing and revoke
- Rate-limit and audit security-relevant auth events

## Non-goals for this feature

- SSO/SAML
- GitHub login
- Enterprise identity federation

## Acceptance baseline

- [ ] A user can securely create, verify, access and recover an account
- [ ] Passwords and tokens are never logged or stored in plaintext
- [ ] Authentication behavior is covered by API/integration tests
- [ ] UI is available in pt-BR and en-US

## Agenith guardrails

- Human decisions remain authoritative.
- AI assistance is advisory/writing/validation support unless an explicitly approved product action exists.
- No autonomous generation/execution of project task sets.
- RBAC, project isolation, auditability, i18n and secure secret handling apply where relevant.
- Do not expand scope into later backlog features merely because an integration point is anticipated.

## SpecKit seed prompt

```text
Quero iniciar a feature `002-identity-authentication` do Agenith.

Use como fontes obrigatórias o PRD, a Constitution, os ADRs, o `specs/SPEC-BACKLOG.md` e este feature brief. Verifique se as dependências listadas estão realmente concluídas.

Nesta etapa, **não implemente código e não crie tasks por iniciativa própria**. Prepare um seed de especificação orientado a requisitos e comportamento, preserve o papel humano nas decisões e destaque ambiguidades específicas desta feature.

Depois da minha revisão, eu executarei `/speckit.specify` para materializar formalmente a feature e seguiremos com `/speckit.clarify`, `/speckit.plan`, `/speckit.checklist` quando útil, `/speckit.tasks`, `/speckit.analyze` e somente após aprovação humana `/speckit.implement`.
```
