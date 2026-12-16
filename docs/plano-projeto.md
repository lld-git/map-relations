# Mapa de Relações — Plano do Projeto (V1 a V3)

Nov 28, 2026 · @leon

## Visão do produto

O Mapa de Relações transforma documentos em um **grafo navegável de conhecimento com proveniência**: cada nó e cada relação apontam para o trecho literal que os sustenta. A V1 entrega pessoas e relações entre pessoas numa obra literária, com o modelo pronto para crescer em lugares, eventos e várias fontes sem reescrita.

**Para quem:** comentaristas, criadores de conteúdo e pesquisadores que precisam entender quem se relaciona com quem num texto longo e citar a prova. Na fase atual, o primeiro usuário é o próprio Leon, como analista e curador.

**Princípios que não mudam entre versões:**

- Relação sem prova literal é rejeitada por código; "sem evidência" é uma saída válida.
- Decisão humana nunca é sobrescrita por processamento automático.
- O código propõe e confere; o modelo de linguagem só interpreta o que o código não resolve.
- Tipos de nó e de relação vêm da ontologia, não do esquema do banco.
- Todo módulo é chamável por agente, por contrato tipado.
- Obra protegida nunca vai para servidor público.

**Roteiro de versões:**

| Versão | Entrega | Pergunta que responde |
| --- | --- | --- |
| V1 | Pessoas e relações numa obra, grafo navegável, filtro por capítulo, busca por termo, exportação, chamada por agente | Quem se relaciona com quem, com que prova, até tal ponto da história? |
| V2 | Lugares; várias fontes no mesmo projeto (trilogia, página da web); identidade entre fontes | Onde as pessoas estão, e como o grafo de um livro se liga ao do seguinte? |
| V3 | Eventos como nó central, linha do tempo, algoritmos de grafo, perguntas em linguagem natural | O que aconteceu, quando, onde e com quem? |
| Depois | Jornais e revistas, busca por sentido, conversor no navegador, comparação sistemática com prompt simples | O método escala para fontes reais e ganha de um prompt? |

## Escopo da V1

A V1 está pronta quando uma obra inteira vira um grafo de pessoas navegável, com prova em cada relação, precisão de pelo menos 85% e recall de pelo menos 60% contra o gabarito, publicado na internet com *O Processo* e operável por agente.

| Entra na V1 | Fica fora da V1 |
| --- | --- |
| Um projeto = uma obra, uma fonte | Várias fontes no mesmo projeto (V2) |
| Nó Pessoa; relações pessoa ↔ pessoa da ontologia (12 tipos anotáveis) | Lugares (V2), eventos (V3) |
| Extração com passada única, candidatos, passadas dirigidas e verificação cega | Treino ou destilação de modelo próprio |
| Grafo em Neo4j, com `project_id` em todo nó | Banco por projeto, cluster, multiusuário com papéis |
| Interface: escolher pessoa, ver vizinhança, filtrar por tipo, família, classe, estado e capítulo; prova destacada no texto | Linha do tempo de eventos (V3) |
| Busca por termo no formato "aparece junto" | Busca por sentido (vetorial) |
| Revisão humana: confirmar, rejeitar e corrigir relações | Edição colaborativa por várias pessoas |
| Exportação em JSON, CSV, GraphML e Markdown | RDF e SHACL |
| Serviços com CLI, API REST e servidor MCP | Agente com perguntas em linguagem natural (V3) |
| Conversão com Docling na máquina local | Conversor no navegador com pdf.js (futuro) |
| Servidor na Oracle e interface no Cloudflare, só com obra de domínio público | Obra protegida em servidor |
| Avaliação com gabarito, MLflow e metas de qualidade | Comparação sistemática com prompt simples como portão (é medida, não bloqueia) |

**Obra da V1:** *O Processo*, de Kafka, numa edição em domínio público, como demonstração pública e teste interno. Revisão de 16/12/2026 (decisão do Leon): antes, *O Alienista* era a demonstração pública e *O Processo* o teste interno, só local; *O Alienista* saiu da V1.

## Estado atual

A base de pesquisa está pronta: ambiente, domínio, ingestão, ontologia, gabarito e avaliação. Faltam o motor de extração, o grafo, a interface e a implantação.

| Bloco | Entrega | Situação |
| --- | --- | --- |
| B00, B00b | Python com uv, testes, lint, CI; Docker com estágios dev e prod; Makefile | Concluído |
| B01, B01b | Modelo de domínio genérico (entity.kind, claim, evidence, participation, timeScope), contratos JSON, tabela de transições de estado, relações simétricas | Concluído |
| B04, B04-docs, B04-pkg, B04b-prova | Contrato IngestResult, texto canônico, pacote instalável, prova do Docling | Concluído |
| B04c | documento.md revisável como formato intermediário; Docling em faixas de 40 páginas; cache | Concluído |
| B04d, B04e, B04f | Camada comum LayoutItem para vários conversores; faixa do corpo; subtítulo de capítulo; falas e escape no .md; reconhecimento do MinerU | Concluído |
| B02a | Ontologia leve (12 tipos anotáveis, 5 abstratos), validação, trava de ids, classe alegada, narrative\_scope, claim\_key único | Concluído |
| B02 | Gabarito com âncora W3C e várias evidências, fill-offsets, conversão, avaliação estrita e relaxada, MLflow, make ci | Concluído |
| docs-site | Documentação navegável com Zensical | Concluído |

**Pendências herdadas, já incluídas no plano da seção de desenvolvimento:**

- Gerar o gabarito dos capítulos 1 a 3 de *O Processo*: paratexto, citação do Franz, conversão e validação.
- Controle do capítulo 5: comparação da anotação às cegas com a do modelo e adjudicação.
- Revisão completa do gabarito dos capítulos 1 a 3.
- Calibrar pesos e corte da prova em conjunto (ADR 012).
- Teste que garante que todo arquivo de docs/adr, docs/blocks e docs/plans está na navegação do site; unificação de `classify_headings` (pendência registrada no B04e).
- O antigo B02b (painel de avaliação) deixa de ser bloco separado: vira o "modo análise" da interface da V1.

