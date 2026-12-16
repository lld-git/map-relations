# Status — atualizado em 2026-12-16 (branch adr-plano-v1: F1.1 concluída, ADRs 014 a 024 aceitos)

Plano da V1 ([plano-projeto.md](plano-projeto.md)): F0 → primeira medição (F2.1, F2.3) → F1 →
resto da F2 → F3 a F6; fases e situação em [phases.md](phases.md). Daqui em diante só a
numeração F: cada tarefa (F0.3, F2.1…) é um bloco. Os blocos B e checkpoints C antigos estão
mapeados para as tarefas F no fim do `phases.md`; os já concluídos mantêm o nome abaixo, como
histórico. Obra da V1: *O Processo*, edição em domínio público, demonstração pública e teste
interno (*O Alienista* saiu da V1 em 2026-12-16).

## Concluído

- **B02a** — ontologia de relações, branch `b02a-ontologia` (sem push).
  YAML versionado com trava de ids, `Ontology`, artefatos gerados, `claim_key`
  lendo a simetria do `RelationType` (com `asserted_by` e `narrative_scope` na
  chave, classe fora), `rules.new_claim` (rejeita abstrato, obsoleto e
  reflexivo; disjunção é alerta), classe `alegada`, `narrative_scope`.
  `vigia` renomeado para `exerce_vigilancia_sobre` antes de publicar a trava.
  270 testes. ADR 011. Relatório: [docs/blocks/B02a.md](blocks/B02a.md).
- **B01b** — relações simétricas: `RelationType.symmetric`, `claim_key` ordena
  sujeito/objeto quando simétrico; ADR 003 e schema atualizados; 3 novos testes.
  Relatório: [docs/blocks/B01b.md](blocks/B01b.md).
- **B00** — fundação: projeto Python (uv), pytest, ruff, mypy, CI.
  Relatório: [docs/blocks/B00.md](blocks/B00.md).
- **B00b** — Docker: multi-stage prod/dev, compose (app, painel em
  127.0.0.1:8010, docling-stub), appuser, CI em contêiner.
  Relatório: [docs/blocks/B00b.md](blocks/B00b.md).
- **B01** — core: 15 modelos Pydantic, chaves de upsert, tabela de transições,
  Protocols, 15 JSON Schemas gerados com verificação no CI.
  Relatório: [docs/blocks/B01.md](blocks/B01.md).
- **B04 (parte antecipada)** — contrato de ingestão: IngestResult, texto
  canônico NFC, mapa de parágrafos com locate(offset) → "cap. X, § Y",
  pdf_loader adaptado, relatório de revisão em data/processed/<hash>/.
  Relatório: [docs/blocks/B04.md](blocks/B04.md).
- **B04-docs** — CLI (`python -m map_relations ingest`), Dockerfile
  multi-stage, Makefile, README, architecture.md, mapa do projeto
  (imports.svg, codigo_morto.txt, fluxo.md, arquivos.md), phases.md.
  Relatório: [docs/blocks/B04-docs.md](blocks/B04-docs.md).
- **B04-pkg** — map_relations instalável (hatchling): imports `map_relations.*`,
  sem PYTHONPATH; editável na dev, não editável na prod; CI com cache GHA.
  Relatório: [docs/blocks/B04-pkg.md](blocks/B04-pkg.md). ADR 007.
- **B04b-prova** — correções genéricas no canônico (letras espaçadas,
  precedência de títulos explícitos, alertas de capítulo vazio e de regra de
  maiúsculas); serviço docling real + `make compare` / `make compare-all` com
  relatório pdf_loader × Docling; eval/pdfs/ preparado para 3–5 PDFs do Leon.
  Relatório: [docs/blocks/B04b-prova.md](blocks/B04b-prova.md).
- **B04c** — Markdown intermediário único (ADR 008): conversores
  (Docling/pdf_loader/TXT/pandoc) geram documento.md revisável com
  `<!-- p.N -->`; parser único → IngestResult (subtítulo e página no
  contrato); layout data/processed/<hash_do_arquivo>/ com cache Docling por
  versão+opções; CLI ingest/prepare/compare/clean; make ingest roda o Docling
  no cache miss; clean-processed lista órfãs (APPLY=1 remove).
  Relatório: [docs/blocks/B04c.md](blocks/B04c.md).
- **B04c (ajustes 2026-11-13)** — alertas calculados sobre o documento.md
  atual, com seção "Da conversão" marcando resolvidos; Docling por faixas de
  40 páginas em processos separados (merge nos MdBlocks, página absoluta, regra
  de parágrafo na fronteira). O documento de teste inteiro (379 p.) convertido sem OOM,
  pico 2,45 GiB por faixa. Relatório: [docs/blocks/B04c.md](blocks/B04c.md).

## Concluído (cont.)

