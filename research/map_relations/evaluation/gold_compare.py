"""`gold compare` (B02 §9): anotação do modelo × anotação do humano num capítulo.

O humano é a referência. O motor é o mesmo do `eval` (§7): o candidato (um
gabarito em formato `GoldFile`) vira uma execução e é avaliado contra a
referência restrita ao capítulo, com as medidas estrita e relaxada.

- Nomes → ids: o candidato é lido por `preferredName`/alias; cada nome é ligado
  à entidade da referência pelo alinhador do `eval` (nome ou alias normalizado).
  Nome sem casamento ou ambíguo nunca vira acerto.
- Evidência do candidato: só a que `apoia` conta como prova; a que `contradiz`
  fica de fora. Uma relação cuja única evidência contradiz pode casar como
  relação, mas aparece como divergência de prova.
- Divergências: uma linha por relação, com `cap. X, § Y`; nunca trecho do texto.
"""

from __future__ import annotations

from typing import Any

from map_relations.core.ingest_contract import IngestResult
from map_relations.core.models import NarrativeScope
from map_relations.core.ontology import Ontology
from map_relations.evaluation.evaluate import (
    _Aligner,
    _gold_items,
    _proof_of_match,
    _run_items,
    evaluate,
)
from map_relations.evaluation.gold import GoldFile, GoldRelation, Polarity
from map_relations.evaluation.matching import MEASURES, EvalInputError, Item, match
from map_relations.evaluation.run_file import RunFile

Report = dict[str, Any]


def restrict_to_chapter(gold: GoldFile, chapter: str) -> GoldFile:
    """Só o que toca o capítulo: relações com evidência nele e pares de controle dele."""
    rels = [
        r
        for r in gold.relations
        if not r.fictional and any(e.chapter == chapter for e in r.evidence)
    ]
    pairs = [
        p.model_copy(update={"chapters": [chapter]})
        for p in gold.negative_pairs
        if not p.fictional and chapter in p.chapters
    ]
    scope = gold.scope.model_copy(update={"chapters": [chapter]})
    return gold.model_copy(update={"relations": rels, "negative_pairs": pairs, "scope": scope})


def candidate_as_run(
    candidate: GoldFile, chapter: str, run_id: str = "compare"
) -> tuple[RunFile, list[GoldRelation]]:
    """(execução, relações do candidato na mesma ordem das claims: `claim#n` = n-ésima)."""
    names = {e.id: e for e in candidate.entities if not e.fictional}

    def name(ref: str) -> str:
        if ref not in names:
            raise EvalInputError([f"candidato: entidade '{ref}' não existe"])
        return names[ref].preferred_name

    rels = [
        r
        for r in candidate.relations
        if not r.fictional and any(e.chapter == chapter for e in r.evidence)
    ]
    claims = []
    for r in rels:
        claims.append(
            {
                "subject": name(r.subject),
                "type": r.type_,
                "object": name(r.object_),
                "class": r.class_.value,
                "asserted_by": name(r.asserted_by) if r.asserted_by else None,
                "narrative_scope": r.narrative_scope.value,
                "evidence": [
                    {
                        "quote": e.anchor.exact,
                        "startOffset": e.anchor.start_offset,
                        "endOffset": e.anchor.end_offset,
                    }
                    for e in r.evidence
                    if e.polarity is Polarity.apoia
                ],
            }
        )
    model = next(
        (r.origin_detail.model for r in rels if r.origin_detail and r.origin_detail.model),
        "candidato",
    )
    run = RunFile.model_validate(
        {
            "schema_version": 1,
            "run_id": run_id,
            "meta": {"model": model, "prompt_version": "gold-compare"},
            "entities": [
                {"name": e.preferred_name, "aliases": e.aliases} for e in names.values()
            ],
            "claims": claims,
            "calls": [],
        }
    )
    return run, rels


def _loc(canon: IngestResult, offset: int | None) -> str:
    if offset is None:
        return "sem evidência"
    try:
        return canon.locate(offset)
    except ValueError:
        return "fora do texto"


def _describe(it: Item) -> dict[str, Any]:
    return {
        "tipo": it.type_id,
        "classe": it.class_.value,
        "asserted_by": it.asserted_by,
    }


