# Inventário visual autenticado — 2026-08-20

Executado via browser automatizado (Playwright) contra o dev stack (`http://localhost:5173`,
API saudável), com usuário verificado criado pelo fluxo real de registro+verificação
(`inventory-visual20@example.com`) e conteúdo semeado por API (org/workspace/projeto/ideia/
board/task).

## Cobertura

| Tela | Locale/Tema | Resultado |
|---|---|---|
| Login (shell de fundação) | pt-BR claro | OK — formulário completo, mostrar/ocultar senha, links de cadastro/recuperação |
| Overview autenticada | en-US claro | OK — projeto atual detectado, contadores corretos (1 board / 1 task), navegação completa (17 itens) |
| Ideas | en-US claro | OK |
| Brainstorm | en-US claro | OK |
| Board detail | en-US claro | OK — colunas padrão, criação de coluna/task, task listada |
| Task detail | en-US claro | OK — único erro de console é o 404 esperado do probe de issue GitHub (sem issue criada) |
| Approvals | en-US claro | OK |
| Settings | en-US claro | OK |
| Overview | **pt-BR escuro** | OK — toggle marca `data-theme="dark"`, i18n completa (Visão Geral/Quadros/Tarefas/Aprovações/Execuções/…) |
| Notifications | pt-BR escuro | OK |

## Observações

- Troca de idioma e tema aplicadas imediatamente, sem reload; radios de tema com estado
  correto (Claro/Escuro/Sistema).
- Layout responde a viewport estreito: navegação compacta em grade, cards empilhados,
  sem overflow horizontal.
- Zero erros de console além do 404 documentado acima.
- Screenshots do drill mantidos fora do repositório (artefatos de sessão), descritos aqui.

## Handoff de aceitação humana

A verificação automatizada está completa; a **aceitação final é decisão humana** — os PRs
#2–#13 estão abertos com toda a implementação, validadores e evidências para revisão.
