# ADR 014 — Grafo único, nós tipados pela ontologia e relação reificada como `Claim`

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

A V1 entrega pessoas e relações numa obra; a V2 acrescenta lugares e várias fontes; a V3,
eventos e linha do tempo ([plano do projeto](../plano-projeto.md)). O modelo de domínio
(B01) já é genérico (`entity.kind`, `claim`, `evidence`, `participation`, `timeScope`), e
a ontologia (ADR 011) decide os tipos de relação. Falta decidir a forma do grafo
persistido.

Uma relação do sistema não é só uma ligação entre duas pessoas: ela tem várias evidências
(que apoiam ou contradizem), estado (proposta, verificada, decisão humana), classe, quem
afirma (`asserted_by`), escopo narrativo e proveniência (modelo, prompt, nível, lente). Em
grafos de propriedades como o Neo4j, uma aresta não se liga a outra aresta nem a nós de
evidência.

## Decisão

- **Um grafo único por instalação**, com todo nó carregando `project_id` (o isolamento é o
  ADR 015). Entidades de qualquer tipo convivem nele; o tipo vem da ontologia e vira rótulo
  (`Pessoa` na V1; `Lugar` na V2; `Evento` na V3), além do rótulo comum `Entity`.
- **Relação reificada:** cada relação é um nó `Claim` (com `claim_key`, tipo da ontologia,
  classe, `asserted_by`, `narrative_scope`, estado, `story_order` e proveniência), ligado
  ao sujeito e ao objeto por `SUBJECT` e `OBJECT`, e às evidências por `SUPPORTS` ou
  `CONTRADICTS`. `Evidence` guarda a âncora do ADR 012 (`exact`, `prefix`, `suffix`,
  offsets), capítulo, suporte e polaridade.
- **Aresta projetada:** para navegação e algoritmos, cada `Claim` gera uma aresta direta
  entre as entidades, com o id do tipo em maiúsculas (ex.: `EXERCE_COERCAO_SOBRE`) e as
  propriedades `claim_id`, estado, classe e `story_order`. A projeção é **derivada**:
  gravada na mesma transação do `Claim` e reconstruível por comando (F1.6). Nenhuma decisão
  vive só na aresta.
- **Tempo:** `Claim` e `Mention` guardam `story_order` (capítulo e posição); "até o
  capítulo N" é filtro sobre ele.
- **Evento como nó central a partir da V3:** participação vira `Claim` de participação com
  papel (autor, alvo, testemunha), e relações entre pessoas podem derivar de eventos. Na V1
  não há nó `Evento`.
- **Tipo novo entra pela ontologia**, sem migração de esquema: o rótulo nasce na primeira
  gravação. Um teste da V1 garante isso (critério de aceite).

## Alternativas

- **Um grafo (ou banco) por tipo de entidade:** separa pessoas, lugares e eventos e
  obriga junções entre bancos para a pergunta central da V3 ("o que aconteceu, onde e com
  quem"). Descartada.
- **Relação só como aresta:** mais simples e mais rápida de navegar, mas não comporta
  várias evidências, contraprova nem estado humano sem duplicar arestas ou empacotar listas
  em propriedades. Descartada; a aresta projetada guarda a simplicidade para leitura.

## Consequências

- Toda escrita de relação toca dois lugares (nó `Claim` e aresta projetada); a coerência é
  garantida pela transação e conferida por teste (F1.6).
- Algoritmos de grafo (V3, GDS) rodam sobre as arestas projetadas, filtradas por estado.
- `claim_key` (ADR 003/011) é a chave natural do `Claim`: reprocessar encontra a mesma
  relação e não sobrescreve estado humano (ADR 006).
- A V2 acrescenta `CanonicalEntity` e `SAME_AS` para identidade entre fontes, sem mudar o
  que já existe.
