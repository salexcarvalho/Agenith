# START HERE — Fundação do Agenith

Este documento é a entrada oficial para desenvolvimento.

## O que já está decidido

1. Agenith é self-hosted e será publicado open source ao final da primeira versão completa.
2. Não estamos tratando esta primeira entrega como um MVP mínimo; queremos uma primeira versão funcional ampla, porém construída incrementalmente por specs pequenas.
3. O domínio-base é `Organization > Workspace > Project`.
4. Um usuário pode participar de vários projetos.
5. Um membro de projeto pode convidar outra pessoa; o convite fica pendente até aprovação do Project Manager. Ao aceitar, uma associação mínima ao Workspace é criada automaticamente quando necessário.
6. Projeto possui visibilidade `PRIVATE` ou `WORKSPACE` na primeira versão.
7. Um projeto pode possuir múltiplos boards.
8. Tasks da primeira versão usam estrutura simples, preparada para evolução futura para Epic/Story/Feature.
9. Agenith é source of truth para tasks; GitHub é integration target na primeira etapa.
10. IA é assistiva: valida, revisa e sugere; não cria tasks autonomamente e não desenvolve o projeto.
11. SpecKit é integração nativa do produto, mas a execução do fluxo de desenvolvimento ocorre externamente pelo desenvolvedor/Claude Code.
12. Agentes e skills do produto são oficiais e versionados; usuários não criam agentes arbitrários pela interface.
13. Existem quatro níveis de autonomia/aprovação: READ_ONLY, AUTO, SUPERVISED e HUMAN_REQUIRED.
14. Memória é isolada por projeto. Acesso entre projetos exige autorização explícita.
15. Providers de IA usam BYOK. O administrador define o catálogo de modelos disponíveis; o usuário escolhe somente entre modelos liberados.
16. Uso e custo estimado de IA devem ser auditáveis por organização/workspace/projeto/usuário/agente/skill/provider/modelo.
17. Web: React. Mobile: React Native + Expo. Canvas de brainstorm completo é prioridade Web; mobile prioriza acompanhamento, edição, aprovação, boards, tarefas, comentários, IA e notificações.
18. Storage usa RustFS por uma abstração S3, nunca dependência direta do domínio.
19. Notificações: in-app + SMTP + push. A fundação usa `NotificationPort` para permitir troca de provider.
20. UI é internacionalizável desde o início (`pt-BR`, `en-US`), responsiva, moderna, limpa e com dark/light mode.
21. Deploy por Docker Compose em development, staging, homologation e production.
22. Observabilidade avançada é um profile opcional.
23. Licenciamento: GPLv3 + licença comercial separada.

## Ordem obrigatória de leitura

1. `docs/product/PRD.md`
2. `.specify/memory/constitution.md`
3. `docs/architecture/ARCHITECTURE.md`
4. `docs/architecture/DOMAIN-MODEL.md`
5. `docs/architecture/AGENTS-AND-SKILLS.md`
6. `docs/architecture/APPROVAL-ENGINE.md`
7. `docs/architecture/AI-GATEWAY.md`
8. `docs/architecture/SECURITY.md`
9. `docs/development/SPECKIT-WORKFLOW.md`
10. ADRs em `docs/adr/`

## Regra de desenvolvimento

Nenhuma feature relevante começa por código. O fluxo normal é:

```text
idea/requirement
  -> speckit.specify
  -> speckit.clarify
  -> speckit.plan
  -> speckit.checklist (quando útil)
  -> speckit.tasks
  -> speckit.analyze
  -> implementação
  -> revisão humana
```

O comando de implementação deve ser usado apenas depois dos gates definidos pela Constitution.