- **B04d (Opção B, completo)** — branch `b04d-cabecalho`. Camada comum de
  layout entre conversores: `ingest/layout.py` com `LayoutItem`/`BBox`/
  `LayoutLabel` (fase 0); adaptador Docling devolve `LayoutItem` via
  `DOCLING_LABEL_MAP` exaustivo sobre `DocItemLabel` — `docling-core` entrou
  como dependência de dev só para esse teste (fase 1); `join_crossing_items`,
  `classify_titles` (as 4 mensagens de alerta citadas no plano, preservadas
  literalmente) e `drop_page_furniture` saem do Docling/`canonical.py` para
  `layout.py`, um commit por regra (fase 2). `is_explicit_heading`/`_despace`
  também saíram de `canonical.py` para `layout.py`; `canonical.py` mantém os
  dois como re-export.
  Fase 3: `canonical.pdf_pages_to_blocks` vira adaptador — remoção de
  cabeçalho/rodapé/número de página passa a `layout.drop_page_furniture`
  (sobre a 1ª/última linha não vazia de cada página) e a junção de parágrafo
  entre páginas passa a `layout.join_crossing_items`; `classify_headings`
  (precedência de títulos do pdf_loader) fica onde estava.
  Fase 4: extraído `canonical.layout_items_to_blocks` (o pós-processamento
  comum que `pdf_pages_to_blocks` já fazia); TXT e pandoc passam a usá-lo em
  vez de chamar `classify_headings` direto, virando `LayoutItem` numa só
  faixa, sem `page` nem `bbox` — confirma que isso desliga a regra de borda
  sem caso especial.
  Fase 5 (regra nova, Opção A): `layout.compute_body_band` (percentis 5º/95º
  das bboxes dos itens de corpo do documento inteiro; não confiável com
  menos de 3 páginas com bbox) e `layout.apply_body_band` — cabeçalho/rodapé
  **dentro** da faixa volta a ser texto, na posição original (com alerta de
  reclassificação, para o report.md); **fora**, continua removido; número
  de página fora da faixa é removido mesmo rotulado `text`; dentro, é
  mantido.
  Fase 6: `docling_compare.compare` passou a operar sobre `LayoutItem[]` em
  vez do JSON nativo do Docling — `CONVERTERS` em `__main__.py` registra
  `docling` e `pdf_loader`, e `make compare --converter <nome>` escolhe qual
  comparar contra o pdf_loader; reconhecimento do MinerU Basic rodado uma
  vez (ADR 010), sem adaptador.
  **Decisão do E2** (fechada nesta sessão, Leon): bloco sem pontuação final
  une ao seguinte mesmo que comece com maiúscula (nome próprio, ex. "K." no
  início de página), exceto se o seguinte começa com travessão de fala, é
  título ou item de lista, ou se o anterior é título — implementado em
  `layout._continues_paragraph`/`join_crossing_items`; testes E2 nas duas
  rotas (unidade em `test_layout.py`; ponta a ponta em
  `test_docling_ranges.py` e `test_ingest_contract.py`).
  `classify_titles` (Docling) e `canonical.classify_headings` (pdf_loader)
  **não foram unificadas** — ver Pendências.
  213 testes verdes (209 de antes + 4 do E2). ADR 009 (Opção B) e ADR 010
  (MinerU). `data/processed` apagado e regerado do zero com `o_processo.pdf`:
  129 páginas, 1399 parágrafos, 10 capítulos, 0 itens removidos, 0 alertas
  ativos; 0 itens reclassificados pela faixa do corpo (este PDF não tem
  cabeçalho/rodapé/numeração repetida no corpo — já sabido do B04b-prova, a
  faixa simplesmente não teve o que corrigir). `make check` e os dois jobs
  do CI (test + build-prod) verdes localmente. Plano completo e relatório:
  [docs/plans/B04d.md](plans/B04d.md), [docs/blocks/B04d.md](blocks/B04d.md).
  **Mesclado no master** via PR #2 (2026-11-20, commit `5b3fb28`).
