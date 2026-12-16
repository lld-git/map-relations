# ADR 012 — Formato do gabarito e âncora de evidência

**Data:** 2026-11-21
**Status:** aceito (plano do B02 aprovado por Leon, §3, §4 e D1–D4, D7)

## Contexto

O rascunho do gabarito guardava cada prova como citação mais offset, e o offset
envelhece: quando o canônico mudou (hash `46a0…` → `7a25…`), 38 dos 40 offsets
ficaram errados e nenhum deslocamento único os corrigia. Entidades eram citadas
por nome, sem id, e o resultado esperado dos pares de controle era texto livre.

## Decisão

- **Arquivo:** `GoldFile` (`research/map_relations/evaluation/gold.py`), com JSON
  Schema gerado em `contracts/schemas/gold.schema.json` e conferido pelo
  `generate_schemas --check` (CI). Nomes dos campos como no plano (`preferredName`,
  `startOffset` e `endOffset` em camelCase; o resto em snake_case).
- **Ids de entidade (D1):** slugs legíveis, válidos só dentro do arquivo; o
  mapeamento para os UUIDs do domínio (ADR 003) é do B05.
- **Id da relação:** `r_` + 12 primeiros hex da `claim_key` (simetria lida do
  `RelationType`, `asserted_by` e `narrative_scope` na chave, classe fora), então
  o id é estável entre versões do arquivo. A visão inversa é normalizada por
  `Ontology.canonicalize` antes de calcular a chave.
- **`narrative_scope` obrigatório** no gabarito (sem a ausência implícita do
  domínio): o anotador decide sempre. `chapter` nunca é gravado: vem de `locate()`.
- **Âncora** = TextQuoteSelector (`exact`, `prefix`, `suffix`) + TextPositionSelector
  (`startOffset`, `endOffset`), em code points sobre o canônico NFC, fim exclusivo
  (ADR 004).
  - Invariante: `text[start:end] == exact`, com `prefix` logo antes e `suffix` logo
    depois (cortados na borda do texto) e `end - start == len(exact)`.
  - **Mínima suficiente:** `prefix + exact + suffix` ocorre uma vez no canônico.
    Contexto padrão de 32 code points por lado, crescendo até 128 no fill-offsets
    (D7), que ainda não existe neste commit.
  - **A citação com o contexto é a verdade; a posição é o atalho.** Quando
    divergem, vale a citação e a posição é reconstruída.
  - **Nunca chute:** ocorrência ambígua ou ausente é erro listado, nunca escolhida
    pelo offset antigo, por distância, ordinal ou casamento aproximado (D4).
- **Evidências (revisão de 2026-11-24).** Cada relação tem `evidence`, lista de 1 ou
  mais, e cada item guarda só decisões de anotação: `chapter`, `anchor`
  (`exact` obrigatório; `prefix`, `suffix` e offsets preenchidos pelo fill-offsets),
  `support` (`alto | medio | baixo`), `polarity` (`apoia | contradiz`) e `note`
  opcional. `chapter` é conferido contra `locate(startOffset)`; divergência é erro.
  - **Provada** se há evidência `alto` que `apoia`, ou se a relação declara
    `provas_em_conjunto: suficiente`. Contradição não prova nem soma.
  - **O peso não decide.** `prova_status` (peso alto=3, medio=2, baixo=1, só das que
    apoiam) apenas gera um **alerta** quando o conjunto foi declarado suficiente e a
    soma fica abaixo do corte (4). Relação sem prova também sai como alerta.
  - **Pesos e corte são provisórios**, a calibrar no B03 com execuções reais
    (constantes `SUPPORT_WEIGHTS` e `CONJOINT_CUTOFF` em `gold.py`).
  - **O gabarito não guarda nada calculado:** nem `quote` (duplicaria `anchor.exact`),
    nem `support_profile`, `support_weight`, `prova_status` ou `also_in_chapters`.
    `extra="forbid"` rejeita esses campos. Os valores existem só no relatório
    (`GoldReport.proofs`, impresso por `gold validate`).
  - A conversão do rascunho antigo cria **uma evidência alta que apoia** por relação,
    com o capítulo do rascunho (já conferido contra `locate()`).
