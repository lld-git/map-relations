"""`gold template` (B02 §9): gabarito às cegas para um capítulo.

Copia só o cabeçalho, as regras de anotação e as entidades reais do gabarito
de origem. Não leva relações (aceitas ou rejeitadas), `revision_log`, pares de
controle nem exemplos fictícios: o
anotador humano preenche sem ver a anotação do modelo. O ponto de partida é
sempre um arquivo novo (a anotação humana nunca é sobrescrita).
"""

from __future__ import annotations

from typing import Any

from map_relations.evaluation.gold import GoldFile


def make_template(gold: GoldFile, chapter: str) -> dict[str, Any]:
    chapter = chapter.strip()
    if not chapter:
        raise ValueError("capítulo vazio")
    data = gold.model_dump(by_alias=True, mode="json")
    data["scope"]["chapters"] = [chapter]
    data["entities"] = [e for e in data["entities"] if not e["fictional"]]
    data["relations"] = []
    data["negative_pairs"] = []
    # às cegas também quanto ao que foi recusado e ao histórico de revisão
    data["rejected_relations"] = []
    data["revision_log"] = []
    return data
