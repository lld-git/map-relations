# ADR 016 — Módulos agent-first: serviço com contrato e portas finas

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

A V1 precisa ser operável pela interface, pelo terminal e por agentes (critério de aceite:
um agente, só pelo MCP, cria projeto, ingere um arquivo, consulta e exporta). Hoje a lógica
está espalhada entre o `__main__.py` e os módulos chamados por ele. Se cada porta tiver
lógica própria, as três divergem e o agente passa a depender de detalhes da interface.

## Decisão

- **Cada operação é uma função de serviço** com entrada e saída em Pydantic e JSON Schema
  gerado em `contracts/schemas` (conferido no CI, como os atuais). As operações da V1 estão
  na tabela de módulos do plano (projetos, ingestão, tarefas, elenco, menções, extração,
  verificação, revisão, consulta, prova, busca, exportação, avaliação).
- **Três portas finas, sem lógica:** CLI, API REST (FastAPI, com OpenAPI) e ferramenta MCP
  (SDK MCP para Python). Elas só convertem a entrada, chamam o serviço e convertem a saída.
- **Regras de contrato:** `project` é o primeiro parâmetro de toda operação; operação longa
  devolve `job_id` e o andamento sai em `get_job` (ADR 024); escrita é idempotente pela
  chave natural; erros têm código estável e mensagem em português, e o agente decide pelo
  código.
- **Tipos do TypeScript gerados da OpenAPI** (F1.3), nunca escritos à mão.
- **Fronteira de reutilização:** `ingest` e `graphstore` não importam nada do domínio de
  relações e podem virar pacotes próprios.
- **Avaliação fica só na CLI local** (o gabarito pode citar obra protegida, e o modo análise é só local; ADR 021 e 022).

## Alternativas

- **Lógica nas rotas da API** (e a CLI chamando a API): rápido de começar, mas a CLI e o
  MCP passam a depender de um servidor no ar, e a lógica de domínio fica presa ao
  framework web.
- **Agente com acesso direto ao banco** (Cypher ou SQL): poder total e nenhuma garantia;
  ignora estados humanos, `project_id` e a ontologia. Descartada (ver ADR 017).

## Consequências

- A F1.2 reescreve a CLI atual sobre os serviços sem mudar comportamento; os testes
  existentes são a rede de proteção.
- O MCP (F1.4) só entra quando os contratos da F1.2 estiverem estáveis.
- Toda operação nova precisa de contrato, schema e teste de contrato nas três portas.
- O CLAUDE.md diz "Não adicione framework de agente": o SDK MCP é uma porta de entrada,
  não um framework de agente, mas a frase precisa ser ajustada quando este ADR for
  aprovado (decisão do Leon).