- **B04e** — branch `b04e-subtitulo`, a partir do master com o B04d já
  mesclado. Correção genérica no E2: o primeiro bloco depois de um título
  explícito de capítulo (o subtítulo, ex. "Conversa com a senhora
  Grubach...") nunca é unido ao seguinte por `join_crossing_items` — evita
  fundir um subtítulo sem ponto final com a primeira frase da página
  seguinte. Exceção preservada: palavra hifenizada na fronteira continua
  unida mesmo logo depois de um título (é a mesma palavra partida, nunca
  um subtítulo) — sem isso um teste real de hifenização quebrava.
  `layout.detect_chapter_subtitle_alerts` gera o alerta "possível
  subtítulo de capítulo" para esse bloco quando tem até 15 palavras e não
  termina em pontuação final, ligado nas duas rotas (Docling via
  `items_to_blocks`; pdf_loader/TXT/pandoc via `layout_items_to_blocks`).
  4 testes novos (217 no total). `make check` e os dois jobs do CI (test +
  build-prod) verdes localmente. Relatório: [docs/blocks/B04e.md](blocks/B04e.md).

- **B04f** — branch `b04f-falas`, a partir do master com o B04e já mesclado.
  Travessão/hífen de fala não se perdia mais na extração, mas sobrevivia só
  até o `documento.md`: editores Markdown liam a linha como item de lista.
  Duas correções: (1) `convert_docling.items_to_blocks` agora usa
  `marker + " " + text` para item `list_item` do Docling (o marcador já
  chegava em `LayoutItem.marker`, mas não era usado ao montar o bloco);
  (2) `markdown.render_markdown`/`parse_blocks` escapam com `\` só o início
  de linha de parágrafo que começa com `-`, `–`, `—` ou `―` — o canônico não
  muda, só o `.md` deixa de ser lido como lista; hífen no meio da linha
  continua sem escape. 3 testes novos (220 no total):
  `test_list_item_keeps_docling_marker_as_dash_prefix` em
  `test_docling_ranges.py`; `test_leading_dash_escaped_in_md_but_not_in_canonical`
  e `test_dash_in_middle_of_line_is_not_escaped` em `test_markdown.py`.
  `make check` (lint/typecheck/schema-check/test, escopados a
  research/tests/scripts — ver nota abaixo) e os dois jobs do CI (test +
  build-prod, reproduzidos localmente a partir de uma cópia limpa do índice
  do git, sem os arquivos não versionados) verdes. Sem push desta sessão.

- **Infra (mesma sessão, após o B04f)** — resolvida a nota acima sobre
  `golden_scripts/`: `pyproject.toml` agora exclui `golden_scripts/` do
  ruff (`[tool.ruff] extend-exclude`) e do mypy (`[tool.mypy] exclude`,
  junto com `docs/mapa/vulture_whitelist.py` — achado ao tirar a restrição
  manual de escopo: esse arquivo não é código executável do projeto,
  mesma categoria do `golden_scripts/`, e `mypy .` sem exclusão o
  rejeitava com "Cannot access instance-only attribute"). `make typecheck`
  e o job `test` do CI passaram a rodar `mypy .` (sem a lista manual
  `research tests scripts`); `make lint` já rodava `ruff check .`.
  `.dockerignore` já excluía `golden_scripts/` e `data/golden/` (preso no
  working tree, nunca comitado — comitado agora junto). A imagem Docker
  local (`maprelations-app`) estava com `golden_scripts/` preso de uma
  camada `COPY` anterior ao `.dockerignore` atual; reconstruída do zero,
  confirmado que não aparece mais. `make check` roda o projeto inteiro
  sem restrição manual de escopo, verde (220 testes).
  Imagens Docker padronizadas: `painel` não tem mais `build:` próprio —
  usa `image: maprelations-app`, a mesma do serviço `app` (nomeada
  explicitamente no compose, igual ao nome que o Compose já gerava, agora
  fixo); a tarefa `build-prod` do CI já usava `map-relations-prod` (sem
  mudança). Registrado em CLAUDE.md (princípio 14): nome de imagem só vem
  do Makefile/docker-compose.yml, nunca `docker build`/`tag` manual fora
  disso, e `docker image prune` depois de todo rebuild — a VM do Docker
  Desktop aqui tem pouco espaço (ficou em ~2 GiB livres durante esta
  sessão; `docker image prune -f` e `docker builder prune -f` liberaram
  o suficiente para a imagem `dev` reconstruir).

- **B02** — gabarito, avaliação e MLflow, branch `b02-gabarito` (sem push). Fases 0 a 3 e a
  revisão do formato: `make ci`, `GoldFile`/âncora/`validate_gold`, `gold fill-offsets`,
  `gold convert-draft` (ADR 012). Fases 4 e 5 (2026-11-25): `RunFile`; `eval` com medida
  estrita e relaxada, linha de atribuição, acerto no tipo pai, pares de controle, texto
  encaixado à parte e prova medida à parte da relação; `RunTracker` com `NullTracker` e
  `MlflowTracker`, serviço `mlflow` em 127.0.0.1:5010 com dados em `./mlflow_data/`, recusa
  de endereço fora da máquina (ADR 013). `eval/reports/*` e `mlflow_data/` fora do Git.
  465 testes; `make check` e `make ci` verdes. A fase 6 (§9) saiu do bloco.
  Relatório: [docs/blocks/B02.md](blocks/B02.md).

- **B02c** — capítulo de controle, branch `b02c-controle` (a partir do master com o B02;
  sem push). `gold template` (arquivo às cegas: cabeçalho, regras e entidades; nunca
  sobrescreve) e `gold compare` (humano como referência; motor do `eval` com medidas
  estrita e relaxada; nomes → ids por alias; só evidência que apoia conta como prova;
  divergências por relação com `cap. X, § Y`, sem trechos). `make gold-template`,
  `make gold-compare`. 480 testes (15 novos, incluindo alegada com evidência que contradiz);
  `make check` e `make ci` verdes. Relatório: [docs/blocks/B02c.md](blocks/B02c.md).
- **docs-site** — branch `docs-site`, a partir do master (B02 já mesclado), sem push.
  (1) **`make ci` × CI:** o `make ci` passava porque o build lia o contexto por stdin
  (`git archive | docker build -`) e o Docker **não aplica o .dockerignore a um tar por
  stdin**; o CI usa o checkout, aplica, e o `.dockerignore` excluía `eval/reports/`
  inteiro (falha em `test_reports_folder_is_tracked_only_through_gitkeep`, run
  45700812203). Já corrigido no master (3410708); agora o `make ci` extrai o índice do Git
  para `/tmp/maprelations-ci-context` e usa a pasta como contexto (alvo `ci-context`),
  conferido: a imagem não tem mais `docs/`. Teste de regressão em `tests/test_ci_sync.py`.
  (2) Seção B02b do CLAUDE.md reescrita (métricas, histórico e comparação no MLflow;
  painel só com as cinco telas de domínio), com a aprovação do Leon. (3) Criados
  [docs/blocks/B04f.md](blocks/B04f.md) e [docs/README.md](README.md). (4) Site com
  Zensical 0.1.3: serviço `docs` (perfil `docs`, `docker/docs/Dockerfile`, imagem
  `maprelations-docs`) em 127.0.0.1:8020, `make docs`/`docs-stop`/`docs-build`, `site/` no
  .gitignore e no .dockerignore, navegação em `zensical.toml`. Diagramas Mermaid conferidos
  em Chrome headless: aparecem, mas o Zensical os carrega de unpkg.com, então precisam de
  internet (limitação registrada em docs/README.md). URLs locais no CLAUDE.md.
- **B02d** — mesclado no master (PR #10, squash). Schema do
  gabarito com `rejected_relations` (mesmo formato das relações + `rejection: {reason, by,
  date, chapters}`, evidências opcionais, inclusive as que contradizem; mesma chave nunca
  nas duas listas) e `revision_log` (só acréscimos: `date`, `actor`, `action`
  criou|alterou|rejeitou|restaurou, `relation_id`, `field`, `before`, `after`, `reason`;
  evidência citada pelo id estável `evidence[e_…]`; `gold validate --previous`/`PREV=`
  confere que o log só cresceu). Troca de identidade = rejeitar a antiga e criar a nova.
  `eval`: claim que casa com uma rejeitada e tem evidência num dos `rejection.chapters` é
  falso positivo na categoria "rejeitada conhecida" (relatório e MLflow, `fp.<medida>.*`);
  no tipo pai pode ainda ser acerto. `gold validate` alerta rejeitada com `by = modelo`.
  `gold compare`, `gold template` e `fill-offsets` tratam os campos novos. `gold migrate`
  (uso único) migrou `processo.gold.json`: 36 relações, 6 rejeitadas, 70 itens no log,
  0 erros, 7 avisos; original em `processo.gold.pre-b02d.json`. `data/` fora do ruff e do
  mypy. 535 testes (54 em `tests/test_gold_rejected.py`); `make check` e `make ci` verdes.
  Adendo no ADR 012. Relatório: [docs/blocks/B02d.md](blocks/B02d.md).
- **adr-plano-v1** (F1.1) — branch `adr-plano-v1`, a partir do master com o B02d, sem push.
  ADRs 014 a 024 escritos (contexto, decisão, alternativas, consequências; estado
  **proposto**), com o Mistral como modelo padrão no ADR 018 e, no ADR 022, a regra de obra
  protegida (revista na sessão 2, abaixo). `docs/plano-projeto.md`
  versionado; fases F0 a F6 e o portão da primeira medição em `docs/phases.md`. ADRs, plano e
  fases na navegação do `zensical.toml`; `tests/test_docs_nav.py` falha se algum .md de
  docs/adr, docs/blocks ou docs/plans estiver fora dela (vale no `make check`; na imagem do
  CI é pulado, porque `docs/` fica fora pelo .dockerignore). `zensical.toml` montado no
  serviço `app`. Pendência do B02d (evidência com o mesmo id na mesma relação = erro) já
  estava no código; ganhou testes para rejeitadas. 541 testes; `make check` e `make ci`
  verdes. Relatório: [docs/blocks/F1.1.md](blocks/F1.1.md).
  **Sessão 2 (2026-12-16):** CLAUDE.md reconciliado com o plano (níveis N1–N3 do ADR 018,
  com a correspondência dos antigos N0–N5 no ADR; interface em TypeScript pelo ADR 021;
  proibidos LangChain, LangGraph, Langflow e semelhantes, SDK do MCP permitido). Critério da
  F0.1: "gabarito válido, sem erros, com as rejeitadas registradas" (atendido). KùzuDB
  arquivado em outubro de 2025 (ADR 015). Mistral gratuito pode treinar com os dados: obra
  protegida usa Ollama local ou o plano Scale; primeira medição com o Mistral gratuito em
  *O Alienista* e Ollama local em *O Processo*; limite de requisições conferido no painel ao
  criar a conta (ADR 018, 022 e 023, plano).
  **Sessão 3 (2026-12-16), F1.1 concluída:** ADRs 014 a 024 **aceitos**. *O Processo*, numa
  edição em domínio público, passa a ser demonstração pública e teste interno; *O Alienista*
  sai da V1 (F0.5 e F0.6 fora; plano com 31 tarefas e 244 a 371 h); primeira medição com o
  Mistral gratuito em *O Processo* (ADR 018, 021, 022, 023, plano, `architecture.md`).
  `phases.md` com a tabela de correspondência: C1 → portão da F2.3 + comparação N1 × N2 no
  MLflow (F2.5); C1b → F2.5, F2.6 e F2.8; C2 e B09, B13 a B15, B17 → fora da V1; demais blocos
  apontam para a tarefa F; texto antigo marcado como substituído. CLAUDE.md e este arquivo
  passam a usar só a numeração F.

## Pendências

Nomeadas pela tarefa F (correspondência no fim do `phases.md`):

- **F0.1 (Leon): confirmar as 6 rejeitadas com `by = modelo`** em `processo.gold.json`
  (r_5da53d3e756f, r_8914780ac4c4, r_38ecad1f06c5 e as três substituídas na migração:
  r_fe9d16c2265e → r_c4153add951c, r_538dcbd2e453 → r_1642d9961603,
  r_ac215fc90207 → r_de1f5167f615), trocando `by` para `humano` e registrando no log; e
  rever r_3c8a554c061e (`provas_em_conjunto = suficiente` com soma 3 < corte 4).

- **F0.3:** controle do cap. 5. `gold template` e `gold compare` prontos (F0.2); faltam a
  anotação do modelo, a anotação às cegas do Leon e a adjudicação.
- **F0 (Leon):** decidir se o `processo.gold.json` vai para `eval/gold/` (versionado), agora
  que a edição de *O Processo* é de domínio público; até lá, fica em `data/golden/`.
- **F1.2 (ingestão):** leitura de TXT e EPUB; Docling atrás do roteador (ADR 020). O
  `url_loader` (página da web) fica para a V2; hoje é o único candidato real em
  `codigo_morto.txt`.
- **F1.2:** `classify_titles`/`classify_headings` não unificados. Os dois sinais fracos de
  título são de natureza diferente — `classify_titles` lê `LayoutItem.label is
  LayoutLabel.titulo` (sinal estrutural do conversor) e promove um título fraco adjacente a
  um forte para `subtitulo`; `classify_headings` lê uma heurística de texto (linha toda em
  maiúsculas) e não tem o conceito de subtítulo. Unificar exige decidir se o pdf_loader passa
  a ter subtítulo (mudança de comportamento) e marcar `LayoutLabel.titulo` nas linhas em
  maiúsculas do pdf_loader antes do `join_crossing_items`. Decisão do Leon sobre o subtítulo.
- **F2 (primeira tarefa):** tornar públicas, num módulo `matching`, as funções de alinhamento
  usadas por `eval` e `gold compare` (meia hora).
- **F2.3:** `make eval` roda contra a obra real assim que houver uma execução do extrator;
  calibrar pesos e corte da prova em conjunto (ADR 012).
- **F5.2 (Leon):** decidir o `LICENSE` do repositório antes da demo pública. A licença do MinerU (lida do pacote, ADR 010) é Apache 2.0 + termos adicionais do MinerU
  Team (uso comercial livre até 100M MAU/USD 20M de receita mensal; atribuição obrigatória se
  expuser parsing via MinerU a terceiros).
- **Leon:** adicionar 3–5 PDFs de diagramação variada em data/raw/ e listá-los em
  eval/pdfs/conjunto.txt; depois `make compare-all`.
- **Leon:** revisão humana dos relatórios antigos em docs/blocks/ (B04, B04-docs, B04-pkg,
  B04b-prova, B04c) e dos da F1.1.
- Medir o peso do `mlflow-skinny` na imagem dev.
- Limitações conhecidas da ingestão: subtítulo em caixa mista grudado no título pelo Docling
  (corrigido na revisão humana do documento.md); no pdf_loader, parágrafo que atravessa
  página sem hífen vira dois (o Docling resolve).


## Decisões recentes (com o número do ADR)

- ADR 001 — CVEs da imagem base: 2 corrigidos (zlib1g), 47 aceitos sem fix.
- ADR 002 — Docker Desktop: `user: "0:0"` no compose local; appuser na imagem.
- ADR 003 — UUID como identidade + chaves de conteúdo para upsert.
- ADR 004 — offsets em code points sobre texto NFC.
- ADR 005 — só LlmEngine.complete é async; tarefas com gather + semáforo.
- ADR 006 — tabela de transições de estado; ChangeLog em toda mudança.
- ADR 007 — map_relations como pacote instalável (hatchling); sem PYTHONPATH.
- ADR 008 — Markdown estruturado como formato intermediário único.
- ADR 009 — B04d: camada comum de layout entre conversores (Opção B).
- ADR 010 — Reconhecimento do MinerU Basic: campos reais, licença, custo.
- ADR 011 — Ontologia de relações versionada; `claim_key` pelo RelationType; `alegada`.
- ADR 012 — Formato do gabarito, âncora de evidência e leitura do gabarito pelo `eval`;
  adendo B02d: `rejected_relations` (com `chapters`), `revision_log`, id estável da evidência,
  troca de identidade = rejeitar e criar, e o falso positivo "rejeitada conhecida".
- ADR 013 — MLflow atrás de `RunTracker`; endereço fora da máquina recusado.
- ADRs 014 a 024 — **aceitos em 2026-12-16** (plano da V1, F1.1): grafo único com `Claim` reificado (014);
  Neo4j Community atrás de `GraphStore` (015); serviços agent-first com portas CLI/REST/MCP
  (016); linguagem de filtro em JSON (017); pipeline de extração com Mistral padrão (018);
  busca "aparece junto" (019); roteador de conversores (020); React no Cloudflare Pages e
  back na Oracle via Tunnel (021); política de conteúdo, com *O Processo* em domínio público como obra da V1 (022);
  metas da V1 (023); fila em SQLite (024).

## Handoff

**F1.1 concluída (2026-12-16):** ADRs 014 a 024 aceitos; branch `adr-plano-v1`, sem push.
Falta o Leon revisar `docs/blocks/F1.1.md` e mesclar. Obra da V1: *O Processo*, edição em
domínio público (demo pública e teste interno); primeira medição com o Mistral gratuito.

**Próximas tarefas:** F0.3 (controle do cap. 5: anotação do modelo, anotação às cegas do Leon,
adjudicação com `gold compare`), F0.4 (revisão completa dos caps. 1–3, se a F0.3 pedir); em
seguida a primeira medição, F2.1 (elenco) e F2.3 (passada única com Mistral e portão). Antes,
o Leon confirma as 6 rejeitadas da F0.1 (ver Pendências).

**Regras de trabalho:** cada tarefa é um bloco com o id F (`docs/plans/F0.3.md`,
`docs/blocks/F0.3.md`, branch com o id); nada de numeração B ou C. Antes de editar o gabarito:
cópia e `make gold-validate GOLD=… PREV=<cópia>`. Ao criar .md em docs/adr, blocks ou plans,
acrescentar ao `zensical.toml` (o `make check` falha se faltar). Como retomar: `make check`
verde; `make ci` exige `git add` antes.

### Handoffs anteriores (numeração antiga, só registro)

**B02d (2026-12-16):** ver o bullet "B02d" em Concluído. Migração do `processo.gold.json`
feita (0 erros, 7 avisos; original em `data/golden/processo.gold.pre-b02d.json`). Falta o
Leon revisar `docs/blocks/B02d.md`, confirmar as 6 rejeitadas pelo modelo (ver Pendências)
e mesclar `b02d-rejeitadas` (sem push). Daqui em diante, antes de editar o gabarito, guardar
uma cópia e validar com `make gold-validate GOLD=… PREV=<cópia>` (log só de acréscimos);
troca de tipo, sujeito, objeto, `asserted_by` ou escopo = rejeitar a antiga e criar a nova.
Como retomar: `make check` verde; `make ci` exige `git add` antes.

**docs-site (2026-11-25):** ver o bullet "docs-site" em Concluído. Falta só o Leon revisar e
mesclar. O que segue abaixo (B02) continua valendo: bloco do §9 ainda por abrir, `processo.gold.json`
ainda por gerar. Ao criar arquivo em docs/adr, blocks ou plans, acrescentar em `zensical.toml`.

**B02 concluído** na branch `b02-gabarito` (sem push), nas fases 0 a 5 e 7 do plano
([docs/plans/B02.md](plans/B02.md)); relatório em [docs/blocks/B02.md](blocks/B02.md). 465
testes; `make check` e `make ci` verdes.

**Decisão sobre o fluxo (Leon):** depois do commit de fechamento, o **B02 é mesclado no master**
e o **§9 vira um bloco separado** (capítulo de controle: `gold template`, `gold compare`,
anotação do modelo para o cap. 5 e anotação às cegas do Leon; a fase 6 saiu do B02). Esse
bloco novo abre numa branch própria a partir do master já com o B02, e ainda precisa de
nome, de plano e de definir quem gera a anotação do modelo para o cap. 5.

**O que ficou pronto nas fases 4 e 5:**
- `eval --run <RunFile> --gold <gabarito> [--canonical …] [--track]` / `make eval RUN=… GOLD=…
  [CANONICAL=…] [TRACK=1]`. Medida estrita (com `asserted_by`) e relaxada (sem `asserted_by`
  nem classe); linha de atribuição; acerto no tipo pai; pares de controle; texto encaixado à
  parte; prova medida à parte da relação (evidência do extrator sobrepõe a do gabarito ou cobre
  o conjunto declarado). Só relações provadas são positivos; as sem prova são ignoradas.
  Relatório em `eval/reports/<run_id>/` (fora do Git); código de saída 0 ou 2.
- MLflow: `make mlflow` (http://127.0.0.1:5010, dados em `./mlflow_data/`), `make mlflow-stop`;
  `RunTracker` recusa endereço fora da máquina; só números e ids vão ao servidor, o relatório
  vai como artefato. Execução sintética registrada e conferida na API do servidor.

**Antes de mesclar / depois de mesclar:**
1. Revisão humana de `docs/blocks/B02.md` (seção "Revisão humana" vazia).
2. Leon: resolver a relação #3 do rascunho (D4, `prefix`), `make gold-convert`, conferir
   `processo.gold.json` (`narrative_scope = obra`, regra do cabeçalho/rodapé, `make
   gold-validate`). Sem isso o `eval` não roda contra a obra real.
3. Aprovação para reescrever a seção B02b do CLAUDE.md na linha do §8 (não editada).
4. Abrir o bloco do §9. Calibrar pesos e corte da prova em conjunto no B03 (ADR 012).

**Como retomar:** ler CLAUDE.md, este arquivo e docs/plans/B02.md (§9 e §10 para o próximo
bloco); `make check` verde. `make ci` exige `git add` antes (o contexto é o índice).
`docs/arquitetura_sugest.md` continua não versionado (não é deste bloco). Uma execução
sintética de teste ficou em `eval/runs/sintetica/` e `eval/reports/sintetica-01/`, ambos
ignorados pelo Git; pode apagar.

### Handoff anterior (B02a e sessões 1 a 3a do B02)

**B02a concluído** (branch `b02a-ontologia`, sem push; relatório em
[docs/blocks/B02a.md](blocks/B02a.md)). Além da parte da ontologia (YAML, `Ontology`,
trava, geração), o bloco agora tem `claim_key(s, RelationType, o, *, asserted_by,
narrative_scope)`, `rules.new_claim`, `ClaimClass.alegada`, `Claim.asserted_by` e
`Claim.narrative_scope`, `make schema`, CLAUDE.md (modelo e seção B02) e ADR 011.
`vigia` virou `exerce_vigilancia_sobre` (trava regenerada do zero, ainda não
publicada). 270 testes; `make check` e os dois jobs do CI verdes.

**Plano do B02 aprovado** em [docs/plans/B02.md](plans/B02.md) (2026-11-21),
com D1–D9 fechadas. Destaques: 38 dos 40 offsets do rascunho estão velhos
(hash do canônico mudou), e o fill-offsets vem antes de tudo. A avaliação tem
duas medidas, estrita (com `asserted_by`) e relaxada (sem `asserted_by` nem
classe). O capítulo de controle é o cap. 5, que exige uma anotação do modelo
para esse capítulo, ainda sem responsável definido.

**B02 em andamento** na branch `b02-gabarito` (a partir do master `2fbe888`, sem
push; o plano previa `b02-avaliacao`, o nome foi trocado por decisão do Leon).
Feitas as fases 0 a 3 do plano (§2 a §6); as fases 2 e 3 num só commit:
- **Fase 0 — `make ci`:** `ci-test` e `ci-prod` espelham os dois jobs do
  `ci.yml` (sem volumes, `appuser`); `tests/test_ci_sync.py` falha se os `docker
  run` ou o `target` divergirem. Desvio do plano: o contexto do build é
  `git archive $(git write-tree)` (o índice de verdade), não `git ls-files | tar`,
  que empacotava a árvore de trabalho e deixou vazar uma modificação não staged.
  Consequência: `git add` antes de `make ci`. `.github/` saiu do `.dockerignore` e
  Makefile/.github entram como volumes `:ro` para o teste rodar no `make check`.
- **Fase 1 — gabarito:** `evaluation/gold.py` (`GoldFile`, `Anchor` com exact,
  prefix, suffix, startOffset e endOffset, `check_anchor`, `validate_gold`,
  `relation_id`), `contracts/schemas/gold.schema.json` gerado e conferido no
  `generate_schemas --check` (CI), ADR 012, 51 testes novos (um por regra do §3).

- **Fase 2 — fill-offsets (§5):** `evaluation/anchoring.py` (`resolve_anchor`:
  1 ocorrência aceita; várias filtram só por `prefix`/`suffix` gravados; offset
  antigo, ordinal e casamento aproximado nunca decidem; contexto de 32 que cresce
  até 128 sem cortar palavra), `evaluation/fill_offsets.py` (tudo ou nada, modo âncora
  mínima, relatório sem texto da obra), subcomandos `gold fill-offsets` e
  `gold validate` (pendência da fase 1 resolvida), `make gold-fill`/`gold-validate`.
- **Fase 3 — conversão (§6):** `evaluation/convert_draft.py`, `gold convert-draft`,
  `make gold-convert`. O relatório da citação ambígua mostra só `cap. X, § Y` e até
  5 palavras de cada lado, nunca a citação. Desvio do plano: o rascunho aceita as
  chaves opcionais `prefix`/`suffix` por relação, que é o canal da decisão D4.
  42 testes novos (370 no total).
  **Rodada real sobre o canônico atual (hash `7a25…`): 38 relações convertidas, 1 com
  erro (ambígua, a relação #3 do rascunho, 2 ocorrências no cap. 1, § 24 e § 51).
  `processo.gold.json` NÃO foi gerado (tudo ou nada).** O rascunho tem 39 relações
  (o plano dizia 40). Relatório JSON em `data/golden/processo.convert-report.json`.

**Revisão do formato (2026-11-24, mesma branch, 1 commit depois das fases 2 e 3):**
- **Evidências** (ADR 012): `evidence` é lista de 1+ itens `{chapter, anchor, support
  (alto|medio|baixo), polarity (apoia|contradiz), note?}`; `anchor.exact` obrigatório,
  o resto da âncora vem do fill-offsets (que agora refaz só `evidence[j].anchor`).
  Provada = evidência alta que apoia **ou** `provas_em_conjunto: suficiente`. O peso
  (alto=3, medio=2, baixo=1; só das que apoiam) não decide: só gera alerta se o conjunto
  foi declarado suficiente e a soma fica abaixo do corte (4). **Pesos e corte são
  provisórios, a calibrar no B03.** Nada calculado é gravado (sem `quote`,
  `support_profile`, `support_weight`, `prova_status`, `also_in_chapters`; `extra=forbid`
  os rejeita); os valores saem em `GoldReport.proofs` e no `gold validate`.
  `chapter` é conferido contra `locate()`. A conversão cria 1 evidência alta que apoia
  por relação. Esses campos calculados nunca existiram no código; o que mudou foi o
  formato de `evidence`.
- **Nomes → ids:** já era assim na conversão (casamento exato por `preferredName`/alias,
  desconhecido ou ambíguo = erro listado, id = slug do `preferredName`, colisão = erro);
  ganhou testes (mesmo id em qualquer capítulo/execução, sem casamento aproximado).
- **Ontologia:** `when_to_use` de `vinculo_amoroso_com` ganhou "interesse manifestado
  pelos dois lados na mesma cena". A trava exigiu subir `version` desse tipo (1 → 2)
  porque o conteúdo mudou; nenhum id mudou e o hash `semantic` ficou igual. Regenerado
  com `make schema` (generate_ontology).
- **Imagem prod:** confirmado que continha `.github/` e `Makefile` (o `COPY . .` do
  B02 fase 0). Agora o Dockerfile tem o estágio descartável `ctx` que os remove e o
  `prod` copia dele (nenhuma camada do prod os tem); o `dev` os recebe por `COPY`
  próprio (o `test_ci_sync` precisa). Passo novo no `ci.yml` e no `make ci-prod`:
  `test ! -e .github && test ! -e Makefile` na imagem prod.

**Decisão sobre o fluxo do bloco:** depois deste commit, o B02 é mesclado no master e
o §9 (capítulo de controle: `gold template`, `gold compare`, anotação do modelo e do
Leon para o cap. 5) vira um **bloco separado**. Ficam no B02: fases 4 (§7), 5 (§8) e 7.
A fase 6 sai.

**Próximo passo exato: sessão 3b — §7 (avaliação) e §8 (MLflow).** Fase 4: `RunFile`,
alinhamento, casamento (estrito e relaxado), métricas e `eval`; fase 5: `RunTracker`,
`MlflowTracker`, serviço `mlflow`, ADR 013. Atenção ao novo formato: só relações
**provadas** (`GoldReport.proofs`) devem entrar como gabarito positivo do `eval`, e
evidências `contradiz` não contam como prova. Antes: o Leon ajusta o rascunho, resolve a
relação #3 (D4, `prefix`) e roda `make gold-convert` para gerar `processo.gold.json`
(ainda não existe); conferir (a) `narrative_scope = obra`, (b) a regra do
cabeçalho/rodapé em `annotation_rules`, (c) `make gold-validate GOLD=…`. A sessão 3b
não precisa do gabarito real: usa fixtures sintéticas.

**Pontos abertos:** (a) a trava protege só a parte semântica dos abstratos (não têm
`version`); a visão inversa herda o `version` do dono. (b) Erros estruturais do YAML
param antes das regras semânticas; os demais saem juntos. (c) `age_em_nome_de` ×
`representa_juridicamente` segue para a avaliação por família no B02. (d) `uv lock`
exige montar o diretório (`docker run -v "$PWD":/work -w /work maprelations-app uv
lock`). (e) Regra do verificador para `alegada`: B05.

**Como retomar:** ler CLAUDE.md, este arquivo e docs/plans/B02.md (§7, §8 e §11); `make check` verde.
`docs/arquitetura_sugest.md` continua não versionado (não é deste bloco).

---

### Handoff anterior (B04f/B04e/B04d)

**B04f está fechado** (branch `b04f-falas`, a partir do master com o B04e já
mesclado; sem push desta sessão). Marcador de lista do Docling preservado no
bloco e escape de travessão/hífen de fala só no início da linha do
`documento.md` — ver bullet B04f acima. Sem relatório dedicado em
`docs/blocks/` (bloco pequeno, pontual); detalhe completo no bullet do
Status.

**Infra de lint/typecheck/Docker corrigida na mesma sessão, mesma branch**
(commit separado, depois do B04f): `golden_scripts/` excluído de
ruff/mypy via `pyproject.toml`; `make check` roda sem escopo manual;
`painel` reusa a imagem `maprelations-app` em vez de buildar a própria;
princípio novo no CLAUDE.md sobre nome de imagem e `docker image prune`
— ver bullet "Infra" acima.

**B04e está fechado** (branch `b04e-subtitulo`, a partir do master com o
B04d já mesclado via PR #2; sem push desta sessão). Correção pontual do
E2 — ver bullet acima e [docs/blocks/B04e.md](blocks/B04e.md).

**B04d está fechado e mesclado no master** (PR #2, commit `5b3fb28`).
Critério de pronto do plano revisado item a item:

1. `make check` e os dois jobs do CI (test + build-prod) verdes localmente
   — ok.
2. Testes do plano — ok, exceto a unificação opcional de títulos (não fazia
   parte da lista de testes do plano em si).
3. `data/processed` apagado e regerado com `o_processo.pdf` — ok: 129
   páginas, 1399 parágrafos, 10 capítulos, 0 removidos, 0 alertas ativos; 0
   itens reclassificados pela faixa do corpo (ver nota abaixo).
4. Nenhuma regra cita nome/título/padrão do livro de teste — ok (inalterado
   desde o B04b-prova).
5. ADR da decisão (Opção B) — ok, [ADR 009](adr/009-camada-comum-layout.md).
6. `docs/architecture.md` e `docs/mapa` atualizados — ok.
7. Fases 0-4 sem edição de teste existente — ok (209 testes antigos
   intocados; só os novos E1-E3/F1-F7/E2 foram acrescentados).
8. ADR do MinerU com campos reais, licença e custo — ok,
   [ADR 010](adr/010-reconhecimento-mineru.md), com a pendência da licença
   registrada acima (falta o arquivo `LICENSE` em si, decisão do Leon).

**Nota sobre o item 3 (itens reclassificados):** `report.md` não tem uma
seção dedicada a reclassificação — os alertas de `apply_body_band`
("… dentro da faixa do corpo volta a ser texto …") apareceriam misturados
em "Alertas"/"Da conversão" se existissem. Para `o_processo.pdf` não
existe nenhum: o PDF não tem cabeçalho/rodapé/numeração repetida no corpo
(já achado no B04b-prova), então a regra da faixa não teve nada para
corrigir nesta obra — comportamento correto, não um bug da regra. As 5
alertas de "Da conversão" são todas sobre títulos em maiúsculas/letras
espaçadas não numerados como capítulo (ex.: "ÍNDICE", "F Fr ra an nz z
K Ka af fk ka a"), sem relação com a faixa do corpo.

**Nota de interpretação resolvida (da fase 5):** a dúvida das fases 0-2
sobre `furniture_hint` ficou resolvida pela própria leitura do plano —
`furniture_hint` é descrito como sugestão do conversor ("quem decide é a
regra da faixa"); a decisão real ficou com bbox + `_within_band`
(`layout.apply_body_band`), e `furniture_hint` continua carregado só para
diagnóstico, nunca lido por nenhuma regra.

**Próximo bloco (fora do B04d/B04e):** resto do B04 (TXT/EPUB), migração do
`url_loader`, B02 (gabarito e comando eval), ou abrir um bloco para a
unificação de títulos pdf_loader/Docling — decisão do Leon sobre qual vem
primeiro.

**Como retomar:** ler CLAUDE.md e este arquivo; `make check` deve passar
(lint + typecheck + schema-check + 217 testes em Docker); `make map`
regenera o mapa. A CLI de ingestão é `make ingest PDF=<arquivo em
data/raw>`; `make compare PDF=<arquivo> [--converter docling|pdf_loader]`
(via `python -m map_relations compare ... --converter`). docling-core é
dependência de dev, fixada em `2.107.1` — igual à versão instalada no
serviço docling (`docker/docling/Dockerfile`). O serviço MinerU
(`docker/mineru/Dockerfile`, perfil `mineru`) precisa de
`mineru-kit models download --tier basic` antes do primeiro `mineru-kit
parse`; os modelos ficam no volume nomeado `mineru_models`, não em
`data/`.
