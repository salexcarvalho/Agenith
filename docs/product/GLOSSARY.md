# Glossário

- **Organization**: maior fronteira lógica de tenancy/administração.
- **Workspace**: agrupador de projetos e membros dentro de uma Organization.
- **Project**: unidade principal de contexto, permissões, memória, boards, ideias, tasks e integrações.
- **Idea**: hipótese/proposta que pode ser discutida, validada e aprovada; não é Task.
- **Task**: unidade de trabalho explícita criada/aceita pelo humano.
- **Board**: visão Kanban de tasks; um projeto pode ter vários.
- **Agent**: persona/capacidade oficial do Agenith que executa workflows assistivos.
- **Skill**: capacidade reutilizável e versionada associada a agentes.
- **AgentRun**: execução auditável de um workflow agentic.
- **Approval**: decisão humana/política necessária para uma ação.
- **Artifact**: resultado persistido de um AgentRun, como análise, rascunho ou relatório.
- **Project Memory**: contexto persistente isolado de um projeto.
- **AI Provider**: integração com fornecedor de modelo.
- **Model Catalog**: modelos habilitados pelo administrador para uso no Agenith.
- **BYOK**: Bring Your Own Key; credenciais de provider fornecidas pela instalação/workspace.

- **Board analysis (proposal)**: the reviewable outcome of one AI analysis of a
  Brainstorm board — proposed triage groups with a justification per card, traceable to
  its Agent Run. Never mutates the board; only a human apply does.
- **Supersession**: when a new board analysis completes, the previous pending proposal
  becomes non-applicable history. At most one applicable proposal exists per project.

- **Specification (idea)**: the versioned, nine-section bridge document between a
  validated Idea and technical work — AI-drafted, human-edited, approval-gated.
  Approving a draft makes it the Idea's single current Specification (superseding the
  previous one) and moves the Idea to PLANNED. Approved versions are immutable.

- **Task plan**: an AI-proposed set of tasks derived from an approved Specification —
  inert until a human applies it (atomically, policy-gated), which creates real Tasks
  each linked to the generating specification version. Completes the traceability chain
  Idea → Specification → Task (ADR 0013).
