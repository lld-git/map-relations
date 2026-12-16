# ADR 018 — Pipeline de extração: baseline, candidatos, passadas dirigidas e verificação cega

**Data:** 2026-12-16
**Status:** proposto (plano do projeto V1–V3, tarefa F1.1; aguarda aprovação do Leon)

## Contexto

A V1 exige precisão de pelo menos 0,85 e recall de pelo menos 0,60 (régua relaxada, ADR
023). Um modelo que lê a obra numa passada perde detalhe em textos longos, parafraseia a
citação e não liga contraprova distante; uma janela fixa de coocorrência perde relações
entre pessoas que não aparecem no mesmo trecho e gera muitos pares sem relação. O princípio
9 manda o código propor e conferir, e o modelo só interpretar o que o código não resolve.

## Decisão

Etapas, cada uma registrada em cada relação (princípio 10):

1. **Ingestão** (feita): Docling local → `documento.md` revisável → canônico com offsets.
2. **Elenco:** uma passada do modelo por blocos de capítulos lista pessoas, apelidos e
   funções; o spaCy completa nomes próprios; o humano revisa e funde duplicatas.
3. **Menções:** o código acha cada apelido e grava capítulo e posição. Pronomes não são
   resolvidos na V1 (salvo decisão do portão da primeira medição).
4. **Passada única (baseline, N1):** o modelo propõe relações por capítulo, com tipo,
   classe, quem afirma e citação; o código descarta citação que não existe no texto
   (princípio 4).
5. **Candidatos:** pares mencionados no mesmo parágrafo ou cena, **no documento inteiro**,
   que a passada única não cobriu ou cobriu com dúvida.
6. **Passadas dirigidas (N2):** por par candidato, só os trechos do par e a lista de tipos
   da ontologia, com definições e "quando não usar"; saída em JSON validado.
7. **Verificação cega:** outro prompt recebe só a relação e as citações, sem raciocínio,
   lente nem nível (princípio 11), e busca contraprova nas menções do par em todo o
   documento (N3 completa a contraprova).
8. **Regras da ontologia:** irreflexividade e tipo abstrato rejeitam; disjunção alerta.
9. **Gravação** como `Claim` (ADR 014), estado `proposta` ou `verificada`; estado humano
   nunca é tocado.

**Modelo padrão: Mistral** (La Plateforme), para elenco, passada única, dirigidas e
verificação. O id exato do modelo (e se a verificação usa outro) é fixado e registrado na
F2.3. O acesso é pelo `LlmEngine` (ADR 005), com o adaptador compatível com OpenAI previsto
no B03 apontado para a API da Mistral; se a compatibilidade não bastar, um adaptador próprio
atrás do mesmo contrato. Alternativas configuráveis: Anthropic, OpenAI e Ollama local.

- **Plano gratuito da Mistral** pode usar os dados enviados para treino: serve só para obra
  de domínio público. **O plano Scale** não usa os dados para treino.
- **Obra protegida não vai ao Mistral gratuito:** usa Ollama local ou o plano Scale (ADR 022).
- **Primeira medição (F2.3):** passada única com o Mistral gratuito em *O Alienista*; em *O
  Processo*, com Ollama local. Cada execução registra o modelo no MLflow.
- **Limite de requisições:** conferido no painel da Mistral ao criar a conta e gravado na
  configuração; o executor o respeita com o semáforo do ADR 005 e a espera de `RateLimited`.

**Custo:** antes de rodar, o serviço estima tokens e custo pelo tamanho do texto, nível e
modelo; depois, registra o real no MLflow (mesmo no plano gratuito, para comparar
provedores).

**Cada etapa só fica se melhorar as métricas** contra a passada única, medida no portão da
primeira medição (F2.3).

## Alternativas

- **Só passada única:** barata, mas perde detalhe e contraprova; vira o baseline que mede o
  ganho das outras etapas.
- **Só janela de coocorrência:** recall limitado à janela e muitos pares sem relação; os
  candidatos por menções no documento inteiro cobrem o mesmo caso com menos perda.

## Níveis e correspondência com os antigos N0 a N5

Os níveis deste ADR substituem a numeração anterior do CLAUDE.md (N0 a N5), que nunca foi
implementada. Ingestão, elenco e menções rodam sempre e deixam de ser nível. A
correspondência é aproximada:

| Antigo | Descrição antiga | Agora |
| --- | --- | --- |
| N0 | Elenco e menções | Etapas 2 e 3 (elenco e menções), fora da numeração; rodam sempre |
| N1 | Pares e fatos | **N1**: passada única (baseline) |
| N2 | Lacunas com memória | **N2**: candidatos (pares não cobertos pela N1, etapa 5) |
| N3 | Dossiê de um par | **N2**: passadas dirigidas, só com os trechos do par (etapa 6) |
| N4 | Lentes de extração | Lente: parâmetro que restringe a famílias da ontologia, não nível |
| N5 | Síntese com relações verificadas | Verificação cega em todo nível (etapa 7); contraprova completa = **N3**. A síntese em dossiê fica fora da V1 |

O CLAUDE.md foi atualizado para esta numeração.

## Consequências

- O limite de requisições do plano gratuito alonga as execuções em *O Alienista*; a
  estimativa de tempo entra no relatório de custo.
- A primeira medição usa modelos diferentes nas duas obras (Mistral gratuito e Ollama
  local); as métricas de *O Processo* não comparam o Mistral, e o portão (ADR 023) olha
  cada obra com o seu modelo. Se o plano Scale for contratado, *O Processo* pode ser medido
  também com o Mistral.
- A troca de modelo é configuração; os resultados por modelo ficam comparáveis no MLflow.
