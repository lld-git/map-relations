# ADR 022 — Política de conteúdo: obra protegida só local; modelo só sem treino

**Data:** 2026-12-16
**Status:** proposto (plano do projeto V1–V3, tarefa F1.1; aguarda aprovação do Leon)

## Contexto

A V1 usa duas obras: *O Alienista* (domínio público, demonstração na internet) e *O
Processo* (teste interno, numa edição protegida que fica em `data/raw/`). O texto da obra e
o gabarito que a cita não podem vazar: nem para o Git, nem para imagens Docker, nem para o
servidor público, nem para um provedor de modelo que treine com os dados. Hoje isso é
garantido por convenção, `.gitignore`, `.dockerignore` e testes de pastas; falta a regra
para o servidor e para o modelo de linguagem.

## Decisão

- **Política por projeto** (RF-01): `publica` ou `local`, gravada no `Project`. Obra
  protegida é sempre `local`.
- **Obra protegida só na máquina local:** ingestão, grafo, extração, avaliação e MLflow
  locais. Nenhum texto, canônico, evidência ou gabarito dela vai ao servidor, ao Git ou a
  imagens. O servidor público recebe só projetos `publica` de domínio público.
- **Modelo de linguagem:** texto de obra protegida só vai a um provedor com o **uso para
  treino desligado e confirmado** — no plano gratuito da Mistral (padrão do ADR 018), a
  opção conferida no painel do provedor e a confirmação registrada (data e conta) na
  configuração local. **Sem essa confirmação, a obra protegida roda só com Ollama local.**
  Domínio público pode ir a qualquer provedor configurado.
- **Verificação por código, não por convenção:** o serviço de extração recusa
  (erro com código estável) um projeto `local` com um motor que não declare, nas
  `capabilities` do `LlmEngine`, `runs_locally = true` ou o treino desligado confirmado. O
  `data_policy_note` do contrato do motor passa a carregar essa declaração.
- **Gabarito** de obra protegida em `data/golden/` (fora do Git); de domínio público em
  `eval/gold/` (versionado). Relatórios com trechos ficam em `eval/reports/` (fora do Git).
- **Varredura:** gitleaks no CI e teste de que nenhum texto de obra protegida está no Git
  ou nas imagens (critério de aceite da V1).

## Alternativas

- **Conteúdo protegido no servidor com login** (Cloudflare Access): o login reduz quem vê,
  mas o texto sai da máquina e passa a depender da configuração do servidor; contraria o
  princípio 6 e o RNF-01. Descartada.
- **Só modelos locais para tudo:** máximo de privacidade, mas qualidade e velocidade menores
  para a obra pública, que não precisa dessa restrição.

## Consequências

- Se o provedor mudar os termos ou a opção de treino, a confirmação perde a validade e a
  obra protegida volta ao Ollama até nova conferência.
- O plano gratuito da Mistral precisa ter a opção de desligar o treino; se não tiver, a
  obra protegida usa Ollama local e a comparação entre as duas obras passa a misturar
  modelos (registrado no MLflow).
- O princípio 6 ("conteúdo do usuário nunca vai ao servidor do produto") continua valendo:
  o servidor só hospeda a demonstração de domínio público.
