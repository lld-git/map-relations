# Fases e checkpoints

Uma seção por fase e checkpoint: objetivo, métricas, observações e
aprendizados. Só métricas que existem de verdade; sem números inventados.
Atualizado em 2026-12-16 (plano da V1, fases F0 a F6).

## B00 — Fundação (concluído em 2026-11-05)

**Objetivo:** projeto Python com uv, comandos de teste/lint/typecheck e CI verde
com um teste real.

**Métricas:** CI com 1 job no início; testes iniciais de ingestão (Source,
hash) e NER.

**Observações:** código de ingestão adaptado do projeto Grafo; marker
`requires_spacy_model` separa testes que precisam do modelo pt.

**Aprendizados:** hash da fonte deve ser do texto normalizado, não dos bytes
brutos — corrigido junto ao B00b; `eval/` não deve ser pacote Python.

## B00b — Docker (concluído em 2026-11-10)

**Objetivo:** tudo em contêiner; testes passam em máquina sem Python.

**Métricas:** 11 testes passando em Docker na conclusão; Trivy: 49 CVEs HIGH,
0 CRITICAL na imagem base — 2 com fix aplicado (zlib1g), 47 aceitos (ADR 001).

**Observações:** modelo spaCy como dependência URL no pyproject.toml, para o
lockfile gerenciá-lo; porta do painel só em 127.0.0.1.

**Aprendizados:** `uv sync --frozen` desinstala o que não está no lockfile —
o modelo precisa ser dependência declarada; no Docker Desktop para Linux,
volumes aparecem como root no contêiner (ADR 002); bind de arquivo único
impede rename atômico do uv — montar o diretório.

## B01 — Core e contratos (concluído em 2026-11-11)

**Objetivo:** modelos Pydantic, IDs estáveis, transições de estado, Protocols
e JSON Schemas gerados.

**Métricas:** 116 testes na conclusão; 15 modelos; 15 JSON Schemas com
verificação `--check` no CI; 50 pares de transição testados (5 estados × 5
estados × 2 atores).

**Observações:** proposta revisada pelo Leon antes da implementação, com 9
ajustes (chaves de upsert, ChangeLog com actor, enums adicionais, validadores).

**Aprendizados:** `class` é palavra reservada — campo `claim_class` com alias
`"class"` no JSON; separador `\x00` nas chaves de conteúdo evita colisão por
justaposição; StrEnum simplifica serialização.

## B04 — Contrato de ingestão, parte antecipada (concluído em 2026-11-11)

**Objetivo:** IngestResult com texto canônico NFC, mapa de parágrafos,
locate(offset) → "cap. X, § Y" e relatório de revisão humana.

**Métricas:** 137 testes na conclusão (21 do contrato de ingestão); critério
"parágrafo devolvido contém o trecho citado" coberto por teste.

**Observações:** antecipado antes do B02 porque os offsets do gabarito
referenciam o texto canônico. TXT/EPUB e url_loader ficam para o resto do bloco.

**Aprendizados:** linhas em branco precisam sobreviver à limpeza de página
(estrutura de parágrafos); título de capítulo colado ao texto exige isolamento
explícito; parágrafo que cruza página sem hífen vira dois — fica para o
Docling (B04b).

## B04-docs — Documentação, CLI e mapa (concluído em 2026-11-11)

**Objetivo:** CLI de ingestão, Dockerfile multi-stage (prod/dev), Makefile,
README, architecture.md e mapa do projeto gerado por ferramenta.

**Métricas:** 139 testes na conclusão; vulture (confiança ≥ 60%): 8 candidatos,
sendo 7 contratos usados só em testes e 1 dívida real (url_loader);
pydeps: 14 módulos no grafo de imports.

**Observações:** `--cluster` do pydeps colapsa tudo no pacote `research`, então
o mapa usa módulos individuais com `--rmprefix`.

**Aprendizados:** whitelist do vulture por categoria (campos Pydantic, métodos
de Protocol, membros de enum) mantém o codigo_morto.txt com sinal, não ruído.

## B04-pkg — Pacote instalável (concluído em 2026-11-11)

**Objetivo:** `import map_relations` sem PYTHONPATH; editável na dev, não
editável na prod.

