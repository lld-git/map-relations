# ADR 015 — Neo4j Community atrás de `GraphStore`; projeto como `project_id`

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

O grafo do ADR 014 precisa de um banco com consultas de vizinhança rápidas (meta: menos de
1 s para a vizinhança de uma pessoa; menos de 2 s para carregar o grafo do projeto, RNF-06),
índice de texto em português, algoritmos de grafo na V3 e custo fixo zero (RNF-07), rodando
num único servidor Oracle Always Free (ARM64, 12 GB). O princípio 1 proíbe que o domínio
dependa de banco, e o princípio 2 manda pôr toda dependência externa atrás de contrato.

## Decisão

- **Neo4j Community, versão fixada**, em Docker, com Cypher, APOC e índice de texto em
  português; Graph Data Science, edição Community, para a V3.
- **Contrato `GraphStore`** (Protocol no core, como os do B01): gravar e ler `Entity`,
  `Claim`, `Evidence`, `Mention` e `Source`; reconstruir projeções; consultar por filtro já
  validado (ADR 017). Só o adaptador conhece o driver e o Cypher.
- **Projeto como propriedade:** o Community tem um único banco de usuário, então todo nó
  leva `project_id`, a restrição única é (`project_id`, `id`) em toda entidade e
  `claim_key` é único por projeto. Toda consulta passa pelo serviço, que sempre filtra por
  `project_id`; nenhum caminho de leitura o omite.
- **Escrita idempotente e transacional:** gravação pela chave natural (`claim_key`,
  `content_hash`), com a aresta projetada na mesma transação (RNF-12).
- **CI com Neo4j:** os testes do adaptador rodam contra um Neo4j em contêiner no CI (F1.6);
  o domínio e os serviços usam um `GraphStore` em memória nos testes unitários.

## Alternativas

- **PostgreSQL com Apache AGE:** um banco só para grafo e metadados, mas Cypher parcial,
  ecossistema de algoritmos menor e mais trabalho de índice de texto em português.
- **KùzuDB:** embutido e rápido, mas o projeto foi arquivado em outubro de 2025 (fato
  confirmado); sem manutenção, o risco é alto demais para a V2 e a V3.
- **Neo4j Enterprise (ou AuraDB):** vários bancos e isolamento nativo por projeto, mas
  custo ou limites de plano incompatíveis com custo fixo zero. Fica como saída quando
  houver vários usuários com dados isolados.

## Consequências

- O isolamento entre projetos é lógico, não físico: um erro de consulta sem `project_id`
  vazaria dados de outro projeto. Mitigação: só o serviço monta Cypher, e há teste que
  confere o filtro em todas as consultas.
- Memória do Neo4j (heap e page cache) precisa de limites fixados para caber com a API em
  12 GB (risco listado no plano; F5.1).
- Trocar de banco é escrever outro adaptador e migrar por exportação e importação; a
  linguagem de filtro (ADR 017) protege a interface e os agentes.
- Backup diário do Neo4j com restauração testada é critério de aceite (F5.1).