## Requisitos funcionais

Vinte requisitos cobrem o ciclo completo: criar o projeto, ingerir, extrair, verificar, revisar, navegar, buscar, exportar e avaliar. Todos são expostos por CLI, API REST e MCP.

| Id | Requisito | Detalhe |
| --- | --- | --- |
| RF-01 | Criar e listar projetos | Projeto tem nome único, obra, versão da ontologia e política de privacidade (pública ou local) |
| RF-02 | Ingerir documento no projeto | PDF, EPUB, TXT; tarefa assíncrona com identificador; roteador escolhe o conversor |
| RF-03 | Revisar o documento convertido | Edição do documento.md local; o canônico é regenerado e as âncoras recalculadas |
| RF-04 | Montar o elenco | Pessoas com nome preferido, apelidos e funções ("o inspetor"); revisável por humano |
| RF-05 | Indexar menções | Onde cada pessoa do elenco aparece, por capítulo e parágrafo |
| RF-06 | Extrair relações com prova | Tipo da ontologia, classe (afirmada, inferida, alegada), quem afirma, evidências literais |
| RF-07 | Verificar às cegas | Cada relação recebe estado verificada ou rejeitada; busca de contraprova |
| RF-08 | Revisar relações | Confirmar, rejeitar, trocar o tipo, acrescentar evidência; decisão humana nunca sobrescrita |
| RF-09 | Navegar no grafo | Visão geral do elenco e das relações do projeto |
| RF-10 | Ver a vizinhança de uma pessoa | Relações diretas, com profundidade configurável (1 ou 2 saltos) |
| RF-11 | Filtrar | Por tipo e família da ontologia, classe, estado, quem afirma, capítulo até N |
| RF-12 | Ver a prova | Trecho destacado no texto, com capítulo, parágrafo e contexto em volta |
| RF-13 | Buscar por termo | Trechos com o termo e pessoas que "aparecem junto", ordenadas por frequência |
| RF-14 | Exportar | JSON, CSV, GraphML e Markdown, com o mesmo filtro da navegação |
| RF-15 | Consultar por agente | Linguagem de filtro em JSON, ciente da ontologia; nunca Cypher direto |
| RF-16 | Acompanhar tarefas | Estado, progresso e erros de cada tarefa longa |
| RF-17 | Registrar proveniência | Modelo, versão do prompt, parâmetros, versão da ontologia e conversor, por relação |
| RF-18 | Avaliar contra o gabarito | Medidas estrita e relaxada, prova, controle; registro no MLflow |
| RF-19 | Analisar erros | Modo análise: execução × gabarito por par, falsos positivos e negativos |
| RF-20 | Aceitar "sem evidência" | Par examinado sem relação é registrado como tal, não como falha |

## Requisitos não funcionais

Os que mais pesam são privacidade, extensibilidade pela ontologia e custo fixo zero. Os números de desempenho valem para uma obra de até 500 pessoas e 5.000 relações.

| Id | Categoria | Requisito |
| --- | --- | --- |
| RNF-01 | Privacidade | Obra protegida só roda localmente; o servidor público recebe só domínio público. Texto vai apenas a provedor de modelo que não treine com os dados |
| RNF-02 | Extensibilidade | Novo tipo de nó ou de relação entra pela ontologia, sem migração de banco nem mudança de código de consulta |
| RNF-03 | Desacoplamento | Cada módulo é uma função de serviço com contrato tipado; CLI, REST e MCP são portas finas sem lógica |
| RNF-04 | Reutilização | Módulos de ingestão e de grafo usáveis em outro projeto, sem dependência do domínio de relações |
| RNF-05 | Reprodutibilidade | Toda relação registra modelo, prompt, parâmetros, ontologia e conversor; execuções no MLflow |
| RNF-06 | Desempenho | Vizinhança de uma pessoa em menos de 1 s; carga inicial do grafo do projeto em menos de 2 s |
| RNF-07 | Custo | Infraestrutura com custo fixo zero (Oracle Always Free, Cloudflare gratuito); custo de modelo por obra estimado antes de rodar e registrado depois |
| RNF-08 | Segurança | Nenhuma porta aberta no servidor (Cloudflare Tunnel); acesso restrito por Cloudflare Access quando preciso; segredos só em .env |
| RNF-09 | Portabilidade | Tudo em Docker, imagens ARM64 e x86-64; nada roda direto no host |
| RNF-10 | Qualidade de código | Testes, lint, tipos, schemas conferidos no CI; make ci reproduz o CI localmente |
| RNF-11 | Observabilidade | Logs estruturados; chamadas ao modelo registradas com entrada, saída, tokens e tempo pelo rastreamento do MLflow (local) |
| RNF-12 | Robustez | Tarefa longa retomável; falha numa etapa não corrompe o grafo (escrita transacional) |
| RNF-13 | Usabilidade | Interface em português; navegação por teclado; contraste adequado; funciona em tela de notebook |
| RNF-14 | Disponibilidade | Melhor esforço, um único servidor; backup diário do Neo4j e do SQLite |
| RNF-15 | Idioma | Português do Brasil primeiro; o modelo de dados não presume idioma |

## Stack de tecnologias

A stack escolhida cobre a V1, a V2 e a V3 sem troca de componente principal. O primeiro limite real é o Neo4j Community: um único banco e um único servidor, suficientes até dezenas de projetos e alguns usuários.