**Métricas:** 139 testes na conclusão; 41 nós no imports.svg; CLI verificada
nas imagens dev e prod.

**Observações:** hatchling com `packages = ["research/map_relations"]` mantém a
pasta research/; CI com cache de camadas GHA.

**Aprendizados:** dependência por URL exige `allow-direct-references` no
hatchling; venv precisa estar no PATH da imagem para `python -m` funcionar sem
`uv run`; caminho de dados não pode derivar de `__file__` quando o pacote vai
para site-packages; config montada no contêiner evita rebuild a cada ajuste
de ruff/mypy/pytest.

## B04b-prova — Correções genéricas e prova do Docling (concluído em 2026-11-12)

**Objetivo:** corrigir de forma genérica os problemas vistos no documento de teste
(letras espaçadas, numeração fora da obra, capítulos vazios) e medir o Docling
contra o pdf_loader no mesmo PDF antes de decidir o B04b.

**Métricas:** Documento de teste: 24 "capítulos" errados → 10 corretos. Docling sem
OCR: 61 s para 40 páginas (~1,5 s/página) na CPU; OOM com as 379 páginas na
VM de 3,7 GiB do Docker Desktop. Na fatia de 40 páginas: títulos explícitos
1 (pdf_loader) × 0 (Docling); blocos de texto 43 × 125; cabeçalhos/rodapés
37 removidos por repetição × 0 rotulados pelo Docling; 1 parágrafo
atravessando página detectado pelo Docling. 149 testes na conclusão.

**Observações:** títulos explícitos têm precedência sobre a regra de
maiúsculas; sem nenhum explícito, maiúsculas numeram com alerta. Nenhuma regra
específica de livro.

**Aprendizados:** a regra de maiúsculas sozinha transforma folha de rosto,
paratexto e subtítulos em capítulos; precedência resolve sem lista de exceções.

## B04c — Markdown intermediário único (concluído em 2026-11-12)

**Objetivo:** ADR 008 — conversores por formato geram documento.md revisável;
parser único → IngestResult; Docling 1× por documento com cache por
versão+opções; layout data/processed/<hash_do_arquivo>/.

**Métricas:** 165 testes na conclusão. Medição Docling na fatia de 40 páginas
(VM 3,7 GiB): padrão 84,4 s / pico 3,05 GiB; com OCR, tabelas e imagens
desligados 64,2 s / 2,32 GiB (−24% tempo, −22% memória). O pico de ~3 GiB do
modo padrão explica o OOM do documento de 379 páginas.

**Observações:** documento.md nunca é sobrescrito sem --force-md;
conversao.json preserva removidos e alertas da conversão para reparses;
editar o .md muda o hash canônico (coberto por teste).

