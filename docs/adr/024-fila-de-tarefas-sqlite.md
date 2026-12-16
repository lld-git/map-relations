# ADR 024 — Fila de tarefas e metadados em SQLite

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

Ingestão, elenco, extração e exportação de grafos grandes levam de minutos a horas (com o
limite de requisições do plano gratuito do modelo, ADR 018). O ADR 016 manda devolver
`job_id` e consultar o andamento por `get_job`; tarefa longa precisa ser retomável e uma
falha não pode corromper o grafo (RNF-12). A V1 tem um único servidor e um único processo
de trabalho, e o custo fixo é zero.

## Decisão

- **SQLite** guarda a fila de tarefas (estado, progresso, erro, tentativas, parâmetros) e
  os metadados de execução; um único processo de trabalho consome a fila.
- **Contrato próprio** (`JobQueue`, atrás do mesmo padrão dos demais) com `submit`,
  `get_job`, `list_jobs`, `cancel_job` e marcação de progresso; os serviços não conhecem o
  SQLite.
- **Retomada:** cada tarefa grava pontos de controle (ex.: capítulo ou par já processado);
  ao reiniciar, continua do último. Escrita no grafo é idempotente (ADR 015), então repetir
  um trecho não duplica.
- **Backup diário** do SQLite junto com o do Neo4j (RNF-14, F5.1).
- **Postgres ou Redis só se a concorrência exigir** (vários processos de trabalho ou vários
  usuários simultâneos).

## Alternativas

- **Redis desde o início** (com RQ, Celery ou similar): fila robusta e várias réplicas, mas
  mais um serviço em 12 GB, sem necessidade na V1; persistência de metadados continuaria
  pedindo outro banco.
- **Postgres desde o início:** resolve fila e metadados, mas é um serviço a mais para operar
  e fazer backup, sem ganho com um processo só.

## Consequências

- SQLite aceita um escritor por vez: suficiente para um processo de trabalho e leituras da
  API; acima disso, trocar a implementação do `JobQueue`.
- O MLflow local continua usando o seu próprio SQLite (ADR 013); são arquivos separados.
- Um teste da F1.5 interrompe uma tarefa e confere a retomada e o progresso em `get_job`.
