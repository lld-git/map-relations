# ADR 019 — Busca por termo "aparece junto" na V1; busca por sentido depois

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

O usuário precisa achar trechos e pessoas ligados a um termo ("tribunal", "advogado") e
citar a prova (RF-13). Busca por sentido exige embeddings, modelo próprio ou provedor
externo, índice vetorial e uma régua de avaliação que ainda não existe.

## Decisão

- **Busca por termo no formato "aparece junto":** índice de texto em português do Neo4j
  sobre o canônico e as evidências; a resposta traz os trechos com o termo (com
  `locate()`, "cap. X, § Y") e as pessoas mencionadas nesses trechos, ordenadas por
  frequência.
- **Mesmas portas e contrato** das demais operações (`search_term(project, termo)`, ADR 016).
- **Busca por sentido fica para a V3**, com o índice vetorial do Neo4j e embeddings gerados
  à parte, atrás de contrato.

## Alternativas

- **Busca vetorial já na V1:** mais poderosa para perguntas vagas, mas acrescenta
  dependência de modelo de embeddings, custo, e não tem gabarito para medir; o termo exato
  já cobre a necessidade de citar prova.

## Consequências

- Sinônimos e flexões fora do analisador de português não são encontrados na V1.
- O índice de menções (F2.2) é pré-requisito: "pessoas que aparecem junto" vem dele.
- A V3 pode reaproveitar a mesma tela, trocando o serviço por trás.
