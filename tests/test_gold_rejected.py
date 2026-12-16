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


def rejected(
    by: str = "humano", evidence: Any = None, chapters: Any = ("1", "2", "3"), **kw: Any
) -> dict[str, Any]:
    rel: dict[str, Any] = {
        "class": "afirmada",
        "narrative_scope": "obra",
        "origin": "humano",
        "origin_detail": None,
        **kw,
        "evidence": evidence or [],
        "rejection": {"reason": "não se sustenta no escopo", "by": by, "date": DAY,
                      "chapters": list(chapters)},
    }
    rel["id"] = relation_id(RejectedRelation.model_validate({**rel, "id": "x"}), ONTOLOGY)
    return rel


def log(action: str, rid: str, date: str = DAY) -> dict[str, Any]:
    return {"date": date, "actor": "anotador", "action": action, "relation_id": rid,
            "reason": "motivo"}  # fmt: skip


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
    [("by", "revisor"), ("reason", ""), ("date", "ontem"), ("scope", "caps. 1-3"),
     ("scoring", "falso positivo"), ("chapters", [])],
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


@pytest.mark.parametrize("field,value", [("action", "apagou"), ("reason", ""), ("actor", "")])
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
    edited["revision_log"][0]["reason"] = "reescrita"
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


# ── capítulos da rejeição (rejection.chapters) ────────────────────────────────

_NINE = "".join(
    f"# Capítulo {roman}\n\nAna vigiava Bruno no capítulo de número {n}, sem pressa.\n\n"
    for n, roman in enumerate(["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"], 1)
)


def _nine_chapters_case(chapter_of_proof: int) -> dict[str, Any]:
    """Rejeitada nos caps. 1–3; a proposta tem prova só no capítulo dado."""
    from map_relations.ingest.markdown import parse_markdown

    canon = parse_markdown(_NINE, title="nove", kind="txt")
    quote = f"Ana vigiava Bruno no capítulo de número {chapter_of_proof}"
    start = canon.text.index(quote)
    assert canon.paragraph_at(start).chapter == chapter_of_proof
    gold = make_gold(CANON)
    gold["scope"]["chapters"] = [str(n) for n in range(1, 10)]
    gold["relations"], gold["negative_pairs"] = [], []
    gold["rejected_relations"] = [
        rejected(subject="ana", type="exerce_vigilancia_sobre", object="bruno",
                 chapters=["1", "2", "3"])
    ]  # fmt: skip
    run = make_run(CANON)
    run["claims"] = [
        rclaim("Ana", "exerce_vigilancia_sobre", "Bruno",
               evidence=[{"quote": quote, "startOffset": start,
                          "endOffset": start + len(quote)}])
    ]  # fmt: skip
    return evaluate(RunFile.model_validate(run), GoldFile.model_validate(gold), ONTOLOGY, canon)


def test_rejected_in_chapters_1_3_proposal_proved_only_in_chapter_9_is_a_common_fp() -> None:
    for m in ("estrita", "relaxada"):
        fp = _nine_chapters_case(9)["medidas"][m]["exato"]["falsos_positivos"]
        assert (fp["total"], fp["rejeitada_conhecida"], fp["outros"]) == (1, 0, 1)


def test_same_proposal_proved_in_a_rejection_chapter_is_known_rejected() -> None:
    fp = _nine_chapters_case(2)["medidas"]["estrita"]["exato"]["falsos_positivos"]
    assert (fp["total"], fp["rejeitada_conhecida"], fp["outros"]) == (1, 1, 0)


def test_proposal_without_located_evidence_is_a_common_fp() -> None:
    run = _run()
    run["claims"] = [rclaim("Bruno", "exerce_vigilancia_sobre", "Carla")]
    rep = evaluate(
        RunFile.model_validate(run), GoldFile.model_validate(gold_with_rejected()),
        ONTOLOGY, CANON,
    )  # fmt: skip
    assert rep["medidas"]["estrita"]["exato"]["falsos_positivos"]["rejeitada_conhecida"] == 0


# ── rejeitada no exato, acerto no tipo pai ────────────────────────────────────


def test_exact_match_with_rejected_and_parent_hit_with_valid_relation() -> None:
    """G4 (válida): bruno representa_juridicamente carla. Rejeitada: bruno age_em_nome_de
    carla (tipo irmão, mesmo pai). A proposta age_em_nome_de é rejeitada conhecida na
    medida exata e acerto no tipo pai na medida hierárquica."""
    gold = make_gold(CANON)
    gold["rejected_relations"] = [
        rejected(subject="bruno", type="age_em_nome_de", object="carla")
    ]
    run = make_run(CANON)
    run["claims"] = [
        rclaim("Bruno", "age_em_nome_de", "Carla", evidence=[rev(CANON, Q_BRUNO)])
    ]
    rep = evaluate(RunFile.model_validate(run), GoldFile.model_validate(gold), ONTOLOGY, CANON)
    for m in ("estrita", "relaxada"):
        exact = rep["medidas"][m]["exato"]
        assert exact["por_tipo"]["micro"]["tp"] == 0
        assert exact["falsos_positivos"]["rejeitada_conhecida"] == 1
        assert exact["falsos_positivos"]["outros"] == 0
        fam = rep["medidas"][m]["familia"]
        assert fam["acertos_no_pai"] == 1
        assert fam["micro"]["tp"] == 1 and fam["micro"]["fp"] == 0


