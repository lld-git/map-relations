# ADR 023 — Metas de qualidade da V1 e validação da régua antes do sistema

**Data:** 2026-12-16
**Status:** proposto (plano do projeto V1–V3, tarefa F1.1; aguarda aprovação do Leon)

## Contexto

Sem meta numérica, "a V1 está pronta" vira opinião, e cada ajuste do motor não tem critério
de parada. Mas meta medida contra uma régua errada não significa nada: o gabarito dos caps.
1–3 de *O Processo* foi anotado por modelo e revisado pelo Leon, e pode estar inflado. A
avaliação (ADR 012) já tem medidas estrita e relaxada, prova, controle e registro no MLflow
(ADR 013).

## Decisão

- **Metas de aceite da V1**, nas duas obras (*O Processo*, caps. 1, 2, 3 e 5; *O Alienista*,
  3 a 4 capítulos):

  | Medida | Meta |
  | --- | --- |
  | Precisão das relações (relaxada) | ≥ 0,85 |
  | Recall das relações (relaxada) | ≥ 0,60 |
  | Precisão estrita (com quem afirma) | reportada, sem meta |
  | Prova correta nos acertos | ≥ 0,90 |
  | Recall do elenco | ≥ 0,90 |
  | Violação de pares de controle | ≤ 0,10 |
  | JSON válido nas chamadas | ≥ 0,98 |
  | Citação existente no texto | 1,00 (garantido por código) |
  | Ganho sobre a passada única | reportado, sem meta |

- **A régua é validada antes do sistema (F0):** o controle do cap. 5 compara a anotação
  humana às cegas com a do modelo (`gold compare`, B02c). Se a divergência for alta, os
  caps. 1–3 são revistos por completo antes de qualquer meta valer.
- **Amostra pequena:** todo relatório traz os números absolutos (TP, FP, FN) ao lado das
  taxas, e o aceite não é declarado quando a diferença para a meta é menor que uma relação.
- **Portão da primeira medição** (F2.3, passada única nas duas obras): recall relaxado
  abaixo de 0,45 → correferência de pronomes entra na V1 e o plano é reestimado; precisão e
  recall já nas metas → candidatos, dirigidas e verificação viram opcionais; entre os dois
  → o plano segue. A decisão do portão vira um ADR próprio. Nessa medição, *O Alienista*
  roda com o Mistral gratuito e *O Processo* com Ollama local (ADR 018 e 022): cada obra é
  lida com o seu modelo.
- **Relaxar uma meta** só com decisão registrada em ADR.

## Alternativas

- **Sem meta numérica**, julgando pelo uso: não dá critério de parada às rodadas de ajuste
  nem compara modelos. Descartada.
- **Meta sobre a régua estrita:** mede também a atribuição de quem afirma, que é mais
  difícil e menos importante para a pergunta da V1; fica reportada, sem meta.

## Consequências

- A F0 (régua) vem antes do motor; o motor não é ajustado contra um gabarito não validado.
- Com algumas dezenas de relações por obra, uma relação muda a precisão em vários pontos;
  a regra de "menos de uma relação" evita aceite por ruído.
- As metas valem para a régua relaxada do ADR 012 e para os gabaritos listados; gabarito
  novo exige revalidar a régua.