| Camada | Tecnologia | Cobre | Até onde vai |
| --- | --- | --- | --- |
| Linguagem do motor | Python 3.12, uv, Pydantic v2 | Domínio, contratos, serviços, avaliação | Sem limite previsto |
| Conversão | Docling (padrão), camada comum LayoutItem; MinerU avaliado; pdf.js no navegador no futuro | PDF digital, EPUB, TXT, Markdown | PDF escaneado exige OCR; página da web entra na V2 |
| Ontologia | YAML validado, trava de ids, geração de tipos | Pessoas (V1), lugares (V2), eventos (V3), áreas novas | RDF e SHACL só se houver integração externa |
| Linguagem natural | spaCy para português | Nomes próprios, menções, apoio ao elenco | Fraco em personagens sem nome e em pronomes; o modelo de linguagem cobre |
| Modelos de linguagem | LlmEngine assíncrono; padrão: Mistral no plano gratuito da La Plateforme; alternativas: Anthropic, OpenAI, Ollama local | Elenco, extração, verificação | Plano gratuito pode usar os dados para treino: só domínio público; obra protegida usa Ollama local ou o plano Scale (ADR 022); limite de requisições conferido no painel ao criar a conta |
| Grafo | Neo4j Community (versão fixada), Cypher, índice de texto em português, APOC | Nós, relações, provas, busca, exportação | Um banco de usuário, sem cluster; projetos separados por project\_id |
| Algoritmos de grafo | Neo4j Graph Data Science, edição Community | Centralidade, comunidades, caminhos (V3) | Edição gratuita com limite de núcleos de CPU |
| Busca por sentido | Índice vetorial do Neo4j | V3 | Embeddings gerados à parte |
| Tarefas e metadados | SQLite | Fila de tarefas, registro de execuções | Um processo de trabalho; Postgres se a concorrência crescer |
| API | FastAPI, OpenAPI | REST para a interface e integrações | Sem limite previsto |
| Agentes | SDK MCP para Python | Ferramentas ingest, query, export, search, job | Autenticação simples na V1 |
| Avaliação | Gabarito próprio, MLflow 3.18 (local) | Métricas, histórico, comparação de execuções e rastreamento das chamadas ao modelo | Só local; não vai para o servidor |
| Interface | React, TypeScript, Vite, TanStack Query, tipos gerados da OpenAPI | Telas da V1 a V3 | Sem limite previsto |
| Visualização | Cytoscape.js | Grafo com filtros e destaque de vizinhança | Milhares de nós; acima disso, Sigma.js |
| Linha do tempo | Biblioteca de timeline a escolher na V3 | V3 | — |
| Infraestrutura | Docker Compose; Oracle Always Free (Ampere A1, 2 OCPU e 12 GB); Cloudflare Pages, Tunnel e Access | Hospedagem com custo fixo zero | Capacidade da Oracle sujeita a falta; um único servidor |
| CI e qualidade | GitHub Actions, make ci, ruff, mypy, pytest, gitleaks | Portão de commit e PR | Sem limite previsto |
| Documentação | Zensical (local) | Site da documentação | Versão nova; fixada |

## Arquitetura C4: contexto

&#91;embedded content: C4 nível 1 · contexto: 3 usuários, 1 sistema, 3 serviços externos\]

Leon, visitantes e agentes entram por portas diferentes no mesmo sistema; o modelo de linguagem é o único serviço externo que recebe texto da obra, e só de provedores que não treinam com os dados.

## Arquitetura C4: contêineres

&#91;embedded content: C4 nível 2 · contêineres: 3 portas, 1 camada de serviços, 3 bancos\]

Toda lógica fica nos serviços do domínio; interface, agente e terminal só mudam a porta de entrada. O mesmo Compose roda nos dois lugares, com ingestão, CLI e MLflow apenas na máquina local.

## Modelo do grafo e expansão

Um grafo único por instalação, com projetos separados por `project_id`, guarda tudo: entidades de qualquer tipo, relações como nós próprios (com provas) e uma projeção de arestas diretas para navegação e algoritmos. Novos tipos de nó entram pela ontologia, sem migração.

**Por que a relação é um nó, e não só uma aresta:** uma relação tem várias provas, estado, quem afirma e proveniência, e o Neo4j não liga arestas a outras arestas. Então a relação é um nó `Claim`, ligado ao sujeito, ao objeto e às provas. Para navegar e rodar algoritmos, uma aresta direta entre as pessoas é derivada dela e reconstruída quando o `Claim` muda.

**Nós e arestas da V1:**

| Elemento | Tipo | Propriedades principais |
| --- | --- | --- |
| `Project` | Nó | id, nome, obra, versão da ontologia, política (pública ou local) |
| `Source` | Nó | project\_id, content\_hash do canônico, conversor e versão |
| `Entity` com rótulo do tipo (`Pessoa` na V1) | Nó | project\_id, id, preferredName, aliases, origem (modelo ou humano) |
| `Claim` | Nó | project\_id, claim\_key, tipo da ontologia, classe, asserted\_by, narrative\_scope, estado, story\_order, proveniência |
| `Evidence` | Nó | exact, prefix, suffix, startOffset, endOffset, capítulo, suporte, polaridade |
| `Mention` | Nó | entidade, offsets, capítulo, parágrafo |
| `SUBJECT`, `OBJECT` | Aresta | Claim → Entity |
| `SUPPORTS`, `CONTRADICTS` | Aresta | Evidence → Claim |
| `IN_SOURCE` | Aresta | Evidence, Mention → Source |
| `MENTIONS` | Aresta | Mention → Entity |
| Aresta projetada, com o id do tipo em maiúsculas (ex.: `EXERCE_COERCAO_SOBRE`) | Aresta | Entity → Entity; claim\_id, estado, classe, story\_order |

**Restrições no banco:** chave única (`project_id`, `id`) em toda entidade; `claim_key` único por projeto; índice de texto em português sobre o canônico e as evidências.

**Tempo:** cada `Claim` e cada `Mention` guardam `story_order` (capítulo e posição no texto) e, quando houver, `story_time` (texto livre da obra) e data absoluta. "Até o capítulo N" é um filtro em `story_order`.

**Como cada versão expande o mesmo modelo:**