- **Nomes e ids.** A anotação usa nomes em `subject`, `object` e `asserted_by`; a
  conversão os mapeia para o id da entidade por casamento **exato** com
  `preferredName` ou `aliases`. Nome desconhecido, ou que casa com duas entidades, é
  erro listado; nunca há casamento aproximado. Entidade nova declarada na anotação
  ganha o id gerado do `preferredName` (casefold, sem acento, `_`), uma função pura do
  nome: o mesmo personagem tem o mesmo id em todos os capítulos. Dois nomes com o
  mesmo id são colisão e erro.
- **Validação em duas camadas:** o modelo Pydantic cobre regras locais (classe ×
  `asserted_by`, `origin_detail.model`, invariante interna da âncora, hash no
  formato `sha256:<64 hex>`); `validate_gold` cobre ontologia, referências, duplicatas
  de `claim_key`, hash e âncoras contra o canônico e pares de controle. Disjunção é
  alerta, não erro. Hash diferente do canônico atual é erro com "rode fill-offsets".
- **`fictional: true`:** exemplos do arquivo; não citam a obra, então suas âncoras
  e pares de controle não são conferidos contra o canônico.
- **`Evidence` do domínio não muda** neste bloco; levar `prefix`/`suffix` a ele é
  entrada do B05.

## Consequências

- Editar o `documento.md` muda o hash: o gabarito é recusado até o fill-offsets
  (próxima fase) regravar as posições. Se a edição alterar a própria citação, o
  erro `nao_encontrada` é o comportamento correto.
- Citações curtas e repetidas dependem do contexto; o que o contexto não resolver
  vira erro para o humano.
- O gabarito pode ser anotado só com a citação (modo âncora mínima, fase 2): o
  `Anchor` deste ADR é o formato completo, gravado pelo fill-offsets.

## Avaliação (B02 §7, adendo de 2026-11-25)

Como o `eval` lê o gabarito, decidido na implementação do avaliador
(`research/map_relations/evaluation/evaluate.py`):

- **Positivos do gabarito:** só relações **provadas** (`relation_proof`) no escopo
  `obra`. Relação sem prova não é acerto nem falso negativo; uma claim da execução
  que só casa com ela (chave relaxada) também fica de fora da precisão e é contada
  em `ignoradas_sem_prova`. Evidência `contradiz` nunca conta como prova.
- **Duas medidas, independentes:** a estrita casa pela `claim_key` do ADR 011
  (com `asserted_by` e escopo, sem classe); a relaxada, pela mesma chave sem
  `asserted_by`. A relaxada começa pelo que é idêntico na estrita, para nunca
  acertar menos do que ela. Cada item do gabarito é usado uma vez. Acerto no tipo
  pai vem depois do exato, sobre as sobras, com a direção exigida entre tipos
  assimétricos; na estrita o `asserted_by` também precisa ser o mesmo.
- **Prova medida à parte da relação:** nos acertos exatos, a evidência do extrator
  precisa **sobrepor** uma evidência `alto` do gabarito que apoia, ou **cobrir
  todas** as que apoiam quando `provas_em_conjunto` foi declarado. Coincidir só com
  evidência média ou baixa é "parcial"; sobrepor evidência que contradiz não vale.
  Separadamente, mede-se a taxa de evidências localizadas
  (`canonical[start:end] == quote`, princípio 4).
- **Escopo:** a claim é "fora do escopo" só se tiver evidência localizada e
  nenhuma estiver num capítulo do gabarito. Sem evidência localizada, fica no
  escopo e conta contra a precisão (nunca chute). Claims com a mesma chave estrita
  são fundidas, com as evidências somadas.
- **Texto encaixado:** sai das métricas principais nos dois lados e é medido à
  parte. Claim `obra` que casa com item `texto_encaixado` é falso positivo e
  entra em `obra_sobre_item_encaixado`.
- **Pares de controle:** violação é qualquer claim, de qualquer tipo, direção ou
  escopo, num par dentro dos capítulos dele.
- **F1** = 2·TP / (2·TP + FP + FN); P e R ficam indefinidos (nulos) sem
  denominador. Macro é a média dos F1 dos tipos presentes em qualquer dos lados.
- **Tipo inválido** (inexistente ou abstrato) é falso positivo, agrupado em
  `(tipo_invalido)`; ele nunca casa.

## Adendo B02d (2026-12-15): relações rejeitadas e histórico de revisão

