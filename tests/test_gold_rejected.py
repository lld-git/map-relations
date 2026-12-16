"""Relações rejeitadas e `revision_log` (ADR 012, adendo B02d) sobre o cenário sintético.

Gabarito do `eval` (tests/eval_helpers.py) mais duas rejeitadas:
  REJ_H  bruno vigia carla, rejeitada pelo humano, com evidência que contradiz (cap. 2)
  REJ_M  carla coage bruno, alegada por ana, rejeitada pelo modelo, sem evidência
Execução mínima:
  c1 Bruno vigia Carla              → FP, rejeitada conhecida nas duas medidas
  c2 Carla coage Bruno, por Bruno   → estrita: FP comum; relaxada: rejeitada conhecida
  c3 Ana vigia Bruno                → acerto (G1)
  c4 Ana amizade_com Bruno          → FP comum
Estrita: 3 FP (1 conhecida, 2 outros). Relaxada: 3 FP (2 conhecidas, 1 outro).

Nenhum trecho de obra protegida entra aqui.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from map_relations.__main__ import main
from map_relations.evaluation.evaluate import evaluate
from map_relations.evaluation.fill_offsets import fill_offsets
from map_relations.evaluation.gold import (
    GoldFile,
    RejectedRelation,
    check_log_append_only,
    relation_id,
    validate_gold,
)
from map_relations.evaluation.gold_compare import compare_gold, render
from map_relations.evaluation.gold_template import make_template
from map_relations.evaluation.report import flat_metrics, render_markdown
from map_relations.evaluation.run_file import RunFile
from tests.eval_helpers import (
    ONTOLOGY,
    Q_BOLSO,
    Q_BRUNO,
    Q_VIGIA,
    gev,
    make_canon,
    make_gold,
    make_run,
    rclaim,
    rev,
)
from tests.gold_helpers import write_processed
from tests.test_gold_compare import MODEL, make_candidate, make_reference

CANON = make_canon()
DAY = "2026-12-15"


def contra(quote: str, chapter: str) -> dict[str, Any]:
    ev = gev(CANON, quote, chapter, support="medio")
    ev["polarity"] = "contradiz"
    return ev


def rejected(by: str = "humano", evidence: Any = None, **kw: Any) -> dict[str, Any]:
    rel: dict[str, Any] = {
        "class": "afirmada",
        "narrative_scope": "obra",
        "origin": "humano",
        "origin_detail": None,
        **kw,
        "evidence": evidence or [],
        "rejection": {"reason": "não se sustenta no escopo", "by": by, "date": DAY},
    }
    rel["id"] = relation_id(RejectedRelation.model_validate({**rel, "id": "x"}), ONTOLOGY)
    return rel


def log(action: str, rid: str, date: str = DAY) -> dict[str, Any]:
    return {"date": date, "actor": "anotador", "action": action, "relation_id": rid,
            "note": "nota"}  # fmt: skip


REJ_H = rejected(subject="bruno", type="exerce_vigilancia_sobre", object="carla",
                 evidence=[contra(Q_BRUNO, "2")])  # fmt: skip
REJ_M = rejected(by="modelo", subject="carla", type="exerce_coercao_sobre", object="bruno",
                 asserted_by="ana", **{"class": "alegada"})  # fmt: skip


def gold_with_rejected(**over: Any) -> dict[str, Any]:
    g = make_gold(CANON)
    g["rejected_relations"] = [copy.deepcopy(REJ_H), copy.deepcopy(REJ_M)]
    g["revision_log"] = [log("criou", REJ_H["id"]), log("rejeitou", REJ_H["id"])]
    g.update(over)
    return g


def check(data: dict[str, Any]):
    return validate_gold(GoldFile.model_validate(data), ONTOLOGY, CANON)


# ── formato e validação ───────────────────────────────────────────────────────


def test_rejected_relations_and_log_are_valid() -> None:
    rep = check(gold_with_rejected())
    assert rep.errors == []
    # rejeitada não entra no relatório de provas
    assert REJ_H["id"] not in rep.proofs


def test_old_gold_without_new_fields_still_loads() -> None:
    g = GoldFile.model_validate(make_gold(CANON))
    assert g.rejected_relations == [] and g.revision_log == []


def test_rejected_may_have_contradicting_evidence_checked_against_canonical() -> None:
    g = gold_with_rejected()
    g["rejected_relations"][0]["evidence"][0]["chapter"] = "1"  # o trecho é do cap. 2
    assert any("relação rejeitada" in e and "chapter '1'" in e for e in check(g).errors)


def test_same_key_in_relations_and_rejected_is_error() -> None:
    g = gold_with_rejected()
    g1 = g["relations"][0]
    dup = rejected(subject=g1["subject"], type=g1["type"], object=g1["object"])
    g["rejected_relations"].append(dup)
    assert any("está em relations e em rejected_relations" in e for e in check(g).errors)


def test_same_key_through_inverse_view_is_also_caught() -> None:
    g = gold_with_rejected()
    g["rejected_relations"].append(rejected(subject="bruno", type="vigiado_por", object="ana"))
    errs = check(g).errors
    assert any("está em relations e em rejected_relations" in e for e in errs)


def test_duplicate_rejected_is_error() -> None:
    g = gold_with_rejected()
    g["rejected_relations"].append(copy.deepcopy(REJ_H))
    assert any("duplica a rejeitada" in e for e in check(g).errors)


def test_rejected_id_must_be_derived_from_claim_key() -> None:
    g = gold_with_rejected()
    g["rejected_relations"][0]["id"] = "r_000000000000"
    g["revision_log"] = []
    assert any("id deveria ser" in e for e in check(g).errors)


def test_rejected_by_model_is_a_warning_until_human_confirms() -> None:
    warn = [w for w in check(gold_with_rejected()).warnings if "aguarda confirmação" in w]
    assert len(warn) == 1 and REJ_M["id"] in warn[0]
    g = gold_with_rejected()
    g["rejected_relations"][1]["rejection"]["by"] = "humano"
    assert not [w for w in check(g).warnings if "aguarda confirmação" in w]


@pytest.mark.parametrize(
    "field,value",
    [("by", "revisor"), ("reason", ""), ("date", "ontem"), ("scope", "caps. 1-3")],
)
def test_rejection_fields_are_checked_by_the_model(field: str, value: str) -> None:
    g = gold_with_rejected()
    g["rejected_relations"][0]["rejection"][field] = value
    with pytest.raises(ValidationError):
        GoldFile.model_validate(g)


def test_rejected_needs_rejection_block() -> None:
    g = gold_with_rejected()
    del g["rejected_relations"][0]["rejection"]
    with pytest.raises(ValidationError):
        GoldFile.model_validate(g)


def test_rejected_keeps_local_rules_of_relations() -> None:
    g = gold_with_rejected()
    del g["rejected_relations"][1]["asserted_by"]  # alegada sem asserted_by
    with pytest.raises(ValidationError):
        GoldFile.model_validate(g)


# ── revision_log ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("field,value", [("action", "apagou"), ("note", ""), ("actor", "")])
def test_log_entry_fields_are_checked_by_the_model(field: str, value: str) -> None:
    g = gold_with_rejected()
    g["revision_log"][0][field] = value
    with pytest.raises(ValidationError):
        GoldFile.model_validate(g)


def test_log_dates_must_not_go_back() -> None:
    g = gold_with_rejected()
    g["revision_log"].append(log("alterou", REJ_H["id"], date="2026-12-01"))
    assert any("anterior à do item anterior" in e for e in check(g).errors)


def test_log_must_cite_an_existing_relation() -> None:
    g = gold_with_rejected()
    g["revision_log"].append(log("alterou", "r_ffffffffffff"))
    assert any("não está em relations nem em rejected_relations" in e for e in check(g).errors)


def test_last_rejection_must_match_where_the_relation_is() -> None:
    g = gold_with_rejected()
    rid = g["relations"][0]["id"]
    g["revision_log"].append(log("rejeitou", rid))
    assert any("última ação" in e and "'rejeitou'" in e for e in check(g).errors)
    g["revision_log"].append(log("restaurou", rid))  # restaurada: coerente outra vez
    assert check(g).errors == []
    g["revision_log"].append(log("restaurou", REJ_H["id"]))
    assert any("'restaurou'" in e and "rejected_relations" in e for e in check(g).errors)


def test_log_is_append_only() -> None:
    old = GoldFile.model_validate(gold_with_rejected())
    grown = gold_with_rejected()
    grown["revision_log"].append(log("alterou", REJ_H["id"]))
    assert check_log_append_only(old, GoldFile.model_validate(grown)) == []
    edited = gold_with_rejected()
    edited["revision_log"][0]["note"] = "reescrita"
    assert check_log_append_only(old, GoldFile.model_validate(edited)) == [
        "revision_log[0] foi alterado (só acréscimos no fim)"
    ]
    shrunk = gold_with_rejected()
    shrunk["revision_log"].pop()
    assert "encolheu" in check_log_append_only(old, GoldFile.model_validate(shrunk))[0]


# ── avaliação ─────────────────────────────────────────────────────────────────


def _run() -> dict[str, Any]:
    run = make_run(CANON)
    run["claims"] = [
        rclaim("Bruno", "exerce_vigilancia_sobre", "Carla", evidence=[rev(CANON, Q_BRUNO)]),
        rclaim("Carla", "exerce_coercao_sobre", "Bruno", "alegada", asserted_by="Bruno",
               evidence=[rev(CANON, Q_BOLSO)]),
        rclaim("Ana", "exerce_vigilancia_sobre", "Bruno", evidence=[rev(CANON, Q_VIGIA)]),
        rclaim("Ana", "amizade_com", "Bruno", evidence=[rev(CANON, Q_VIGIA)]),
    ]  # fmt: skip
    return run


@pytest.fixture(scope="module")
def report() -> dict[str, Any]:
    return evaluate(
        RunFile.model_validate(_run()),
        GoldFile.model_validate(gold_with_rejected()),
        ONTOLOGY,
        CANON,
    )


def test_known_rejected_is_a_false_positive_in_its_own_category(report) -> None:
    strict = report["medidas"]["estrita"]["exato"]
    assert strict["por_tipo"]["micro"]["tp"] == 1
    assert strict["por_tipo"]["micro"]["fp"] == 3  # a rejeitada conhecida conta como FP
    fp = strict["falsos_positivos"]
    assert (fp["total"], fp["rejeitada_conhecida"], fp["outros"]) == (3, 1, 2)
    assert fp["rejeitadas_conhecidas"] == [
        {"claim": "claim#1", "relacao_rejeitada": REJ_H["id"],
         "tipo": "exerce_vigilancia_sobre", "rejeitada_por": "humano"}
    ]  # fmt: skip


def test_relaxed_measure_ignores_asserted_by_when_matching_rejected(report) -> None:
    fp = report["medidas"]["relaxada"]["exato"]["falsos_positivos"]
    assert (fp["total"], fp["rejeitada_conhecida"], fp["outros"]) == (3, 2, 1)
    by = {k["relacao_rejeitada"]: k["rejeitada_por"] for k in fp["rejeitadas_conhecidas"]}
    assert by == {REJ_H["id"]: "humano", REJ_M["id"]: "modelo"}


def test_gold_counts_rejected(report) -> None:
    assert report["gabarito"]["rejeitadas"] == 2
    assert report["gabarito"]["rejeitadas_pelo_modelo"] == 1


def test_rejected_go_to_mlflow_metrics(report) -> None:
    flat = flat_metrics(report)
    assert flat["fp.estrita.rejeitada_conhecida"] == 1.0
    assert flat["fp.relaxada.rejeitada_conhecida"] == 2.0
    assert flat["fp.estrita.outros"] == 2.0
    assert flat["fp.relaxada.total"] == 3.0
    assert flat["gabarito.rejeitadas"] == 2.0
    assert flat["gabarito.rejeitadas_pelo_modelo"] == 1.0


def test_markdown_lists_known_rejected(report) -> None:
    md = render_markdown(report)
    assert "1 rejeitada(s) conhecida(s)" in md
    assert f"casa com a rejeitada {REJ_H['id']}" in md


def test_fictional_rejected_is_ignored() -> None:
    g = gold_with_rejected()
    g["rejected_relations"][0]["fictional"] = True
    rep = evaluate(RunFile.model_validate(_run()), GoldFile.model_validate(g), ONTOLOGY, CANON)
    assert rep["medidas"]["estrita"]["exato"]["falsos_positivos"]["rejeitada_conhecida"] == 0


def test_without_rejected_the_category_is_zero() -> None:
    rep = evaluate(
        RunFile.model_validate(_run()), GoldFile.model_validate(make_gold(CANON)), ONTOLOGY, CANON
    )
    fp = rep["medidas"]["estrita"]["exato"]["falsos_positivos"]
    assert fp["rejeitada_conhecida"] == 0 and fp["outros"] == fp["total"] == 3


# ── fill-offsets e template ───────────────────────────────────────────────────


def test_fill_offsets_fills_rejected_anchors_and_accepts_rejected_without_evidence() -> None:
    g = gold_with_rejected()
    g["rejected_relations"][0]["evidence"][0]["anchor"] = {"exact": Q_BRUNO}
    new, rep = fill_offsets(g, CANON)
    assert rep.ok and new is not None
    filled = new["rejected_relations"][0]["evidence"][0]["anchor"]
    assert filled["startOffset"] == CANON.text.index(Q_BRUNO)
    assert new["rejected_relations"][1]["evidence"] == []
    assert new["revision_log"] == g["revision_log"]  # o log passa intacto
    assert check(new).errors == []


def test_fill_offsets_error_in_rejected_anchor_writes_nothing() -> None:
    g = gold_with_rejected()
    g["rejected_relations"][0]["evidence"][0]["anchor"] = {"exact": "não existe no texto"}
    new, rep = fill_offsets(g, CANON)
    assert new is None and not rep.ok


def test_template_drops_rejected_and_log() -> None:
    data = make_template(GoldFile.model_validate(gold_with_rejected()), "5")
    assert data["rejected_relations"] == [] and data["revision_log"] == []
    GoldFile.model_validate(data)


# ── gold compare ──────────────────────────────────────────────────────────────


def _model_rel(rel: dict[str, Any]) -> dict[str, Any]:
    rel["origin"] = "modelo"
    rel["origin_detail"] = MODEL
    return rel


def _compare_with_rejections() -> dict[str, Any]:
    ref = make_reference()
    ref["rejected_relations"] = [
        # o modelo propõe esta (M6): so_no_modelo marcada
        rejected(subject="ana", type="exerce_vigilancia_sobre", object="carla",
                 evidence=[contra(Q_VIGIA, "1")]),
        # os dois rejeitam esta (sem evidência: vale em qualquer capítulo)
        rejected(subject="dora", type="amizade_com", object="bruno"),
        # de outro capítulo: fica fora da comparação do cap. 1
        rejected(subject="dora", type="adversario_de", object="bruno",
                 evidence=[contra(Q_BRUNO, "2")]),
    ]  # fmt: skip
    cand = make_candidate()
    cand["rejected_relations"] = [
        # o humano aceitou (H6): modelo_rejeitou
        _model_rel(rejected(by="modelo", subject="carla_m", type="exerce_vigilancia_sobre",
                            object="bruno_m", evidence=[contra(Q_VIGIA, "1")])),
        _model_rel(rejected(by="modelo", subject="dora_m", type="amizade_com",
                            object="bruno_m")),
    ]  # fmt: skip
    for side in (ref, cand):
        assert check(side).errors == []
    return compare_gold(
        GoldFile.model_validate(ref), GoldFile.model_validate(cand), ONTOLOGY, CANON, "1"
    )


def test_compare_counts_rejections() -> None:
    rj = _compare_with_rejections()["rejeicoes"]
    assert rj["humano"] == 2  # a do cap. 2 sai
    assert rj["modelo"] == 2
    assert rj["em_comum"] == {"estrita": 1, "relaxada": 1}
    assert rj["propostas_rejeitadas_pelo_humano"] == {"estrita": 1, "relaxada": 1}


def test_compare_marks_model_proposal_rejected_by_human() -> None:
    rep = _compare_with_rejections()
    rid = rejected(subject="ana", type="exerce_vigilancia_sobre", object="carla")["id"]
    for m in ("estrita", "relaxada"):
        marked = [r for r in rep["divergencias"][m] if r.get("rejeitada_pelo_humano")]
        assert [r["rejeitada_pelo_humano"] for r in marked] == [rid]
        assert marked[0]["divergencia"] == "so_no_modelo"


def test_compare_reports_what_the_model_rejected_and_the_human_accepted() -> None:
    rep = _compare_with_rejections()
    h6 = next(
        r["id"] for r in make_reference()["relations"]
        if r["subject"] == "carla" and r["type"] == "exerce_vigilancia_sobre"
    )  # fmt: skip
    for m in ("estrita", "relaxada"):
        rows = [r for r in rep["divergencias"][m] if r["divergencia"] == "modelo_rejeitou"]
        assert [r["relacao"] for r in rows] == [h6]
        assert rows[0]["local"].startswith("cap. 1")
    text = render(rep)
    assert "modelo_rejeitou" in text and "rejeitadas: 2 do humano, 2 do modelo" in text


def test_compare_without_rejections_has_zero_counts() -> None:
    rep = compare_gold(
        GoldFile.model_validate(make_reference()),
        GoldFile.model_validate(make_candidate()),
        ONTOLOGY, CANON, "1",
    )  # fmt: skip
    assert rep["rejeicoes"]["humano"] == rep["rejeicoes"]["modelo"] == 0
    assert rep["rejeicoes"]["em_comum"] == {"estrita": 0, "relaxada": 0}


# ── CLI ───────────────────────────────────────────────────────────────────────


def _write(tmp_path: Path, name: str, data: dict[str, Any]) -> Path:
    p = tmp_path / name
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


def test_cli_validate_warns_model_rejection_and_checks_previous(tmp_path: Path, capsys) -> None:
    canonical = write_processed(tmp_path, CANON)
    old = _write(tmp_path, "old.json", gold_with_rejected())
    assert main(["gold", "validate", "--gold", str(old), "--canonical", str(canonical)]) == 0
    out = capsys.readouterr().out
    assert "aguarda confirmação humana" in out
    assert "2 rejeitadas" in out and "2 itens no revision_log" in out

    edited = gold_with_rejected()
    edited["revision_log"] = edited["revision_log"][1:]
    new = _write(tmp_path, "new.json", edited)
    code = main(["gold", "validate", "--gold", str(new), "--canonical", str(canonical),
                 "--previous", str(old)])  # fmt: skip
    assert code == 1
    assert "revision_log" in capsys.readouterr().out