| Versão | O que entra | Muda o esquema? |
| --- | --- | --- |
| V2: lugares | Rótulo `Lugar`; relações pessoa ↔ lugar na ontologia | Não; só ontologia, prompts e gabarito |
| V2: várias fontes | Vários `Source` por projeto; nó `CanonicalEntity` com `SAME_AS` para as entidades de cada fonte; decisão humana sobre cada união | Acrescenta um rótulo e uma aresta |
| V3: eventos | Rótulo `Evento`; `Claim` de participação com papel (autor, alvo, testemunha); aresta evento → lugar; tempo no evento | Acrescenta rótulo; relações entre pessoas passam a poder derivar de eventos |
| Nova área de conhecimento | Módulo de ontologia próprio carregado pelo projeto | Não |

**Troca de banco:** todo acesso passa pela interface `GraphStore`. Trocar o Neo4j por outro motor é escrever outro adaptador.

## Módulos agent-first e contratos

Cada módulo é uma função de serviço com entrada e saída em Pydantic, schema JSON gerado e três portas finas sobre ela: CLI, API REST e ferramenta MCP. Nenhuma lógica mora nas portas, então tudo o que a interface faz, um agente também faz.

**Regras de contrato:**

- Toda operação recebe `project` como primeiro parâmetro.
- Operação longa devolve `job_id`; o andamento sai em `get_job`. Nada bloqueia mais de alguns segundos.
- Operação de escrita é idempotente pela chave natural (claim\_key, content\_hash): repetir não duplica.
- Erros têm código estável e mensagem em português; o agente decide pelo código.
- Os schemas ficam em `contracts/schemas`, conferidos no CI; os tipos do TypeScript são gerados da OpenAPI.

**Operações da V1:**

| Módulo | Operação | Longa? | REST | MCP |
| --- | --- | --- | --- | --- |
| Projetos | create\_project, list\_projects, get\_project | Não | `/projects` | sim |
| Ingestão | ingest\_document(project, arquivo, conversor?) | Sim | `POST /projects/{p}/sources` | sim |
| Tarefas | get\_job, list\_jobs, cancel\_job | Não | `/jobs` | sim |
| Elenco | build\_cast(project), update\_entity | Sim / Não | `/projects/{p}/entities` | sim |
| Menções | index\_mentions(project) | Sim | interno | não |
| Extração | extract\_relations(project, nível, lente?) | Sim | `POST /projects/{p}/runs` | sim |
| Verificação | verify\_claims(project, run) | Sim | interno ao run | não |
| Revisão | review\_claim(claim, decisão, nota) | Não | `PATCH /claims/{id}` | sim |
| Consulta | query\_graph(project, filtro) | Não | `POST /projects/{p}/query` | sim |
| Prova | get\_evidence(claim) | Não | `/claims/{id}/evidence` | sim |
| Busca | search\_term(project, termo) | Não | `/projects/{p}/search` | sim |
| Exportação | export(project, filtro, formato) | Sim para grafos grandes | `POST /projects/{p}/exports` | sim |
| Avaliação | evaluate\_run(run, gabarito) | Sim | só CLI (local) | não |

**Linguagem de filtro (o agente nunca escreve Cypher):**

```json
{
  "entity": "josef_k",
  "depth": 1,
  "types": ["exerce_coercao_sobre"],
  "families": ["relacao_de_poder"],
  "class": ["afirmada", "inferida"],
  "state": ["verificada", "confirmada_humano"],
  "until_chapter": 5
}
```

O serviço de consulta valida o filtro contra a ontologia (família vira lista de tipos), monta o Cypher parametrizado e devolve nós, arestas projetadas e ids de prova. A mesma linguagem serve à interface, à API, ao MCP e à exportação.

**Fronteira de reutilização:** `ingest` e `graphstore` não importam nada do domínio de relações. Podem virar pacotes próprios e servir à ferramenta de estudo ou a outro projeto.

## Pipeline de extração

O modelo lê a obra uma vez para montar o elenco e uma primeira lista de relações; o código confere tudo e aponta o que falta; passadas dirigidas completam; um verificador cego decide. A passada única sozinha é o baseline que mede quanto cada etapa acrescenta.

1. **Ingestão.** Docling local → documento.md revisável → texto canônico com offsets (feito).
2. **Elenco.** Uma passada do modelo, por blocos de capítulos, lista pessoas, apelidos e funções ("o tio", "o juiz de instrução de K."). O spaCy completa nomes próprios. O humano revisa e funde duplicatas.
3. **Menções.** O código acha cada apelido no texto e grava capítulo e posição. Pronomes não são resolvidos na V1.
4. **Passada única (baseline).** O modelo propõe relações por capítulo, com tipo, classe, quem afirma e citação. O código descarta citação que não existe no texto.
5. **Candidatos.** Pares de pessoas mencionadas no mesmo parágrafo ou cena, no documento inteiro, que a passada única não cobriu ou cobriu com dúvida.
6. **Passadas dirigidas.** Para cada par candidato, o modelo recebe só os trechos do par e a lista de tipos da ontologia, com definições e quando não usar. Saída em JSON validado.
7. **Verificação cega.** Outro prompt recebe só a relação e as citações, sem o raciocínio nem a lente, e responde se sustentam. Busca também contraprova nas menções do par em todo o documento.
8. **Regras da ontologia.** Irreflexividade e tipo abstrato rejeitam; disjunção gera alerta.
9. **Gravação.** Relações viram `Claim` no grafo com estado `proposta` ou `verificada`; a aresta projetada é atualizada. Estado humano nunca é tocado.

**O que é código e o que é modelo:**

| Etapa | Código | Modelo |
| --- | --- | --- |
| Elenco | Nomes próprios, fusão por apelido idêntico | Funções, apelidos, quem é quem |
| Menções | Tudo | — |
| Relações | Validação de citação, chave, regras | Tipo, classe, quem afirma |
| Verificação | Contraprova por menções | Julgamento da prova |

**Níveis e lentes:** o nível define profundidade e custo (N1 só passada única; N2 com candidatos e dirigidas; N3 com contraprova completa). A lente restringe a famílias da ontologia (ex.: só relações de poder). Ambos ficam registrados em cada relação.

**Custo:** antes de rodar, o serviço estima tokens e custo pela extensão do texto, pelo nível e pelo modelo; depois, registra o custo real no MLflow.

## Qualidade e metas