# ── id estável da evidência ───────────────────────────────────────────────────


def test_evidence_id_depends_only_on_the_quote() -> None:
    from map_relations.evaluation.gold import evidence_id

    eid = evidence_id(Q_VIGIA)
    assert eid.startswith("e_") and len(eid) == 14
    assert evidence_id(Q_VIGIA) == eid and evidence_id(Q_BOLSO) != eid


def _log_on_evidence(field: str) -> dict[str, Any]:
    g = gold_with_rejected()
    entry = log("alterou", g["relations"][0]["id"])
    entry.update(field=field, before="alto", after="medio")
    g["revision_log"].append(entry)
    return g


def test_log_cites_evidence_by_stable_id() -> None:
    from map_relations.evaluation.gold import evidence_id

    rep = check(_log_on_evidence(f"evidence[{evidence_id(Q_VIGIA)}].support"))
    assert rep.errors == []
    assert not [w for w in rep.warnings if "não está mais" in w]


def test_log_citing_evidence_by_index_is_error() -> None:
    errs = check(_log_on_evidence("evidence[0].support")).errors
    assert any("sem o id estável" in e for e in errs)


def test_log_citing_evidence_no_longer_in_the_relation_is_only_a_warning() -> None:
    rep = check(_log_on_evidence("evidence[e_000000000000].support"))
    assert rep.errors == []
    assert any("não está mais" in w for w in rep.warnings)


def test_two_evidences_with_the_same_quote_in_a_relation_is_error() -> None:
    g = gold_with_rejected()
    g["relations"][0]["evidence"].append(copy.deepcopy(g["relations"][0]["evidence"][0]))
    assert any("mesmo id" in e for e in check(g).errors)


def test_same_evidence_id_in_a_rejected_relation_is_error_too() -> None:
    """Pendência do B02d: a regra vale também em `rejected_relations`, e o id depende só
    da citação (mudar suporte ou polaridade não gera outro id)."""
    from map_relations.evaluation.gold import evidence_id

    g = gold_with_rejected()
    rej = g["rejected_relations"][0]
    twin = copy.deepcopy(rej["evidence"][0])
    twin.update(support="baixo", polarity="apoia")
    rej["evidence"].append(twin)
    errs = [e for e in check(g).errors if "mesmo id" in e]
    assert errs == [
        f"relação rejeitada {REJ_H['id']}: duas evidências com o mesmo id "
        f"{evidence_id(Q_BRUNO)} (mesma citação)"
    ]


def test_different_quotes_in_the_same_relation_have_different_ids() -> None:
    g = gold_with_rejected()
    g["relations"][0]["evidence"].append(gev(CANON, Q_BOLSO, "1"))
    assert not [e for e in check(g).errors if "mesmo id" in e]


# ── migração do formato da revisão dos caps. 1–3 (uso único) ──────────────────


def _legacy() -> tuple[dict[str, Any], dict[str, str]]:
    """Gabarito no formato antigo: âncora mínima com `type`, `insuficiente`,
    rejection com scope/note/scoring, log com índice de evidência e uma relação
    trocada no lugar (alegada por bruno → inferida) com o id antigo."""
    from map_relations.evaluation.migrate_gold import _derived_id

    g = make_gold(CANON)
    minimal = {"exact": Q_VIGIA, "type": "TextQuoteSelector"}
    a: dict[str, Any] = {
         "id": "", "subject": "ana", "type": "exerce_vigilancia_sobre", "object": "bruno",
         "class": "afirmada", "narrative_scope": "obra", "origin": "modelo_revisado",
         "origin_detail": {"model": "desconhecido"}, "fictional": False,
         "evidence": [{"chapter": "1", "anchor": dict(minimal), "support": "medio",
                       "polarity": "apoia", "note": "n"}],
         "provas_em_conjunto": "suficiente"}  # fmt: skip
    b = copy.deepcopy(a)
    b.update(subject="carla", type="exerce_coercao_sobre", object="ana", **{"class": "inferida"})
    b["evidence"][0]["anchor"] = {"exact": Q_BOLSO, "type": "TextQuoteSelector"}
    old_b = {**b, "class": "alegada", "asserted_by": "bruno"}
    c = copy.deepcopy(a)
    c.update(subject="bruno", type="amizade_com", object="carla",
             provas_em_conjunto="insuficiente")  # fmt: skip
    c["evidence"][0].update(anchor={"exact": Q_BRUNO, "type": "TextQuoteSelector"},
                            chapter="2", polarity="contradiz")  # fmt: skip
    c["rejection"] = {"reason": "motivo", "scope": "capítulos 1-3", "note": "observação",
                      "scoring": "falso positivo se …"}  # fmt: skip
    a["id"] = _derived_id(a, ONTOLOGY)
    b["id"] = _derived_id(old_b, ONTOLOGY)  # o id antigo ficou
    c["id"] = _derived_id(c, ONTOLOGY)
    g["relations"], g["rejected_relations"] = [a, b], [c]
    g["revision_log"] = [
        {"relation_id": a["id"], "field": "evidence[0].support", "before": "alto",
         "after": "medio", "reason": "r-a"},
        {"relation_id": b["id"], "field": "class", "before": "alegada", "after": "inferida",
         "reason": "r-b"},
        {"relation_id": b["id"], "field": "asserted_by", "before": "bruno", "after": None,
         "reason": "r-b"},
        {"relation_id": b["id"], "field": "provas_em_conjunto", "before": None,
         "after": "suficiente", "reason": "r-b2"},
        {"relation_id": c["id"], "field": "relations", "before": "relations",
         "after": "rejected_relations", "reason": "r-c"},
    ]  # fmt: skip
    return g, {"a": a["id"], "b_old": b["id"], "b_new": _derived_id(b, ONTOLOGY), "c": c["id"]}


