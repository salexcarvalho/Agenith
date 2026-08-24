# Evidência de drill — 2026-08-23: cenário 2 (backup/restore)

Complementa `drill-evidence-2026-08-20.md`, que cobriu os cenários 1 (clean install) e parte do 3
(rollback sem rebuild). Aqui é o **cenário 2 do `quickstart.md`**, executado ponta a ponta contra
um alvo descartável.

## Como foi executado

`./scripts/validate/drill_022_backup_restore.sh` — **12 checks, todos passando**. O script roda os
scripts reais de `scripts/backup/` e `scripts/restore/`, não uma reimplementação, dentro de
containers que têm a ferramenta que o host não tem.

Alvo descartável: `postgres:17-alpine` e `rustfs/rustfs` novos, na rede do Compose, destruídos ao
final. Fonte: a stack de `make dev-up` (1.373 usuários, 554 projetos, 19 anexos, 17 objetos).

Os **controles negativos** fazem parte do drill: um verificador que nunca reprova não prova nada.
`verify_restore.sh` é confrontado com uma linha adulterada e `verify_restore_objects.sh` com o
bucket esvaziado; ambos precisam reprovar.

## Defeitos encontrados e corrigidos

### 1. `restore_rustfs.sh` não conseguia restaurar num object store novo

```
fatal error: An error occurred (NoSuchBucket) when calling the ListObjectsV2 operation:
The specified bucket does not exist
```

O caso de desastre para o qual o script existe — e que o próprio docstring dele cita, "a fresh
RustFS" — é justamente um store **sem bucket nenhum**. O `aws s3 sync` falhava antes de copiar o
primeiro objeto. A API cria o bucket no startup, mas o runbook restaura os dados *antes* de subir
a aplicação, e não deve depender dessa ordem. O script passou a criar o bucket se ele não existir
(idempotente).

### 2. `verify_restore.sh` aprovava um restore com zero objetos

A verificação cobria só o PostgreSQL. As linhas de `file_attachments` provam que o banco sabe dos
arquivos, não que os objetos voltaram — então um restore em que **todo anexo, avatar e artefato de
run sumiu** era reportado como `Verification PASSED`. Antes da correção acima, era exatamente esse
o resultado: banco íntegro, bucket vazio, verificação verde.

Novo `scripts/restore/verify_restore_objects.sh` compara chaves e tamanhos nos dois buckets;
`verify_restore.sh` passou a dizer explicitamente que cobre só o banco; o runbook exige os dois.

### 3. A CI testava contra um PostgreSQL major diferente do que se roda

`docker-compose.yml` usa `postgres:17-alpine`; o serviço da CI usava `postgres:16-alpine`. A suíte
ficava verde contra uma versão que ninguém executa. Descoberto porque o `pg_dump` 16 recusa
servidor 17 (`aborting because of server version mismatch`). CI alinhada para 17.

### 4. O runbook não listava as ferramentas exigidas

`pg_dump`/`pg_restore`/`psql` e a AWS CLI não vêm com a stack e não estavam documentados. O
runbook ganhou uma seção com o comando containerizado usado neste drill — incluindo o alerta de
que a versão do cliente PostgreSQL precisa bater com a do servidor.

## Situação de T038

O cenário 2 está fechado. O cenário 1 foi executado em 2026-08-20. O **cenário 3 continua
bloqueado**: exige empurrar uma tag `vX.Y.Z-test`, disparar `release.yml` e publicar no ghcr.io —
autoridade humana. T038 permanece aberta por causa dele.