A V1 é aceita com precisão de pelo menos 0,85 e recall de pelo menos 0,60 nas relações, medidos pela régua relaxada, em *O Processo*. As demais metas protegem a prova, o elenco e o custo.

| Medida | Meta da V1 | Onde |
| --- | --- | --- |
| Precisão das relações (relaxada) | ≥ 0,85 | Gabarito de *O Processo* (caps. 1, 2, 3, 5) |
| Recall das relações (relaxada) | ≥ 0,60 | Idem |
| Precisão estrita (com quem afirma) | Reportada, sem meta | Idem |
| Prova correta nos acertos | ≥ 0,90 | Evidência do sistema sobrepõe uma do gabarito |
| Recall do elenco | ≥ 0,90 | Pessoas do gabarito encontradas |
| Violação de pares de controle | ≤ 0,10 | Pares sem relação |
| JSON válido nas chamadas | ≥ 0,98 | Execução |
| Citação existente no texto | 1,00 | Garantido por código |
| Custo por obra | Registrado e estimado antes | MLflow |
| Ganho sobre a passada única | Reportado, sem meta | Comparação das execuções N1 e N2 |

**A régua precisa ser validada antes do sistema.** Por isso o plano começa fechando os gabaritos: o controle do capítulo 5 mede a divergência entre a anotação humana às cegas e a do modelo. Se a divergência for alta, os capítulos 1 a 3 são revistos por completo antes de qualquer meta valer.

**Gabaritos da V1:**

| Obra | Capítulos | Origem | Onde fica |
| --- | --- | --- | --- |
| *O Processo* | 1, 2, 3 | Modelo, revisado pelo Leon | data/golden/ (domínio público: pode ir para eval/gold/, a decidir pelo Leon) |
| *O Processo* | 5 | Humano às cegas + modelo, adjudicado | Idem |

**Análise de erros:** o relatório da avaliação e o modo análise da interface mostram, por par, acertos exatos, acertos no tipo pai, falsos positivos e falsos negativos. Cada rodada de ajuste do motor cita no relatório do bloco o que mudou e o efeito nas métricas.

**Amostra pequena:** com 4 capítulos, o gabarito tem algumas dezenas de relações, e uma relação muda a precisão em vários pontos. Todo relatório traz os números absolutos (acertos, falsos positivos, falsos negativos) ao lado das taxas, e o aceite não é declarado quando a diferença para a meta é menor que uma relação.

## ADRs

Dez decisões já estão registradas; onze decisões desta revisão do plano viram ADRs na tarefa F1.1, antes de qualquer código das fases seguintes. A numeração abaixo segue a ordem em que serão escritos.

**Já registrados** (confira a lista completa com `ls docs/adr`; 001, 002 e 007 não aparecem nesta conversa):

| ADR | Decisão |
| --- | --- |
| 003 | IDs estáveis (UUID e chaves naturais com sha256) |
| 004 | Offsets em code points sobre texto NFC, fim exclusivo |
| 005 | LlmEngine assíncrono; domínio síncrono |
| 006 | Tabela de transições de estado; humano nunca sobrescrito |
| 008 | Ingestão: documento.md como formato intermediário, cache por hash |
| 009 | Camada comum LayoutItem para vários conversores |
| 010 | Reconhecimento do MinerU Basic |
| 011 | Ontologia, claim\_key único, classe alegada, narrative\_scope |
| 012 | Gabarito: âncora W3C, várias evidências, prova em conjunto |
| 013 | MLflow atrás de RunTracker, só local |

**A escrever (decididos nesta revisão):**

| ADR | Decisão | Alternativas descartadas |
| --- | --- | --- |
| 014 | Grafo único com nós tipados pela ontologia; relação reificada como nó `Claim` mais aresta projetada; evento como nó central a partir da V3 | Um grafo por tipo; relação só como aresta |
| 015 | Neo4j Community atrás de `GraphStore`; projeto como propriedade `project_id` | PostgreSQL com Apache AGE; KùzuDB (arquivado); Neo4j Enterprise |
| 016 | Módulos agent-first: função de serviço com contrato; portas CLI, REST e MCP sem lógica; operação longa com job\_id | Lógica nas rotas; agente com acesso direto ao banco |
| 017 | Linguagem de filtro própria em JSON, ciente da ontologia, traduzida para Cypher | Expor Cypher ou SQL ao agente |
| 018 | Pipeline de extração: passada única como baseline, candidatos por menções no documento inteiro, passadas dirigidas, verificação cega com contraprova | Só passada única; só janela de coocorrência |
| 019 | Busca por termo "aparece junto" na V1; busca por sentido depois | Busca vetorial já na V1 |
| 020 | Roteador de conversores: Docling padrão; pdf.js no navegador como segunda opção futura | Trocar o Docling |
| 021 | Front em React com TypeScript e Vite no Cloudflare Pages; back em Docker na Oracle via Cloudflare Tunnel | Svelte; porta aberta no servidor |
| 022 | Política de conteúdo: obra protegida só local; servidor só domínio público; modelo só de provedor sem treino | Conteúdo protegido no servidor com login |
| 023 | Metas de qualidade da V1 (P ≥ 0,85, R ≥ 0,60 relaxada) e validação da régua antes do sistema | Sem meta numérica |
| 024 | Fila de tarefas e metadados em SQLite; Postgres ou Redis só se a concorrência exigir | Redis desde o início |

## Plano de desenvolvimento da V1

Sete fases, 31 tarefas, entre 244 e 371 horas de trabalho do Leon, incluindo planejamento, revisão e anotação. A 15 a 20 horas por semana, são de 13 a 25 semanas. (Revisão de 16/12/2026: F0.5 e F0.6 saíram com *O Alienista*; antes, 33 tarefas e 255 a 388 horas.) As estimativas são minhas, não padrão de mercado; a cota semanal do Claude Code pode alongar o calendário. Com o retrabalho de ajuste do motor, o limite superior é o mais provável.

