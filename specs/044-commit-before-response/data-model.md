# Phase 1 — Data Model: Commit Before Response

Esta feature **não cria, remove nem altera nenhuma tabela**. Não há migração. O que ela modela é o
ciclo de vida de algo que já existe hoje sem nome: a unidade de trabalho de uma requisição.

## Unidade de trabalho da requisição

Não é uma entidade persistida. É o estado que acompanha uma requisição HTTP do momento em que ela
toca o banco até o momento em que a resposta sai.

| Campo | O que é | Onde vive |
|---|---|---|
| `db` | A sessão de banco daquela requisição | `request.state.db` |
| — | Ausente enquanto a requisição não pedir o banco | `request.state` sem o atributo |

**Ciclo de vida**:

```
   (requisição entra)
          │
          ▼
   sem sessão ──────────────────────────────────► requisição somente-leitura
          │                                        que nunca tocou o banco:
          │ primeira `Depends(get_db)`             nada é criado, nada é
          ▼                                        confirmado (FR-006)
     sessão aberta
          │
          │ endpoint executa
          ▼
   ┌──────────────┬─────────────────────┬──────────────────────┐
   │ sucesso      │ recusa intencional  │ falha não tratada    │
   │ (2xx)        │ (HTTPException)     │ (exceção propaga)    │
   ▼              ▼                     ▼
 CONFIRMA       CONFIRMA              DESCARTA
 (FR-001)       (FR-003)              (FR-004)
   │              │                     │
   └──────────────┴─────────────────────┘
          │
          ▼
    sessão fechada
          │
          ▼
   resposta sai ao cliente
```

O ponto inteiro da feature é a **última seta**: hoje ela aponta para cima, antes da confirmação.

**Invariantes**:

1. A confirmação ou o descarte acontecem **antes** de qualquer byte da resposta sair.
2. Uma requisição tem no máximo uma sessão. Chamadas repetidas a `get_db` na mesma requisição
   devolvem a mesma.
3. Uma requisição que nunca chama `get_db` não abre conexão nenhuma.
4. Se a confirmação falhar, o cliente recebe erro — nunca o 2xx que a requisição ia enviar
   (FR-005).

## O que não muda

- Nenhuma entidade de domínio.
- Nenhum repositório: eles continuam recebendo `db: DbSession` e não sabem quem confirma.
- Nenhum caso de uso: nenhum passa a chamar `commit()`.
- Os 175 pontos de `Depends(get_db)`: a assinatura da dependência não muda para quem a consome.