def _migrate() -> tuple[dict[str, Any], dict[str, str], Any]:
    import datetime as dt

    from map_relations.evaluation.migrate_gold import migrate_b02d

    legacy, ids = _legacy()
    out, rep = migrate_b02d(legacy, ONTOLOGY, dt.date(2026, 12, 16))
    assert rep.ok, rep.errors
    assert out is not None
    return out, ids, rep


def test_migration_then_fill_offsets_gives_a_valid_gold() -> None:
    out, _, _ = _migrate()
    filled, frep = fill_offsets(out, CANON)
    assert frep.ok and filled is not None
    assert check(filled).errors == []


def test_migration_rejection_fields() -> None:
    out, ids, rep = _migrate()
    c = next(r for r in out["rejected_relations"] if r["id"] == ids["c"])
    assert c["rejection"] == {"reason": "motivo; observação", "by": "modelo",
                              "date": "2026-12-16", "chapters": ["1", "2", "3"]}  # fmt: skip
    assert "provas_em_conjunto" not in c
    assert all("type" not in e["anchor"] for r in out["relations"] for e in r["evidence"])
    assert rep.counts["rejection_scoring_descartado"] == 1


def test_migration_replaces_in_place_identity_change() -> None:
    out, ids, rep = _migrate()
    assert rep.replaced == {ids["b_old"]: ids["b_new"]}
    assert ids["b_new"] in {r["id"] for r in out["relations"]}
    old = next(r for r in out["rejected_relations"] if r["id"] == ids["b_old"])
    assert (old["class"], old["asserted_by"]) == ("alegada", "bruno")
    assert old["rejection"]["reason"] == f"asserted_by errado: substituída por {ids['b_new']}"


def test_migration_log() -> None:
    from map_relations.evaluation.gold import evidence_id

    out, ids, _ = _migrate()
    log_ = out["revision_log"]
    assert [(e["action"], e["relation_id"]) for e in log_] == [
        ("alterou", ids["a"]),
        ("rejeitou", ids["b_old"]),
        ("criou", ids["b_new"]),
        ("alterou", ids["b_new"]),  # provas_em_conjunto da relação atual: id novo
        ("rejeitou", ids["c"]),
    ]
    assert log_[0]["field"] == f"evidence[{evidence_id(Q_VIGIA)}].support"
    assert all(e["actor"] == "modelo" and e["date"] == "2026-12-16" for e in log_)
    assert log_[2]["reason"] == "r-b"


def test_migration_refuses_id_mismatch_without_log() -> None:
    import datetime as dt

    from map_relations.evaluation.migrate_gold import migrate_b02d

    legacy, _ = _legacy()
    legacy["revision_log"] = []
    out, rep = migrate_b02d(legacy, ONTOLOGY, dt.date(2026, 12, 16))
    assert out is None and any("nada a reconstruir" in e for e in rep.errors)


def test_parse_chapters() -> None:
    from map_relations.evaluation.migrate_gold import parse_chapters

    assert parse_chapters("capítulos 1-3") == ["1", "2", "3"]
    assert parse_chapters("capítulos 1, 2 e 5") == ["1", "2", "5"]
    assert parse_chapters("sem número") == []


def test_cli_migrate_never_overwrites(tmp_path: Path, capsys) -> None:
    legacy, _ = _legacy()
    src = _write(tmp_path, "legacy.json", legacy)
    out = tmp_path / "migrated.json"
    assert main(["gold", "migrate", "--gold", str(src), "--out", str(src)]) == 2
    assert main(["gold", "migrate", "--gold", str(src), "--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["revision_log"]
    assert main(["gold", "migrate", "--gold", str(src), "--out", str(out)]) == 2
    assert json.loads(src.read_text(encoding="utf-8")) == legacy  # entrada intacta