**Premissas das estimativas:** cada tarefa de código passa pelo fluxo plano (Opus) → execução (Sonnet) → revisão (Opus) → PR; as horas contam o seu tempo de leitura, decisão, teste manual e anotação, não o tempo de máquina.

**Ordem:** F0 primeiro; logo depois, a primeira medição (F2.1 e F2.3), que roda só com o que já existe, sem Neo4j nem API. Depois F1, com F1.4 (MCP) só quando os contratos da F1.2 estiverem estáveis; então o restante da F2, e F3 a F6. F3 depende de F1.6 e F2.7; F4, de F1.3 e F3.1; F5, de F4.1.

**Portão da primeira medição:** com a passada única avaliada em *O Processo*, (a) recall relaxado abaixo de 0,45 → a correferência de pronomes entra na V1 e o plano é reestimado; (b) precisão e recall já nas metas → F2.4 a F2.6 viram opcionais e só entram se melhorarem as métricas; (c) entre os dois → o plano segue como está. A decisão vira ADR.

### F0 — Validar a régua (16 a 26 h)

| Id | Tarefa | Horas | Critério de aceite |
| --- | --- | --- | --- |
| F0.1 | Gabarito dos caps. 1 a 3: remover paratexto, trocar a citação do Franz, converter e validar | 2–4 | Gabarito válido, sem erros, com as rejeitadas registradas |
| F0.2 | Bloco do controle (§9 do B02): `gold template` e `gold compare` | 4–6 | Testes sintéticos; relatório de comparação estrito e relaxado |
| F0.3 | Anotação às cegas do cap. 5 e adjudicação com a do modelo | 4–6 | Concordância registrada no relatório; decisão sobre revisão dos caps. 1 a 3 |
| F0.4 | Revisão completa dos caps. 1 a 3 (provas extras, `modelo_revisado`) | 6–10 | Todas as relações com origem revisada ou removidas |
| F0.5 | ~~Ingestão de *O Alienista* e revisão do documento.md~~ | — | Fora da V1 (16/12/2026: *O Alienista* saiu) |
| F0.6 | ~~Gabarito de *O Alienista* (3 a 4 capítulos), modelo + revisão~~ | — | Fora da V1 (16/12/2026: *O Alienista* saiu) |

### F1 — Fundações (41 a 61 h)

| Id | Tarefa | Horas | Critério de aceite |
| --- | --- | --- | --- |
| F1.1 | ADRs 014 a 024 | 3–5 | Os onze ADRs aprovados e no site de documentação |
| F1.2 | Camada de serviços: operações como funções com contratos; CLI sobre ela | 8–12 | CLI atual reescrita sobre os serviços sem mudar comportamento; schemas no CI |
| F1.3 | API REST com FastAPI e OpenAPI; tipos TypeScript gerados | 6–10 | Todas as operações curtas da tabela de módulos expostas; teste de contrato |
| F1.4 | Servidor MCP local sobre os mesmos serviços | 4–6 | Um cliente MCP cria projeto, consulta e lista tarefas |
| F1.5 | Fila de tarefas em SQLite, com progresso, retomada e cancelamento | 6–8 | Tarefa interrompida retoma; get\_job mostra progresso |
| F1.6 | GraphStore e Neo4j: serviço Docker, restrições, índices, adaptador, testes com Neo4j no CI | 14–20 | Gravação idempotente de Claim e Evidence, com a aresta projetada na mesma transação; comando que reconstrói todas as projeções; teste de coerência entre Claims e projeções; CI verde com Neo4j |

### F2 — Motor de extração (88 a 132 h)

| Id | Tarefa | Horas | Critério de aceite |
| --- | --- | --- | --- |
| F2.1 | Elenco: passada do modelo + spaCy + revisão humana | 10–14 | Recall do elenco ≥ 0,90 nos gabaritos |
| F2.2 | Índice de menções e busca textual em português | 8–12 | Menções gravadas no grafo; busca devolve trechos e pessoas |
| F2.3 | Passada única (baseline N1) com Mistral, prompt versionado, RunFile, avaliação no MLflow | 8–12 | Execução avaliada em *O Processo*; métricas no MLflow; modelos padrão da passada e da verificação registrados; decisão do portão tomada |
| F2.4 | Candidatos por menções no documento inteiro | 10–14 | Recall de pares candidatos ≥ 0,90 contra os pares do gabarito |
| F2.5 | Passadas dirigidas (N2) com a ontologia no prompt | 14–20 | JSON válido ≥ 0,98; ganho de recall sobre N1 medido |
| F2.6 | Verificador cego com busca de contraprova | 12–16 | Precisão sobe sem perder mais de 5 pontos de recall; caso da mentira do Franz tratado |
| F2.7 | Gravação no grafo, estados e revisão humana (backend) | 8–12 | Reprocessar não altera estado humano; aresta projetada coerente |
| F2.8 | Rodadas de ajuste até as metas | 18–32 | P ≥ 0,85 e R ≥ 0,60 (relaxada) em *O Processo* |

### F3 — Consulta e exportação (20 a 32 h)

| Id | Tarefa | Horas | Critério de aceite |
| --- | --- | --- | --- |
| F3.1 | Linguagem de filtro → Cypher, ciente da ontologia | 10–14 | Família expande para tipos; filtro inválido gera erro claro; vizinhança < 1 s |
| F3.2 | Exportação JSON, CSV, GraphML, Markdown | 6–10 | Arquivo GraphML abre no Gephi; Markdown lista relações com prova |
| F3.3 | Ferramentas MCP completas: ingest, query, search, export, job | 4–8 | Um agente ingere um arquivo e exporta o grafo sem intervenção |

### F4 — Interface (57 a 84 h)

