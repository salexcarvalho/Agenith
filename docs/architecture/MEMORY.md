# Agent and Project Memory

## Scopes

- Session: transient conversational/run context.
- Project: durable context authorized for the current project.
- Workspace-shared: explicitly promoted reusable context.
- Agent operational: behavior metadata that does not bypass project authorization.

## Isolation rule

Project A context is not retrievable in Project B merely because the same user or agent participates in both.

Cross-project retrieval requires:
1. explicit requested source project(s);
2. requester permission in source and destination contexts;
3. policy/approval when required;
4. audit event including source/target scope;
5. minimum necessary context retrieval.

## Implementation direction

Start with structured relational memory records plus searchable text metadata. Do not introduce a vector database before a concrete search/retrieval requirement is specified. Embeddings may be stored later behind a retrieval interface.
