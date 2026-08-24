# Contract: fronteira de transação de uma requisição

Este contrato não é uma API HTTP nova. É a garantia que **toda** requisição HTTP passa a oferecer,
e é o que os testes e o harness verificam.

## A garantia

> Se um cliente recebeu uma resposta 2xx, o efeito que essa resposta declara já está durável.

Vale para todos os endpoints de escrita, sem exceção e sem opt-in.

## Desfechos

| Desfecho | O que o cliente vê | O que acontece com as escritas | Requisito |
|---|---|---|---|
| Sucesso | 2xx | confirmadas, **antes** de a resposta sair | FR-001 |
| Recusa intencional (`HTTPException`) | 4xx | confirmadas — a auditoria da recusa sobrevive | FR-003 |
| Falha não tratada | 5xx | descartadas | FR-004 |
| Falha ao confirmar | 5xx | descartadas, e o 2xx **não** é enviado | FR-005 |
| Requisição que não tocou o banco | inalterado | nenhuma sessão foi aberta | FR-006 |

## O que este contrato não promete

- **Ordenação entre requisições concorrentes.** A garantia é por requisição. Duas chamadas que o
  cliente disparou em paralelo não têm ordem definida entre si.
- **Atomicidade entre bancos diferentes.** A fronteira é a transação do PostgreSQL. Escritas no
  object storage seguem a fronteira de consistência já documentada em
  `docs/operations/BACKUP-RESTORE-RUNBOOK.md`.
- **Nada sobre trabalho posterior à resposta.** Hoje não existe nenhum. Se passar a existir, ele
  precisa da própria fronteira — não pode herdar esta.

## Como o contrato é verificado

| Verificação | Onde | O que prova |
|---|---|---|
| Ordenação medida | `scripts/validate/check_044_commit_visibility.py` | que o dado fica visível **antes** da entrega da resposta; roda a cada execução do harness |
| Medição precisa | `scripts/validate/g11_commit_timing_probe.py` | a distribuição sobre 25 amostras |
| Os quatro desfechos | `apps/api/tests/db/test_commit_before_response.py` | confirma/descarta conforme a tabela acima |
| Verificar e entrar | suíte de identidade e `check_002_identity.py` | o sintoma que motivou a feature deixa de ocorrer |
| Auditoria de recusa | suíte de identidade (rate limit) | FR-003 não regrediu |

## Compatibilidade

Nenhuma mudança de contrato público: mesmos caminhos, mesmos códigos de status, mesmos corpos
(FR-009, Constitution XVII). O cliente gerado não muda. Web e mobile não mudam.