| Id | Tarefa | Horas | Critério de aceite |
| --- | --- | --- | --- |
| F4.1 | Esqueleto React + TypeScript + Vite, cliente gerado, CI do front | 6–10 | Build no CI; deploy de pré-visualização no Cloudflare Pages |
| F4.2 | Grafo com Cytoscape: vizinhança, filtros, legenda da ontologia | 20–28 | Todos os filtros do RF-11; carga < 2 s |
| F4.3 | Leitor com a prova destacada, capítulo e contexto | 10–14 | Clique numa aresta mostra todas as provas no texto |
| F4.4 | Busca por termo | 5–8 | Termo → trechos e pessoas "aparece junto" |
| F4.5 | Revisão humana: confirmar, rejeitar, trocar tipo, acrescentar prova | 8–12 | Decisão gravada e visível após reprocessar |
| F4.6 | Modo análise: execução × gabarito por par | 8–12 | Falsos positivos e negativos navegáveis; só local |

### F5 — Implantação (18 a 30 h)

| Id | Tarefa | Horas | Critério de aceite |
| --- | --- | --- | --- |
| F5.1 | Servidor Oracle: Docker Compose de produção, memória do Neo4j, backup diário | 8–12 | Reinício sem perda; restauração de backup testada |
| F5.2 | Cloudflare Pages, Tunnel e Access; deploy pelo CI | 6–10 | Nenhuma porta aberta; deploy a cada merge no master |
| F5.3 | Carga de *O Processo*, testes de fumaça, logs | 4–8 | Demo pública navegável; nenhum dado de obra protegida no servidor |

### F6 — Aceite da V1 (4 a 6 h)

| Id | Tarefa | Horas | Critério de aceite |
| --- | --- | --- | --- |
| F6.1 | Conferência dos critérios de aceite, relatório final e tag v1.0 | 4–6 | Todos os itens da seção seguinte marcados |

## Critérios de aceite da V1

A V1 é aceita quando todos os itens abaixo estiverem marcados e registrados no relatório final da F6.

**Produto**

- [ ] *O Processo* navegável na internet: escolher pessoa, ver vizinhança, filtrar por tipo, família, classe, estado e capítulo.
- [ ] Toda relação exibida abre a prova no texto, com capítulo e contexto.
- [ ] Busca por termo devolve trechos e pessoas que aparecem junto.
- [ ] Revisão humana grava decisões que sobrevivem a reprocessamento.
- [ ] Exportação em JSON, CSV, GraphML e Markdown com o filtro aplicado.

**Qualidade**

- [ ] Precisão ≥ 0,85 e recall ≥ 0,60 (relaxada) em *O Processo*.
- [ ] Prova correta em ≥ 0,90 dos acertos; recall do elenco ≥ 0,90.
- [ ] Comparação com a passada única registrada no MLflow.
- [ ] Régua validada: relatório do controle do capítulo 5 com a decisão tomada.

**Arquitetura e agentes**

- [ ] Todas as operações da tabela de módulos disponíveis em CLI, REST e MCP, com os mesmos contratos.
- [ ] Um agente, só pelo MCP, cria projeto, ingere um arquivo, consulta e exporta.
- [ ] Um tipo de nó novo de teste entra pela ontologia sem migração de banco (teste automatizado).

**Operação e segurança**

- [ ] Servidor sem portas abertas; deploy automático a cada merge.
- [ ] Backup diário com restauração testada.
- [ ] Nenhum texto de obra protegida no servidor, no Git ou nas imagens (verificado por teste e gitleaks).
- [ ] make ci e CI do GitHub verdes; documentação atualizada no site.

## Riscos

Os três maiores riscos são o recall do motor ficar abaixo da meta, a régua (gabarito feito por modelo) estar inflada e a cota do Claude Code alongar o calendário.

| Risco | Efeito | Mitigação |
| --- | --- | --- |
| Recall abaixo de 0,60 | V1 não fecha | Candidatos por menções no documento inteiro; relaxar a meta só com decisão registrada em ADR |
| Gabarito inflado ou com erro | Métricas sem significado | Controle do cap. 5 antes do motor; revisão completa se a concordância for baixa |
| Cota semanal do Claude Code | Calendário dobra | Blocos pequenos; sessões divididas; tarefas de anotação e revisão nas semanas sem cota |
| Falta de capacidade na Oracle Always Free | Sem servidor | Criar a instância cedo; alternativa: rodar local com Tunnel durante a demo |
| Memória do Neo4j em 12 GB junto com a API | Lentidão ou queda | Limites de heap e page cache fixados; grafos pequenos na V1 |
| Custo de modelo por obra | Gasto inesperado | Estimativa antes de rodar; nível N1 barato; modelos menores na passada dirigida |
| Personagem sem nome e pronomes | Relações perdidas | Elenco com funções; se a primeira medição der recall abaixo de 0,45, a correferência de pronomes entra na V1 (portão da F2.3) |
| Escopo crescer (lugares antes da hora) | V1 não termina | Lugares e eventos só pela ontologia, depois do aceite |
| Conteúdo protegido vazar | Problema legal | Política do ADR 022; testes de .gitignore e .dockerignore; gitleaks; obra protegida nunca vai ao Mistral gratuito (pode treinar com os dados): usa Ollama local ou o plano Scale |
| Ferramentas novas (Zensical, LadybugDB, versões do Neo4j) mudarem | Retrabalho | Versões fixadas; acesso ao banco só pelo GraphStore |

## Fluxo de trabalho

Cada tarefa do plano vira um bloco com plano, execução, revisão e PR. As regras abaixo já estão no CLAUDE.md e continuam valendo.

1. **Plano:** o Opus escreve `docs/plans/<bloco>.md`, estado proposto; o Leon decide e aprova.
2. **Execução:** `/clear`; o Sonnet, com Effort Medium, executa o plano aprovado, dividido em sessões quando o bloco é grande.
3. **Relatório:** verbatim em `docs/blocks/<bloco>.md`, com adendo de desvios e a seção Revisão humana do Leon.
4. **Revisão:** `/clear`; o Opus compara o diff com o plano.
5. **PR:** branch por bloco; `make check` e `make ci` verdes; check verde no GitHub; *Squash and merge*; selo Merged conferido; linha "Commit: squash do PR #N" no relatório.

**Regras que evitaram retrabalho até aqui:**

