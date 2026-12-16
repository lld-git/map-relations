# ADR 022 — Política de conteúdo: obra protegida só local; modelo que não treina com os dados

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

A V1 usa uma obra: *O Processo*, de Kafka, numa edição em domínio público, como
demonstração na internet e como teste interno (decisão do Leon em 2026-12-16; antes, *O
Alienista* era a demonstração e *O Processo* era tratado como edição protegida, só local).
Obras protegidas continuam possíveis em projetos futuros e de usuários: o texto delas e o
gabarito que as cita não podem vazar, nem para o Git, nem para imagens Docker, nem para o
servidor público, nem para um provedor de modelo que treine com os dados. Hoje isso é
garantido por convenção, `.gitignore`, `.dockerignore` e testes de pastas; falta a regra
para o servidor e para o modelo de linguagem.

## Decisão

- **Política por projeto** (RF-01): `publica` ou `local`, gravada no `Project`. Obra
  protegida é sempre `local`.
- **Obra protegida só na máquina local:** ingestão, grafo, extração, avaliação e MLflow
  locais. Nenhum texto, canônico, evidência ou gabarito dela vai ao servidor, ao Git ou a
  imagens. O servidor público recebe só projetos `publica` de domínio público.
- **Modelo de linguagem:** texto de obra protegida só vai a motor que **não use os dados
  para treino**. O plano gratuito da Mistral (padrão do ADR 018 para domínio público) pode
  usar os dados para treino, então **obra protegida não vai ao Mistral gratuito**: usa
  **Ollama local** ou o **plano Scale** da Mistral, que não usa os dados para treino.
  Domínio público pode ir a qualquer provedor configurado, inclusive o Mistral gratuito.
- **Verificação por código, não por convenção:** o serviço de extração recusa (erro com
  código estável) um projeto `local` com um motor que não declare, nas `capabilities` do
  `LlmEngine`, `runs_locally = true` ou que o plano contratado não usa os dados para treino
  (Scale). O `data_policy_note` do contrato do motor passa a carregar essa declaração; a
  configuração do Mistral gratuito nunca a declara.
- **Gabarito** de obra protegida em `data/golden/` (fora do Git); de domínio público em
  `eval/gold/` (versionado). Relatórios com trechos ficam em `eval/reports/` (fora do Git).
  O `processo.gold.json` continua em `data/golden/` até o Leon decidir versioná-lo.
- **Varredura:** gitleaks no CI e teste de que nenhum texto de obra protegida está no Git
  ou nas imagens (critério de aceite da V1).

## Alternativas

- **Conteúdo protegido no servidor com login** (Cloudflare Access): o login reduz quem vê,
  mas o texto sai da máquina e passa a depender da configuração do servidor; contraria o
  princípio 6 e o RNF-01. Descartada.
- **Só modelos locais para tudo:** máximo de privacidade, mas qualidade e velocidade menores
  para a obra pública, que não precisa dessa restrição.

## Consequências

- Como a edição de *O Processo* é de domínio público, a primeira medição usa o Mistral
  gratuito nela (ADR 018), e o projeto dela é `publica`.
- Contratar o plano Scale libera o Mistral para obras protegidas, com a declaração no motor.
- Se a Mistral mudar os termos de algum plano, a declaração do motor é revista antes de
  qualquer envio de obra protegida.
- O princípio 6 ("conteúdo do usuário nunca vai ao servidor do produto") continua valendo:
  o servidor só hospeda a demonstração de domínio público.