**Contexto.** A revisão dos caps. 1–3 recusou relações propostas (pelo modelo ou pelo
humano) e alterou outras. Sem lugar no formato, a recusa some do arquivo: o extrator que
volta a propor a mesma relação aparece como um falso positivo qualquer, e não há registro
de quem decidiu o quê.

**Decisão (pedido do Leon, branch `b02d-rejeitadas`):**

- **`rejected_relations`** (opcional, padrão `[]`): relações no **mesmo formato** das
  `relations` (`RejectedRelation` herda `GoldRelation`: mesmas regras locais, mesmo id
  derivado da `claim_key`), mais `rejection: {reason, by, date}`, com `by` em
  `modelo | humano` e `date` em ISO (`AAAA-MM-DD`). As evidências são **opcionais** e podem
  ser as que contradizem; quando existem, âncora e capítulo são conferidos contra o
  canônico como nas aceitas, e o `fill-offsets` as refaz. Campos fora desses três em
  `rejection` são recusados (`extra="forbid"`).
- **Chave única entre as listas:** a mesma `claim_key` (com simetria, visão inversa,
  `asserted_by` e escopo) não pode estar em `relations` e em `rejected_relations`; duas
  rejeitadas com a mesma chave também são erro.
- **`rejection.by = modelo` gera alerta** no `gold validate` até o humano confirmar. A
  confirmação é trocar `by` para `humano` (e registrar a troca no log).
- **`revision_log`** (opcional, padrão `[]`): lista **só de acréscimos**, cada item com
  `date`, `actor` (texto livre), `action` (`criou | alterou | rejeitou | restaurou`),
  `relation_id` (o id da relação, que é a chave derivada) e `note`. O `gold validate`
  confere: datas que nunca voltam (item novo vai no fim), relação citada existente numa das
  duas listas, e a última `rejeitou`/`restaurou` de cada relação coerente com a lista em
  que ela está. Com `--previous <versão anterior>` (`make gold-validate PREV=…`), confere
  também que o log antigo é **prefixo intacto** do novo (nada editado, nada removido).
  Relação sem item no log é aceita (gabaritos anteriores a este adendo).
- **Rejeitada não é positivo nem prova:** fica fora de `relation_proof`, dos pares de
  controle e das métricas de acerto.
- **Avaliação (`eval`):** claim que não acerta nenhum positivo e casa com uma rejeitada
  **continua falso positivo**, contado também na categoria própria **"rejeitada
  conhecida"** (`medidas.<medida>.exato.falsos_positivos`: `total`,
  `rejeitada_conhecida`, `outros` e a lista claim → rejeitada, com quem rejeitou). O
  casamento usa a chave da medida: na estrita, com `asserted_by`; na relaxada, sem. Só
  rejeitadas `obra`, não fictícias e com tipo válido entram. A categoria é do acerto
  exato (a família não a separa). Claim que casa só com relação **sem prova** continua
  ignorada, antes desta categoria. MLflow: `fp.<medida>.total|rejeitada_conhecida|outros`,
  `gabarito.rejeitadas` e `gabarito.rejeitadas_pelo_modelo`.
- **`gold compare`:** o capítulo leva as rejeitadas com evidência nele ou sem evidência
  nenhuma (não há trecho que as prenda a um capítulo). O que o modelo propõe e o humano
  rejeitou sai como `so_no_modelo` marcado com `rejeitada_pelo_humano`; o que o modelo
  rejeitou e o humano aceitou é a divergência `modelo_rejeitou`; rejeições iguais são
  contadas em `rejeicoes.em_comum`, por medida.
- **`gold template`:** às cegas também quanto a isto: sai com `rejected_relations` e
  `revision_log` vazios.

**Consequências.**

- O `processo.gold.json` gravado pela revisão dos caps. 1–3 usa um formato anterior a este
  adendo (`rejection` com `scope`, `note` e `scoring`, sem `by` e `date`; log com
  `field`/`before`/`after`/`reason`; `provas_em_conjunto: insuficiente`) e **não carrega**
  até ser migrado. A migração é decisão de dados do Leon, fora deste bloco.
- "Só acréscimos" é conferido entre duas versões, não dentro de um arquivo isolado: sem
  `--previous`, um log reescrito por inteiro com datas em ordem passa.
