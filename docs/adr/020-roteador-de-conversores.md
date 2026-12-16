# ADR 020 — Roteador de conversores: Docling padrão; pdf.js no navegador no futuro

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

A ingestão já tem uma camada comum entre conversores (`LayoutItem`, ADR 009), o
`documento.md` como formato intermediário revisável (ADR 008) e o Docling como rota padrão
de PDF, com cache e faixas de 40 páginas (B04c). O MinerU foi reconhecido (ADR 010). A V2
traz páginas da web, e um conversor no navegador reduziria a dependência da máquina local.

## Decisão

- **Roteador** escolhe o conversor por tipo de arquivo e por opção explícita do usuário
  (`ingest_document(project, arquivo, conversor?)`): Docling para PDF (padrão), leitores
  próprios para TXT e EPUB, pandoc onde já é usado. A escolha fica registrada no `Source`
  (conversor e versão, RF-17).
- **Docling continua o padrão**, em Docker, só na máquina local (ADR 022).
- **pdf.js no navegador como segunda opção futura**, produzindo `LayoutItem` pela mesma
  camada comum; exige porte para TypeScript e fica fora da V1.
- **Conversor de página da web entra na V2**, como mais uma rota do roteador.

## Alternativas

- **Trocar o Docling** (por MinerU ou outro): o reconhecimento do ADR 010 não mostrou ganho
  que pague a troca; a camada comum deixa a troca possível depois, sem mudar o resto.

## Consequências

- Todo conversor novo entra produzindo `LayoutItem` e passa pelo mesmo parser do
  `documento.md`; o canônico, os offsets e o gabarito não mudam de forma.
- A conversão de PDF exige a máquina local na V1; o servidor recebe só o resultado de obras
  de domínio público.
