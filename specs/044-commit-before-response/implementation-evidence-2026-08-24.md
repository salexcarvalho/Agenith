# Evidência de implementação — 2026-08-24

Execução do T019: os oito cenários de [quickstart.md](./quickstart.md), com o resultado obtido.

| # | Cenário | Esperado | Obtido |
|---|---|---|---|
| 1 | Ordenação medida | zero amostras invertidas | **0 de 25** (era 24 de 25) |
| 2 | A medição no portão | `PASS` em vez de `SKIP` | **PASS**, 3 checks |
| 3 | Verificar e entrar em seguida | nenhum WARN | **zero WARN**; os dois contornos removidos |
| 4 | Os cinco desfechos | conforme o contrato | **5 passed** |
| 5 | Auditoria de recusa não regrediu | `rate_limit_blocked` gravado | **186 passed** em identity + memberships |
| 6 | Nada mais quebrou | tudo verde, sem espera nova | **937** backend · **321** web · **62** mobile · **550** harness · **3** E2E |
| 7 | Somente-leitura não paga | sem degradação | `/health/live` em 1,8–2,8 ms; não abre sessão |
| 8 | O ADR existe | presente | `docs/adr/0016-transaction-boundary.md` |

## O que a implementação mudou de plano

**O instrumento de medição estava no limite da própria resolução.** A primeira leitura depois da
correção disse **23 de 25 ainda invertidas** — o que, lido sozinho, diria que a correção falhou.
Não falhou: o poller amostrava a cada 2 ms, e a diferença tinha virado fração de milissegundo. O
sinal de que era resolução, e não falha, foi o `min` ter virado **negativo** (−0,3 ms) e a mediana
ter caído de +2,1 para +0,7 ms.

Trocado por uma pergunta binária, sem granularidade: quando a resposta chega, a linha está lá? E
então **negativo-controlado**, que é o que fecha o argumento — restaurando a forma antiga, o mesmo
instrumento acusa **24 de 25 violações**.

**Um teste planejado não foi escrito, de propósito.** T006 pedia um teste pytest de
verificar-e-entrar. Medido antes de escrever: o `TestClient` executa o app em processo e só retorna
depois do teardown das dependências, então a forma antiga **também** passaria nessa asserção. Seria
verde nos dois estados, o que não é teste. A prova da US1 ficou onde ela é observável — contra o
servidor real, em `check_044_commit_visibility.py` e no harness.

O mesmo raciocínio está escrito no docstring de `tests/db/test_commit_before_response.py`: aqueles
cinco testes são o **guarda de regressão da fronteira**, não a prova de que o código anterior estava
errado. Dizer o contrário seria dar a eles um crédito que não têm.

**Dois contornos removidos, não um.** O plano previa tirar o re-login de tolerância do
`new_verified_user`. O retry silencioso de sessão logo abaixo dele era o mesmo defeito com outra
roupa — o login gravava a linha de sessão e respondia antes de ela estar visível. Saiu junto.