**Aprendizados:** o escape mínimo (\\#, \\*, <\\!--) basta porque o parser só
interpreta a convenção; manter a chave de cache em código e as flags no
Makefile exige nota de sincronia dos dois lados.

### Ajustes pós-revisão (2026-11-13)

- **Alertas sobre o .md atual:** quality.alerts passa a vir só do parser sobre
  o documento.md atual; os alertas da conversão ficam numa seção à parte e são
  marcados resolvidos quando o .md editado não os reproduz (edição detectada
  por hash do .md gravado em conversao.json).
- **Conversão por faixas:** o Docling converte em faixas de 40 páginas, cada
  uma num processo separado. `DoclingDocument.concatenate` renumera as páginas
  (descartado); a junção é feita nos MdBlocks, com página absoluta e a regra de
  parágrafo que atravessa a fronteira. **O documento de teste inteiro (379 p.) converteu
  em 10 faixas com pico de 2,12–2,45 GiB por faixa** (antes: OOM num processo
  só na VM de 3,7 GiB) → 378 p., 1113 parágrafos, 9 capítulos, sem OOM.
- **Aprendizado:** a classificação de títulos tem de ser global (depois da
  junção), senão um capítulo explícito numa faixa posterior não rebaixa
  maiúsculas de uma faixa anterior.

## B02a — Ontologia de relações (concluído em 2026-11-21)

**Objetivo:** tipos de relação estáveis (YAML versionado, trava de ids), `claim_key`
única lida do `RelationType`, `new_claim` como único caminho de criação, classe
`alegada` com `asserted_by` e `narrative_scope`, antes do gabarito do B02.

**Métricas:** 270 testes na conclusão (50 novos no bloco); 12 tipos anotáveis e
5 abstratos; 4 artefatos gerados conferidos em `make schema-check` e no CI.

**Observações:** `vigia` renomeado para `exerce_vigilancia_sobre` antes de publicar
a trava; disjunção é alerta e irreflexividade é rejeição (D5); gabarito da obra
protegida fica em `data/golden/`, fora do Git.

**Aprendizados:** `ids` precisa importar `RelationType` só para tipagem
(`TYPE_CHECKING`), porque `models` já importa `ids`.

## B02 — Gabarito, avaliação e MLflow (concluído em 2026-11-25)

**Objetivo:** gabarito com evidências ancoradas por citação e contexto, avaliação com
duas medidas (estrita e relaxada) e registro das execuções num MLflow local, tudo
verificável sem expor a obra protegida.

**Métricas:** 465 testes na conclusão (195 novos desde o B02a); `make check` e `make ci`
verdes. Cenário sintético do `eval` com 15 claims e 7 relações de gabarito: estrita
P 3/11, R 3/5, F1 0,375; relaxada P 4/11, R 4/5, F1 0,5; família (relaxada) F1 0,625;
atribuição correta 2/4; prova em 3/4 dos acertos relaxados; 1 violação em 2 pares de
controle. Uma execução sintética registrada no MLflow local (127.0.0.1:5010).

**Observações:** só relações provadas entram como positivos; a prova é medida à parte
da relação; `texto_encaixado` sai das métricas principais; o §9 (capítulo de controle)
saiu do B02 e virou bloco próprio; `processo.gold.json` ainda não existe (depende do
Leon). Pesos e corte da prova em conjunto seguem provisórios, a calibrar no B03.

**Aprendizados:** o MLflow 3.x bloqueia o armazenamento em `file://` por padrão; a
palavra `databricks`, sem esquema, parece caminho local e é serviço remoto, então o
recusador de endereços trata as palavras reservadas; `make eval RUN=…` sobrescreve a
variável `RUN` do Makefile, por isso o alvo usa `RUN_APP`.

## B02d — Relações rejeitadas e histórico de revisão (concluído em 2026-12-16)

**Objetivo:** guardar no gabarito as relações examinadas e recusadas, com quem recusou,
quando e em que capítulos, e um histórico só de acréscimos; medir à parte o extrator que
repete uma relação já recusada; migrar o gabarito real.

**Métricas:** 535 testes (54 em `tests/test_gold_rejected.py`); `make check` e `make ci`
verdes. Cenário sintético: estrita 3 FP (1 rejeitada conhecida), relaxada 3 FP (2
rejeitadas conhecidas, porque a relaxada ignora o `asserted_by`); proposta provada só no
cap. 9 contra rejeição dos caps. 1–3 = FP comum. `processo.gold.json` migrado: 36 relações,
6 rejeitadas (3 delas vindas de troca de `asserted_by` no lugar), 204 evidências resolvidas
(162 preenchidas, nenhuma ambígua), 0 erros, 7 avisos.

**Observações:** adendo B02d do ADR 012. As 6 rejeitadas estão com `by = modelo` e aguardam
a confirmação do Leon.

**Aprendizados:** `ruff` e `mypy` varriam `data/`, onde o humano guarda scripts locais
fora do Git; `data/` agora fica fora dos dois. A revisão anterior tinha trocado
`asserted_by` no lugar, mantendo um id que já não batia com a chave: o validador pega, e a
regra "trocar identidade = rejeitar e criar" evita que se repita.

# Plano da V1 — fases F0 a F6

Do [plano do projeto V1–V3](plano-projeto.md) (28/11/2026, revisto em 16/12/2026): sete
fases, 31 tarefas, entre 244 e 371 horas do Leon (estimativas do plano, não medidas).
Decisões nos ADRs 014 a 024 (aceitos em 16/12/2026). Cada tarefa vira um bloco com plano,
execução, revisão e PR, e o bloco leva o id da tarefa (F0.3, F2.1…). A numeração B e os
checkpoints C deixaram de ser usados; a correspondência está no fim deste arquivo.

**Obra da V1:** *O Processo*, numa edição em domínio público, como demonstração pública e
teste interno (decisão do Leon em 16/12/2026). *O Alienista* saiu da V1, com F0.5 e F0.6.

**Ordem:** F0 primeiro; logo depois, a primeira medição (F2.1 e F2.3), que roda só com o
que já existe, sem Neo4j nem API. Depois F1 (F1.4, MCP, só com os contratos da F1.2
estáveis), o restante da F2 e F3 a F6. F3 depende de F1.6 e F2.7; F4, de F1.3 e F3.1; F5,
de F4.1.

## Portão da primeira medição (não iniciado)

Com a passada única (F2.3) avaliada em *O Processo*, na régua relaxada:

- recall abaixo de 0,45 → a correferência de pronomes entra na V1 e o plano é reestimado;
- precisão e recall já nas metas (P ≥ 0,85, R ≥ 0,60) → F2.4 a F2.6 viram opcionais e só
  entram se melhorarem as métricas;
- entre os dois → o plano segue como está.

Modelo da medição: Mistral gratuito em *O Processo*, edição em domínio público (ADR 018 e
022). A decisão vira ADR (ADR 023). Junto com a comparação N1 × N2 reportada no MLflow
(depois da F2.5), o portão substitui o antigo checkpoint C1.

## F0 — Validar a régua (em andamento; 16–26 h estimadas)

**Objetivo:** gabarito confiável antes do motor: caps. 1–3 e controle do cap. 5 de *O
Processo*.

**Tarefas:** F0.1 gabarito dos caps. 1–3; F0.2 `gold template` e `gold compare`; F0.3
anotação às cegas do cap. 5 e adjudicação; F0.4 revisão completa dos caps. 1–3. F0.5 e F0.6
(*O Alienista*) ficaram fora da V1.

**Critério da F0.1:** gabarito válido, sem erros, com as rejeitadas registradas.

**Situação:** F0.1 atende o critério (B02d: `processo.gold.json` com 36 relações e 6
rejeitadas registradas, 0 erros; as 6 rejeitadas estão com `by = modelo`, aguardando a
confirmação do Leon). F0.2 concluída (B02c). F0.3 e F0.4 não iniciadas.

## F1 — Fundações (em andamento; 41–61 h estimadas)

**Objetivo:** camada de serviços com contratos, portas CLI/REST/MCP, fila de tarefas e
`GraphStore` com Neo4j.

**Tarefas:** F1.1 ADRs 014 a 024; F1.2 camada de serviços; F1.3 API REST e tipos
TypeScript; F1.4 servidor MCP; F1.5 fila em SQLite; F1.6 `GraphStore` e Neo4j.

**Situação:** F1.1 concluída na branch `adr-plano-v1`: os onze ADRs aceitos em 16/12/2026
e no site de documentação. F1.2 a F1.6 não iniciadas.

## F2 — Motor de extração (não iniciada; 88–132 h estimadas)

**Objetivo:** elenco, menções, passada única (baseline N1, Mistral), candidatos, passadas
dirigidas (N2), verificador cego, gravação no grafo e rodadas de ajuste até as metas.

**Tarefas:** F2.1 elenco; F2.2 menções e busca; F2.3 passada única e portão; F2.4
candidatos; F2.5 dirigidas; F2.6 verificador cego; F2.7 gravação e revisão (backend); F2.8
ajuste até P ≥ 0,85 e R ≥ 0,60.

## F3 — Consulta e exportação (não iniciada; 20–32 h estimadas)

**Tarefas:** F3.1 linguagem de filtro → Cypher; F3.2 exportação JSON, CSV, GraphML e
Markdown; F3.3 ferramentas MCP completas.

## F4 — Interface (não iniciada; 57–84 h estimadas)

**Tarefas:** F4.1 esqueleto React + TypeScript + Vite; F4.2 grafo com Cytoscape; F4.3 leitor
com a prova; F4.4 busca; F4.5 revisão humana; F4.6 modo análise (substitui o antigo B02b).

## F5 — Implantação (não iniciada; 18–30 h estimadas)

**Tarefas:** F5.1 servidor Oracle, memória do Neo4j e backup; F5.2 Cloudflare Pages,
Tunnel e Access, deploy pelo CI; F5.3 carga de *O Processo* e testes de fumaça.

## F6 — Aceite da V1 (não iniciada; 4–6 h estimadas)

**Tarefas:** F6.1 conferência dos critérios de aceite do plano, relatório final e tag v1.0.

# Correspondência com o plano anterior

Os checkpoints e os blocos ainda não feitos do plano anterior (`docs/mapa_rel_v1-5.md`)
foram substituídos pelas fases F0 a F6 em 16/12/2026. A partir daqui, só a numeração F é
usada. Os blocos B já concluídos (B00 a B02d, acima) mantêm o nome no histórico.

| Antigo | Entrega no plano anterior | Substituído por |
| --- | --- | --- |
| C1 | Comparativo A/B/C: regras × LLM × híbrido | Portão da primeira medição (F2.3) e comparação N1 × N2 reportada no MLflow (F2.5); regras × LLM × híbrido como portão: fora da V1 |
| C1b | Teste por níveis: N2 a N5 medidos, 5 achados | Ganho de cada etapa sobre a N1 medido em F2.5 e F2.6, ajuste em F2.8; achados: fora da V1 |
| C2 | Dossiê e teste de percepção | Fora da V1 |
| B02b | Painel de testes | F4.6 (modo análise) |
| B03 | Adaptador compatível com OpenAI e tarefas com prompt versionado | F2.3 (adaptador da Mistral, passada única); tarefa de elenco em F2.1 |
| B04 (resto) | Leitura de TXT e EPUB; `url_loader` no contrato | F1.2 (serviço de ingestão, RF-02, roteador do ADR 020); `url_loader` (página da web): V2 |
| B04b | DoclingParser, filtro de PDF e texto canônico | Feito em grande parte no B04c a B04f; o restante (Docling atrás do roteador, ADR 020) em F1.2 |
| B05 | Pipeline com spaCy e regras: N0, N1 e prova | F2.1 (elenco), F2.2 (menções), F2.3 (N1) |
| B06 | Comparativo A/B/C e híbrido | Ver C1 |
| B07 | Verificador cego, N2 e resolução de nomes | F2.4 e F2.5 (N2), F2.6 (verificador); fusão de nomes no elenco, F2.1 |
| B08 | N3, N4, N5, cinco lentes, análise e achados | N3 (contraprova completa) em F2.6; lente como parâmetro (ADR 018), sem tarefa própria; cinco lentes e achados: fora da V1 |
| B09 | Dossiê com dados fixos e teste de percepção | Fora da V1 |
| B10 | Achados, Pessoas e Leitor | F4.2 (pessoas e grafo), F4.3 (leitor); achados: fora da V1 |
| B11 | Mapa, lentes e linha do tempo | F4.2 (grafo e filtros por família); linha do tempo: V3 |
| B12 | Relações, Caminho, Notas, Ganchos e Aprofundar | F4.5 (revisão das relações); caminho: V3; notas, ganchos e aprofundar: fora da V1 |
| B13 | Porte para TypeScript, NER ONNX, Workers, SQLite OPFS | Fora da V1 (o motor fica em Python no servidor, ADR 021; conversor no navegador é opcional na V2) |
| B14 | Conexões: PKCE, chave, arquivo e Drive | Fora da V1 |
| B15 | WebLLM experimental | Fora da V1 |
| B16 | Exportação e importação | F3.2 (exportação); importação: fora da V1 |
| B17 | Conta, licença e assinatura | Fora da V1 |
| B18 | Início, termos, telemetria e segurança | Segurança do servidor em F5.2 (Tunnel e Access); o resto: fora da V1 |
| B19 | Beta fechado e lançamento | F6.1 (aceite da V1, tag v1.0); beta e lançamento: fora da V1 |

## Checkpoints do plano anterior (substituídos)

> **Substituído em 16/12/2026** pela tabela acima. O texto abaixo fica como registro.

## Checkpoint C1 — comparativo A/B/C (substituído)

Fecha com o relatório do B06: regras vs. LLM vs. híbrido contra o gabarito.

## Checkpoint C1b — teste por níveis (substituído)

Fecha com o B08: N2 a N5 medidos, 5 achados com provas.

## Checkpoint C2 — dossiê e percepção (substituído)

Fecha com o B09: dossiê com dados fixos e teste de percepção. Só depois dele
começa o porte para TypeScript (B10+).
