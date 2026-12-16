# ADR 017 — Linguagem de filtro própria em JSON, ciente da ontologia

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

A interface, a API, o MCP e a exportação precisam da mesma consulta: "relações de tal
pessoa, de tais tipos ou famílias, com tal classe e estado, até o capítulo N". Agentes
escrevendo Cypher podem omitir `project_id`, ignorar a ontologia (família não é rótulo no
banco) e ficar presos ao Neo4j.

## Decisão

- **Filtro em JSON**, com schema em `contracts/schemas`, nos campos do plano: `entity`,
  `depth` (1 ou 2), `types`, `families`, `class`, `state`, `asserted_by`, `until_chapter`
  (e, a partir da V2, fonte e lugar).

  ```json
  {"entity": "josef_k", "depth": 1, "families": ["relacao_de_poder"],
   "class": ["afirmada", "inferida"], "state": ["verificada", "confirmada_humano"],
   "until_chapter": 5}
  ```

- **O serviço de consulta valida contra a ontologia:** tipo desconhecido, abstrato ou
  obsoleto é erro com código estável; família vira a lista de tipos descendentes; a visão
  inversa é normalizada por `Ontology.canonicalize`.
- **Tradução para Cypher parametrizado** só no adaptador do `GraphStore` (ADR 015), sempre
  com `project_id`. A resposta traz nós, arestas projetadas e ids de evidência.
- **Uma linguagem para tudo:** interface, REST, MCP e exportação usam o mesmo filtro.

## Alternativas

- **Expor Cypher (ou SQL) ao agente:** flexível, mas sem garantia de `project_id`, de
  ontologia nem de estados; prende interface e agentes ao banco. Descartada.
- **GraphQL:** resolveria a forma da resposta, mas não a semântica da ontologia (famílias,
  inversos) e acrescenta uma camada de ferramentas sem ganho na V1.

## Consequências

- Perguntas que o filtro não cobre exigem mudar a linguagem (com schema versionado), não
  escrever Cypher; perguntas em linguagem natural (V3) traduzem para este filtro.
- Trocar o banco não muda a linguagem nem quem a usa.
- Meta de desempenho da vizinhança (< 1 s) é critério de aceite da F3.1.
