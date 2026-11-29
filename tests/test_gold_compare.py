"""`gold template` e `gold compare` (B02 §9) sobre o cenário sintético.

Humano (referência), capítulo 1 — positivos provados:
  H1 ana vigia bruno          H2 carla coage ana, alegada por bruno
  H3 ana amiga de carla       H4 bruno representa juridicamente carla
  H5 ana adversária de dora, alegada por carla    H6 carla vigia bruno
  (H7 está no cap. 2 e fica fora da comparação do cap. 1)
Modelo (candidato), com nomes próprios (ids diferentes):
  M1 inverso de H1, por alias "A vizinha"   exato nas duas medidas
  M2 H2 com asserted_by = ana               só a relaxada acerta
  M3 H3 invertida (simétrica)               exato
  M4 age_em_nome_de (irmão de H4)           acerto no tipo pai
  M5 H5 alegada certa, mas só evidência que contradiz → casa, sem prova
  M6 ana vigia carla                        só no modelo
  M7 carla amiga de dora                    só no modelo e viola o par de controle
H6 só o humano anotou.
Relaxada: TP 4, FP 3 (M4, M6, M7), FN 2 (H4, H6) → F1 8/13.
Estrita:  TP 3, FP 4 (M2, M4, M6, M7), FN 3 (H2, H4, H6) → F1 6/13.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from map_relations.__main__ import main
from map_relations.evaluation.gold import GoldFile
from map_relations.evaluation.gold_compare import compare_gold, render
from map_relations.evaluation.gold_template import make_template
from tests.eval_helpers import (
    ONTOLOGY,
    Q_BOLSO,
    Q_BRUNO,
    Q_CARLA,
    Q_VIGIA,
    _rel,
    gev,
    make_canon,
    make_gold,
    span,
)
from tests.gold_helpers import write_processed

CANON = make_canon()
MODEL = {"model": "modelo-sintetico", "reviewed_by": None, "note": None}


def _header() -> dict[str, Any]:
    base = copy.deepcopy(make_gold(CANON))
    base["relations"] = []
    base["negative_pairs"] = []
    return base


def _contra(quote: str) -> dict[str, Any]:
    ev = gev(CANON, quote, "1")
    ev["polarity"] = "contradiz"
    return ev


def make_reference() -> dict[str, Any]:
    g = _header()
    g["negative_pairs"] = [
        {"subject": "carla", "object": "dora", "chapters": ["1"], "expected": "sem_relacao"}
    ]
    g["relations"] = [
        _rel(CANON, subject="ana", type="exerce_vigilancia_sobre", object="bruno",
             evidence=[gev(CANON, Q_VIGIA, "1")]),
        _rel(CANON, subject="carla", type="exerce_coercao_sobre", object="ana",
             **{"class": "alegada"}, asserted_by="bruno", evidence=[gev(CANON, Q_CARLA, "1")]),
        _rel(CANON, subject="ana", type="amizade_com", object="carla",
             evidence=[gev(CANON, Q_BOLSO, "1")]),
        _rel(CANON, subject="bruno", type="representa_juridicamente", object="carla",
             evidence=[gev(CANON, Q_BOLSO, "1")]),
        _rel(CANON, subject="ana", type="adversario_de", object="dora",
             **{"class": "alegada"}, asserted_by="carla", evidence=[gev(CANON, Q_CARLA, "1")]),
        _rel(CANON, subject="carla", type="exerce_vigilancia_sobre", object="bruno",
             evidence=[gev(CANON, Q_VIGIA, "1")]),
        _rel(CANON, subject="bruno", type="amizade_com", object="carla",
             evidence=[gev(CANON, Q_BRUNO, "2")]),
    ]  # fmt: skip
    for r in g["relations"]:
        r.setdefault("origin_detail", None)
    return g


def make_candidate() -> dict[str, Any]:
    g = _header()
    g["entities"] = [
        {"id": "vizinha", "preferredName": "A vizinha"},
        {"id": "ana_m", "preferredName": "Ana"},
        {"id": "bruno_m", "preferredName": "Bruno"},
        {"id": "carla_m", "preferredName": "Carla"},
        {"id": "dora_m", "preferredName": "Dora"},
    ]
    rels = [
        _rel(CANON, subject="bruno_m", type="vigiado_por", object="vizinha",
             evidence=[gev(CANON, Q_VIGIA, "1")]),
        _rel(CANON, subject="carla_m", type="exerce_coercao_sobre", object="ana_m",
             **{"class": "alegada"}, asserted_by="ana_m", evidence=[gev(CANON, Q_CARLA, "1")]),
        _rel(CANON, subject="carla_m", type="amizade_com", object="ana_m",
             evidence=[gev(CANON, Q_BOLSO, "1")]),
        _rel(CANON, subject="bruno_m", type="age_em_nome_de", object="carla_m",
             evidence=[gev(CANON, Q_BOLSO, "1")]),
        _rel(CANON, subject="ana_m", type="adversario_de", object="dora_m",
             **{"class": "alegada"}, asserted_by="carla_m", evidence=[_contra(Q_CARLA)]),
        _rel(CANON, subject="ana_m", type="exerce_vigilancia_sobre", object="carla_m",
             evidence=[gev(CANON, Q_VIGIA, "1")]),
        _rel(CANON, subject="carla_m", type="amizade_com", object="dora_m",
             evidence=[gev(CANON, Q_CARLA, "1")]),
    ]  # fmt: skip
    for r in rels:
        r["origin"] = "modelo"
        r["origin_detail"] = MODEL
    g["relations"] = rels
    return g


def _compare(ref: dict[str, Any] | None = None, cand: dict[str, Any] | None = None) -> dict:
    return compare_gold(
        GoldFile.model_validate(ref or make_reference()),
        GoldFile.model_validate(cand or make_candidate()),
        ONTOLOGY,
        CANON,
        "1",
    )


def _ids(rel_type: str, subject: str, side: dict[str, Any]) -> str:
    for r in side["relations"]:
        if r["type"] == rel_type and r["subject"] == subject:
            return r["id"]
    raise AssertionError((rel_type, subject))


def _rows(rep: dict, measure: str, kind: str) -> list[dict]:
    return [r for r in rep["divergencias"][measure] if r["divergencia"] == kind]


def test_both_fixtures_are_valid_gold() -> None:
    from map_relations.evaluation.gold import validate_gold

    for g in (make_reference(), make_candidate()):
        assert validate_gold(GoldFile.model_validate(g), ONTOLOGY, CANON).ok


def test_measures_strict_and_relaxed() -> None:
    rep = _compare()
    assert rep["relacoes_referencia"] == 6  # H7 (cap. 2) fica de fora
    rel = rep["medidas"]["relaxada"]["exato"]["micro"]
    est = rep["medidas"]["estrita"]["exato"]["micro"]
    assert (rel["tp"], rel["fp"], rel["fn"]) == (4, 3, 2)
    assert rel["f1"] == 8 / 13
    assert (est["tp"], est["fp"], est["fn"]) == (3, 4, 3)
    assert est["f1"] == 6 / 13
    assert rep["medidas"]["relaxada"]["familia"]["acertos_no_pai"] == 1


def test_names_map_to_reference_ids() -> None:
    """'A vizinha' é alias de Ana na referência; o modelo usa ids próprios."""
    rep = _compare()
    assert rep["pessoas"]["recall"] == 4 / 4
    h1 = _ids("exerce_vigilancia_sobre", "ana", make_reference())
    assert all(r["relacao"] != h1 for r in rep["divergencias"]["relaxada"])


def test_unknown_candidate_name_never_matches() -> None:
    cand = make_candidate()
    cand["entities"][0]["preferredName"] = "Fulano Desconhecido"
    rep = _compare(cand=cand)
    assert rep["pessoas"]["execucao_sem_alinhamento"] == ["Fulano Desconhecido"]
    h1 = _ids("exerce_vigilancia_sobre", "ana", make_reference())
    assert [r["divergencia"] for r in rep["divergencias"]["relaxada"] if r["relacao"] == h1] == [
        "so_no_humano"
    ]


def test_divergences_by_relation_with_location() -> None:
    ref = make_reference()
    rep = _compare()
    h6 = ref["relations"][5]["id"]
    only_human = _rows(rep, "relaxada", "so_no_humano")
    assert [r["relacao"] for r in only_human] == [h6]
    assert only_human[0]["local"] == CANON.locate(span(CANON, Q_VIGIA)[0])
    assert only_human[0]["local"].startswith("cap. 1, § ")
    assert len(_rows(rep, "relaxada", "so_no_modelo")) == 2
    parent = _rows(rep, "relaxada", "tipo_pai")
    assert [(r["tipo_humano"], r["tipo_modelo"]) for r in parent] == [
        ("representa_juridicamente", "age_em_nome_de")
    ]
    assert len(rep["divergencias"]["relaxada"]) == 6
    assert len(rep["divergencias"]["estrita"]) == 7


def test_attribution_divergence_only_in_relaxed_exact() -> None:
    rep = _compare()
    (row,) = _rows(rep, "relaxada", "atribuicao")
    assert row["humano"] == {"tipo": "exerce_coercao_sobre", "classe": "alegada",
                             "asserted_by": "bruno"}  # fmt: skip
    assert row["modelo"]["asserted_by"] == "ana"
    assert _rows(rep, "estrita", "atribuicao") == []
    assert rep["atribuicao"]["alegadas_no_gabarito"] == 2
    assert rep["atribuicao"]["asserted_by_certo"] == 1 / 2


def test_alleged_relation_with_contradicting_evidence_has_no_proof() -> None:
    """M5 é a alegação certa (mesmo asserted_by), mas a única evidência dele contradiz:
    casa como relação e a divergência é de prova, nas duas medidas."""
    rep = _compare()
    h5 = make_reference()["relations"][4]["id"]
    for measure in ("estrita", "relaxada"):
        rows = [r for r in _rows(rep, measure, "prova") if r["relacao"] == h5]
        assert [r["prova_no_modelo"] for r in rows] == ["nenhuma"]
        assert all(r["relacao"] != h5 for r in _rows(rep, measure, "so_no_humano"))
    assert rep["medidas"]["relaxada"]["prova"]["nenhuma"] == 1


def test_contradicting_evidence_does_not_count_as_proof_when_supporting_exists() -> None:
    cand = make_candidate()
    cand["relations"][4]["evidence"].append(gev(CANON, Q_CARLA, "1"))  # agora apoia também
    rep = _compare(cand=cand)
    assert _rows(rep, "relaxada", "prova") == []


def test_control_pair_violation() -> None:
    rep = _compare()
    assert rep["controle"]["pares"] == 1
    assert rep["controle"]["violacoes"] == 1


def test_report_has_no_text_from_the_work() -> None:
    rep = _compare()
    blob = json.dumps(rep, ensure_ascii=False) + render(rep)
    for q in (Q_VIGIA, Q_CARLA, Q_BOLSO, Q_BRUNO):
        assert q not in blob
    assert "cap. 1, § " in render(rep)


def test_empty_candidate_is_all_false_negatives() -> None:
    cand = make_candidate()
    cand["relations"] = []
    rep = _compare(cand=cand)
    micro = rep["medidas"]["relaxada"]["exato"]["micro"]
    assert (micro["tp"], micro["fp"], micro["fn"]) == (0, 0, 6)
    assert len(_rows(rep, "relaxada", "so_no_humano")) == 6


# ── template ──────────────────────────────────────────────────────────────────


def test_template_keeps_header_and_entities_only() -> None:
    gold = make_gold(CANON)
    gold["annotation_rules"] = ["regra"]
    tpl = make_template(GoldFile.model_validate(gold), "5")
    assert tpl["scope"]["chapters"] == ["5"]
    assert tpl["relations"] == [] and tpl["negative_pairs"] == []
    assert tpl["annotation_rules"] == ["regra"]
    assert tpl["source"] == gold["source"]
    assert [e["id"] for e in tpl["entities"]] == ["ana", "bruno", "carla", "dora"]  # sem fictício
    GoldFile.model_validate(tpl)


def test_template_cli_never_overwrites(tmp_path: Path) -> None:
    src = tmp_path / "g.json"
    src.write_text(json.dumps(make_gold(CANON)), encoding="utf-8")
    out = tmp_path / "t.json"
    assert main(["gold", "template", "--gold", str(src), "--chapter", "5", "--out", str(out)]) == 0
    out.write_text("anotação do humano", encoding="utf-8")
    assert main(["gold", "template", "--gold", str(src), "--chapter", "5", "--out", str(out)]) == 2
    assert out.read_text(encoding="utf-8") == "anotação do humano"
    assert main(["gold", "template", "--gold", str(src), "--chapter", "5", "--out", str(src)]) == 2


# ── CLI ───────────────────────────────────────────────────────────────────────


def _files(tmp_path: Path, cand: dict[str, Any] | None = None) -> tuple[Path, Path, Path]:
    ref_p, cand_p = tmp_path / "ref.json", tmp_path / "cand.json"
    ref_p.write_text(json.dumps(make_reference()), encoding="utf-8")
    cand_p.write_text(json.dumps(cand or make_candidate()), encoding="utf-8")
    return ref_p, cand_p, write_processed(tmp_path, CANON)


def test_compare_cli(tmp_path: Path, capsys) -> None:
    ref_p, cand_p, canon_p = _files(tmp_path)
    report = tmp_path / "out" / "r.json"
    code = main(["gold", "compare", "--reference", str(ref_p), "--candidate", str(cand_p),
                 "--chapter", "1", "--canonical", str(canon_p),
                 "--report", str(report)])  # fmt: skip
    assert code == 0
    assert "relaxada" in capsys.readouterr().out
    assert json.loads(report.read_text(encoding="utf-8"))["capitulo"] == "1"


def test_compare_cli_refuses_invalid_files(tmp_path: Path, capsys) -> None:
    bad = make_candidate()
    bad["source"]["content_hash"] = "sha256:" + "0" * 64
    ref_p, cand_p, canon_p = _files(tmp_path, bad)
    code = main(["gold", "compare", "--reference", str(ref_p), "--candidate", str(cand_p),
                 "--chapter", "1", "--canonical", str(canon_p)])  # fmt: skip
    assert code == 1
    assert "erro (candidato)" in capsys.readouterr().out