def _divergences(
    run: RunFile,
    cand_rels: list[GoldRelation],
    reference: GoldFile,
    ontology: Ontology,
    canon: IngestResult,
) -> dict[str, list[dict[str, Any]]]:
    types = {rt.id: rt for rt in ontology.relation_types()}
    aligner = _Aligner(reference, run)
    gold_items, unproved_items, _ = _gold_items(reference, ontology, types)
    unproved_keys = frozenset(g.relaxed_key for g in unproved_items if g.valid_type)
    run_items, _extra = _run_items(
        run, aligner, ontology, types, canon, set(reference.scope.chapters)
    )
    g_main = [g for g in gold_items if g.scope is NarrativeScope.obra]
    r_main = [r for r in run_items if r.scope is NarrativeScope.obra]

    def cand_id(it: Item) -> str:
        return cand_rels[int(it.ref.split("#")[1]) - 1].id

    def cand_loc(it: Item) -> str:
        rel = cand_rels[int(it.ref.split("#")[1]) - 1]
        return _loc(canon, rel.evidence[0].anchor.start_offset)

    def ref_loc(g: Item) -> str:
        assert g.relation is not None
        sup = [e for e in g.relation.evidence if e.polarity is Polarity.apoia]
        ev = (sup or g.relation.evidence)[0]
        return _loc(canon, ev.anchor.start_offset)

    out: dict[str, list[dict[str, Any]]] = {}
    for measure in MEASURES:
        m = match(r_main, g_main, measure, ontology, unproved_keys)
        rows: list[dict[str, Any]] = []
        for g in m.golds_unmatched:
            rows.append(
                {"divergencia": "so_no_humano", "relacao": g.ref, "local": ref_loc(g),
                 **_describe(g)}
            )  # fmt: skip
        for r in m.runs_unmatched:
            rows.append(
                {"divergencia": "so_no_modelo", "relacao": cand_id(r), "local": cand_loc(r),
                 **_describe(r)}
            )  # fmt: skip
        for r, g in m.parent:
            rows.append(
                {"divergencia": "tipo_pai", "relacao": g.ref, "relacao_modelo": cand_id(r),
                 "local": ref_loc(g), "tipo_humano": g.type_id, "tipo_modelo": r.type_id}
            )  # fmt: skip
        for r, g in m.exact:
            if r.class_ != g.class_ or r.asserted_by != g.asserted_by:
                rows.append(
                    {"divergencia": "atribuicao", "relacao": g.ref, "relacao_modelo": cand_id(r),
                     "local": ref_loc(g), "humano": _describe(g), "modelo": _describe(r)}
                )  # fmt: skip
            proof = _proof_of_match(r, g, canon.text)
            if proof in ("parcial", "nenhuma"):
                rows.append(
                    {"divergencia": "prova", "relacao": g.ref, "relacao_modelo": cand_id(r),
                     "local": ref_loc(g), "prova_no_modelo": proof}
                )  # fmt: skip
        out[measure] = rows
    return out


def compare_gold(
    reference: GoldFile,
    candidate: GoldFile,
    ontology: Ontology,
    canon: IngestResult,
    chapter: str,
) -> Report:
    ref = restrict_to_chapter(reference, chapter)
    run, cand_rels = candidate_as_run(candidate, chapter)
    report = evaluate(run, ref, ontology, canon)
    return {
        "capitulo": chapter,
        "referencia": "humano",
        "relacoes_referencia": report["gabarito"]["relacoes_positivas"],
        "relacoes_sem_prova_ignoradas": report["gabarito"]["relacoes_sem_prova_ignoradas"],
        "relacoes_modelo": len(cand_rels),
        "medidas": {
            m: {
                "exato": report["medidas"][m]["exato"]["por_tipo"],
                "familia": report["medidas"][m]["familia"],
                "prova": report["medidas"][m]["prova"],
            }
            for m in MEASURES
        },
        "atribuicao": report["atribuicao"],
        "pessoas": report["pessoas"],
        "controle": report["controle"],
        "alertas": report["alertas"],
        "divergencias": _divergences(run, cand_rels, ref, ontology, canon),
    }


def _fmt(x: float | None) -> str:
    return "—" if x is None else f"{x:.2f}"


def render(rep: Report) -> str:
    lines = [
        f"comparação do capítulo {rep['capitulo']} (referência: humano) — "
        f"{rep['relacoes_referencia']} relações do humano, {rep['relacoes_modelo']} do modelo",
    ]
    for m in MEASURES:
        micro = rep["medidas"][m]["exato"]["micro"]
        fam = rep["medidas"][m]["familia"]["micro"]
        lines.append(
            f"{m:9} P {_fmt(micro['p'])}  R {_fmt(micro['r'])}  F1 {_fmt(micro['f1'])}  "
            f"(TP {micro['tp']} FP {micro['fp']} FN {micro['fn']}) | família F1 {_fmt(fam['f1'])}"
        )
    a = rep["atribuicao"]
    lines.append(
        f"atribuição: classe certa {_fmt(a['classe_certa'])}, "
        f"asserted_by certo {_fmt(a['asserted_by_certo'])} "
        f"({a['alegadas_no_gabarito']} alegadas do humano)"
    )
    c = rep["controle"]
    lines.append(f"pares de controle violados pelo modelo: {c['violacoes']} de {c['pares']}")
    for m in MEASURES:
        rows = rep["divergencias"][m]
        lines.append(f"divergências ({m}): {len(rows)}")
        for r in rows:
            extra = ""
            if r["divergencia"] == "tipo_pai":
                extra = f" humano={r['tipo_humano']} modelo={r['tipo_modelo']}"
            elif r["divergencia"] == "atribuicao":
                extra = f" humano={r['humano']['classe']}/{r['humano']['asserted_by']}"
                extra += f" modelo={r['modelo']['classe']}/{r['modelo']['asserted_by']}"
            elif r["divergencia"] == "prova":
                extra = f" prova_no_modelo={r['prova_no_modelo']}"
            else:
                extra = f" {r['tipo']} {r['classe']}"
                if r["asserted_by"]:
                    extra += f" por {r['asserted_by']}"
            lines.append(f"  {r['divergencia']:13} {r['relacao']} — {r['local']}{extra}")
    return "\n".join(lines)