- Nunca commit no master; conferir `git branch --show-current` antes de commitar; hook pre-push local bloqueando push no master.
- Testes existentes não mudam em refatoração; mudança justificada no relatório.
- Nenhum arquivo de data/ lido inteiro; nenhum trecho da obra protegida em arquivo versionado.
- Imagens Docker só pelo Makefile e pelo compose; `docker image prune` depois de rebuild.
- Decisão de arquitetura nova vira ADR antes do código.

## V2 e V3

A V2 acrescenta lugares e várias fontes; a V3, eventos e linha do tempo. As duas usam a mesma stack e o mesmo modelo de grafo: cada etapa é ontologia, prompts, gabarito e telas novas, não uma reescrita.

### V2 — Lugares e várias fontes

| Etapa | Entrega | O que a stack já cobre | O que é novo |
| --- | --- | --- | --- |
| 1. Ontologia de lugares | Tipos de lugar e relações pessoa ↔ lugar | Ontologia, trava de ids, validação | Tipos e gabarito de lugares |
| 2. Extração de lugares | Elenco de lugares, menções, relações | Pipeline da V1 | Prompts e métricas de lugar |
| 3. Várias fontes no projeto | Livro 2 e 3 da trilogia, página da web | Source, conversores, roteador | Conversor de página da web (remoção de menus e anúncios) |
| 4. Identidade entre fontes | "O K. do livro 1 é o do livro 2" | Elenco e menções | Nó CanonicalEntity, SAME\_AS, proposta automática e decisão humana |
| 5. Interface | Filtro por fonte e por lugar; grafo unido ou por fonte | Grafo e filtros da V1 | Telas de união e de lugar |
| 6. Opcional | Conversor no navegador com pdf.js | Camada comum LayoutItem | Porte para TypeScript |

### V3 — Eventos e linha do tempo

| Etapa | Entrega | O que a stack já cobre | O que é novo |
| --- | --- | --- | --- |
| 1. Ontologia de eventos | Tipos de evento, papéis de participação, critério de granularidade | Ontologia, participation no domínio | Tipos, papéis e gabarito de eventos |
| 2. Extração por cena | Eventos com participantes, lugar e tempo | LlmEngine, verificação cega | Segmentação em cenas; fusão de menções do mesmo evento |
| 3. Linha do tempo | Eventos alinhados no tempo, filtro por lugar e período, "quem estava lá" | story\_order nos Claims | Tela de linha do tempo; data absoluta quando houver |
| 4. Algoritmos de grafo | Centralidade, comunidades, caminhos | Neo4j GDS Community | Telas de análise |
| 5. Busca por sentido e perguntas | Busca vetorial; agente responde perguntas em linguagem natural sobre o grafo | Índice vetorial do Neo4j, MCP, linguagem de filtro | Agente de consulta, avaliação das respostas |

**Quando a stack deixa de bastar:** vários usuários com dados isolados e alta concorrência pedem Neo4j Enterprise ou AuraDB, ou outro motor atrás do GraphStore; fila com muitos processos pede Postgres ou Redis; jornais em volume pedem ingestão em lote e deduplicação de notícias.

## Dúvidas de implementação

Respostas curtas para as perguntas que vão aparecer durante a execução; cada uma aponta para a seção ou o ADR que decide.

**Onde roda a conversão de PDF?** Na máquina local, com Docling em Docker. O servidor recebe só o resultado (canônico e elenco) de obras de domínio público. ADR 020 e 022.

**O que acontece se eu editar o documento.md depois de extrair?** O hash do canônico muda; o sistema recusa avaliar até o `fill-offsets` reposicionar as provas pelas citações. Relações cuja citação sumiu viram erro listado, nunca chute. Estados humanos ficam.

**Como uma decisão humana sobrevive a reprocessamento?** A relação é encontrada pela claim\_key, que não depende de execução; a tabela de transições (ADR 006) impede o processamento automático de mudar estado humano.

**Como o grafo de um projeto fica separado do outro, se o Neo4j Community tem um banco só?** Todo nó leva `project_id`; toda consulta passa pelo serviço, que sempre filtra por ele; a restrição única é (project\_id, id). ADR 015.

**Como um agente incrementa o grafo com uma página da web?** Na V2: `ingest_document(project, url)` → tarefa → conversão, elenco, extração, identidade entre fontes → novos Claims no mesmo projeto. Na V1, a mesma ferramenta aceita arquivos; a página entra quando o conversor da web existir.

**Como o agente consulta e exporta num formato específico?** `query_graph` com a linguagem de filtro e `export(project, filtro, formato)`. Formato novo é um exportador plugável, sem mudar a consulta.

**Como entra um tipo de nó novo?** Ontologia (tipo e relações), prompt de extração, gabarito, legenda na interface. Nenhuma migração: o rótulo é criado no Neo4j na primeira gravação. Um teste da V1 garante isso.

**Por que a relação é um nó Claim e não uma aresta?** Porque tem várias provas, estado e proveniência, e o Neo4j não liga aresta a aresta. A aresta direta entre as pessoas é derivada, para navegação e algoritmos. ADR 014.

**Por que não deixar o modelo fazer tudo numa passada?** Ele perde detalhe em textos longos, parafraseia a citação e não liga contraprova distante. A passada única existe e é o baseline; as outras etapas só ficam se aumentarem as métricas.

**Quanto custa?** Infraestrutura: zero, dentro dos limites gratuitos da Oracle e do Cloudflare. Modelo: Mistral no plano gratuito na V1; mesmo assim, o custo equivalente é estimado antes de cada extração e registrado depois, para quando houver troca de plano ou de provedor.

**Como trocar o Neo4j, se precisar?** Outro adaptador do GraphStore e uma exportação e importação dos nós e arestas. A linguagem de filtro protege a interface e os agentes da troca.

**O B02b ainda existe?** Não como bloco: as telas de avaliação viram o modo análise da interface (F4.6). Métricas e comparação ficam no MLflow.

**O módulo de ingestão serve para outro projeto?** Sim: ele não importa nada do domínio de relações (seção de módulos). Pode virar pacote próprio quando houver o segundo uso.
