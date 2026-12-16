"""`gold migrate` (B02d): gabarito da revisão dos caps. 1–3 → formato do adendo B02d.

Uso único, tudo ou nada; a entrada nunca é alterada. As decisões de cada passo
estão no adendo B02d do ADR 012:

- `provas_em_conjunto: insuficiente` sai (o schema só aceita `suficiente`);
- `anchor.type = TextQuoteSelector` sai (o fill-offsets completa a âncora);
- `rejection`: `scoring` sai; `scope` vira `chapters`; `note` vai para `reason`;
  `by = modelo` e `date = hoje` onde faltarem;
- relação cuja identidade (tipo, sujeito, objeto, `asserted_by`, `narrative_scope`)
  foi trocada no lugar, com o id antigo: a versão antiga é reconstruída pelo
  `before` do log e rejeitada ("<campo> errado: substituída por r_…"); a nova
  ganha o id derivado da chave; o log recebe `rejeitou` + `criou`;
- `revision_log`: `date = hoje`, `actor = modelo` e `action` deduzida onde
  faltarem; `evidence[<índice>]` vira `evidence[<id estável>]`.

O relatório só traz ids, campos e contagens: nenhum trecho da obra.
"""

from __future__ import annotations

import copy
import datetime as dt
import re
from dataclasses import dataclass, field
from typing import Any

from map_relations.core.ontology import Ontology
from map_relations.evaluation.gold import GoldRelation, evidence_id, relation_id

IDENTITY_FIELDS = ("type", "subject", "object", "asserted_by", "narrative_scope")
_FOLDED = (*IDENTITY_FIELDS, "class")  # trocados junto com a identidade
_REJECTION_KEYS = {"reason", "note", "scope", "scoring", "by", "date", "chapters"}
_RANGE = re.compile(r"(\d+)\s*[-–]\s*(\d+)")
_EV_INDEX = re.compile(r"^evidence\[(\d+)\]")


@dataclass
class MigrationReport:
    counts: dict[str, int] = field(default_factory=dict)
    replaced: dict[str, str] = field(default_factory=dict)  # id antigo → id novo
    errors: list[str] = field(default_factory=list)

    def bump(self, key: str, n: int = 1) -> None:
        self.counts[key] = self.counts.get(key, 0) + n

    @property
    def ok(self) -> bool:
        return not self.errors

    def render(self) -> str:
        lines = [f"{k}: {n}" for k, n in sorted(self.counts.items())]
        lines += [f"substituída: {old} → {new}" for old, new in self.replaced.items()]
        lines += [f"erro: {e}" for e in self.errors]
        return "\n".join(lines) or "nada a migrar"


def parse_chapters(scope: str) -> list[str]:
    """"capítulos 1-3" → ["1", "2", "3"]; "capítulos 1, 2 e 5" → ["1", "2", "5"]."""
    out: list[str] = []
    for a, b in _RANGE.findall(scope):
        out += [str(n) for n in range(int(a), int(b) + 1)]
    rest = _RANGE.sub(" ", scope)
    out += re.findall(r"\d+", rest)
    return sorted(set(out), key=int)


def _derived_id(rel: dict[str, Any], ontology: Ontology) -> str:
    """Id derivado da chave; só os campos de identidade importam (a classe fica fora
    da chave, então a sonda usa a que o `asserted_by` permite)."""
    probe = {k: rel.get(k) for k in IDENTITY_FIELDS}
    probe.update(
        id="x",
        origin="humano",
        evidence=[{"chapter": "1", "support": "alto", "polarity": "apoia",
                   "anchor": {"exact": "x", "prefix": "", "suffix": "",
                              "startOffset": 0, "endOffset": 1}}],
        **{"class": "alegada" if rel.get("asserted_by") else "afirmada"},
    )  # fmt: skip
    return relation_id(GoldRelation.model_validate(probe), ontology)


def _clean_relation(rel: dict[str, Any], rep: MigrationReport) -> None:
    if rel.get("provas_em_conjunto") == "insuficiente":
        del rel["provas_em_conjunto"]
        rep.bump("provas_em_conjunto_insuficiente_removido")
    for ev in rel.get("evidence") or []:
        anchor = ev.get("anchor") if isinstance(ev, dict) else None
        if isinstance(anchor, dict) and "type" in anchor:
            if anchor["type"] != "TextQuoteSelector":
                rep.errors.append(f"relação {rel.get('id')}: anchor.type desconhecido")
                continue
            del anchor["type"]
            rep.bump("anchor_type_removido")


def _migrate_rejection(
    rel: dict[str, Any], today: str, default_chapters: list[str], rep: MigrationReport
) -> None:
    old = rel.get("rejection") or {}
    tag = f"rejeitada {rel.get('id')}"
    unknown = set(old) - _REJECTION_KEYS
    if unknown:
        rep.errors.append(f"{tag}: campos desconhecidos em rejection: {sorted(unknown)}")
        return
    parts = [p for p in (old.get("reason"), old.get("note")) if p]
    if not parts:
        rep.errors.append(f"{tag}: rejection sem reason nem note")
        return
    new: dict[str, Any] = {"reason": "; ".join(parts)}
    if old.get("note"):
        rep.bump("rejection_note_em_reason")
    new["by"] = old.get("by") or "modelo"
    new["date"] = old.get("date") or today
    if "by" not in old:
        rep.bump("rejection_by_modelo_padrao")
    if "date" not in old:
        rep.bump("rejection_date_hoje")
    if old.get("chapters"):
        new["chapters"] = [str(c) for c in old["chapters"]]
    elif old.get("scope"):
        chapters = parse_chapters(str(old["scope"]))
        if not chapters:
            rep.errors.append(f"{tag}: rejection.scope sem capítulos reconhecíveis")
            return
        new["chapters"] = chapters
        rep.bump("rejection_scope_em_chapters")
    else:
        new["chapters"] = list(default_chapters)
        rep.bump("rejection_chapters_do_escopo")
    if "scoring" in old:
        rep.bump("rejection_scoring_descartado")
    rel["rejection"] = new


def _replace_in_place_changes(
    out: dict[str, Any],
    ontology: Ontology,
    today: str,
    rep: MigrationReport,
) -> None:
    """Relação com id que não bate com a chave: rejeita a antiga e cria a nova."""
    log = out.get("revision_log") or []
    chapters = [str(c) for c in out["scope"]["chapters"]]
    for rel in out["relations"]:
        old_id = rel["id"]
        new_id = _derived_id(rel, ontology)
        if new_id == old_id:
            continue
        folded = [e for e in log if e.get("relation_id") == old_id and e.get("field") in _FOLDED]
        changed = [e["field"] for e in folded if e["field"] in IDENTITY_FIELDS]
        if not changed:
            rep.errors.append(
                f"relação {old_id}: id não bate com a chave ({new_id}) e o log não diz o que "
                "mudou; nada a reconstruir"
            )
            continue
        old = copy.deepcopy(rel)
        seen: set[str] = set()
        for e in folded:  # primeira ocorrência de cada campo = valor original
            if e["field"] in seen:
                continue
            seen.add(e["field"])
            if e["before"] is None:
                old.pop(e["field"], None)
            else:
                old[e["field"]] = e["before"]
        if _derived_id(old, ontology) != old_id:
            rep.errors.append(
                f"relação {old_id}: a versão reconstruída pelo log não reproduz o id antigo"
            )
            continue
        names = ", ".join(dict.fromkeys(changed))
        old["rejection"] = {
            "reason": f"{names} errado: substituída por {new_id}",
            "by": "modelo",
            "date": today,
            "chapters": chapters,
        }
        out.setdefault("rejected_relations", []).append(old)
        rel["id"] = new_id
        rep.replaced[old_id] = new_id
        rep.bump("relacao_substituida")


def _deduce_action(entry: dict[str, Any]) -> str:
    if entry.get("field") == "relations":
        if entry.get("after") == "rejected_relations":
            return "rejeitou"
        if entry.get("after") == "relations":
            return "restaurou"
    return "alterou"


def _migrate_log(out: dict[str, Any], today: str, rep: MigrationReport) -> None:
    by_id = {r["id"]: r for r in [*out["relations"], *out.get("rejected_relations", [])]}
    new_log: list[dict[str, Any]] = []
    emitted: set[str] = set()
    old_log = out.get("revision_log") or []
    for entry in old_log:
        e = dict(entry)
        rid = e.get("relation_id")
        if rid in rep.replaced:
            new_id = rep.replaced[rid]
            if e.get("field") in _FOLDED:
                if rid in emitted:
                    continue
                emitted.add(rid)
                folded = [x for x in old_log
                          if x.get("relation_id") == rid and x.get("field") in _FOLDED]  # fmt: skip
                ident = [x for x in folded if x["field"] in IDENTITY_FIELDS]
                reasons = "; ".join(dict.fromkeys(x["reason"] for x in folded if x.get("reason")))
                first = ident[0]
                new_log.append({
                    "date": e.get("date") or today, "actor": e.get("actor") or "modelo",
                    "action": "rejeitou", "relation_id": rid, "field": first["field"],
                    "before": first.get("before"), "after": first.get("after"),
                    "reason": by_id[rid]["rejection"]["reason"],
                })  # fmt: skip
                new_log.append({
                    "date": e.get("date") or today, "actor": e.get("actor") or "modelo",
                    "action": "criou", "relation_id": new_id, "field": None,
                    "before": None, "after": None,
                    "reason": reasons or f"substitui {rid}",
                })  # fmt: skip
                rep.bump("log_substituicao_rejeitou_criou")
                continue
            e["relation_id"] = new_id  # descreve a relação atual, que agora tem o id novo
            rep.bump("log_reapontado_para_id_novo")
        if not e.get("date"):
            e["date"] = today
        if not e.get("actor"):
            e["actor"] = "modelo"
            rep.bump("log_actor_modelo_padrao")
        if not e.get("action"):
            e["action"] = _deduce_action(e)
            rep.bump(f"log_action_deduzida_{e['action']}")
        m = _EV_INDEX.match(str(e.get("field") or ""))
        if m:
            rel = by_id.get(e["relation_id"])
            idx = int(m.group(1))
            evidence = (rel or {}).get("evidence") or []
            if idx >= len(evidence):
                rep.errors.append(f"revision_log: {e['relation_id']} sem evidence[{idx}]")
                continue
            eid = evidence_id(evidence[idx]["anchor"]["exact"])
            e["field"] = f"evidence[{eid}]" + e["field"][m.end():]
            rep.bump("log_evidencia_por_id")
        new_log.append(e)
    out["revision_log"] = new_log


def migrate_b02d(
    data: dict[str, Any], ontology: Ontology, today: dt.date
) -> tuple[dict[str, Any] | None, MigrationReport]:
    """Devolve (gabarito migrado, relatório); com qualquer erro, o gabarito é None.
    A saída ainda pode ter âncoras mínimas: o passo seguinte é o fill-offsets."""
    rep = MigrationReport()
    out = copy.deepcopy(data)
    day = today.isoformat()
    if not isinstance(out.get("relations"), list):
        rep.errors.append("gabarito sem lista 'relations'")
        return None, rep
    out.setdefault("rejected_relations", [])
    out.setdefault("revision_log", [])
    chapters = [str(c) for c in out["scope"]["chapters"]]
    for rel in [*out["relations"], *out["rejected_relations"]]:
        _clean_relation(rel, rep)
    for rel in out["rejected_relations"]:
        _migrate_rejection(rel, day, chapters, rep)
    _replace_in_place_changes(out, ontology, day, rep)
    _migrate_log(out, day, rep)
    return (out if rep.ok else None), rep
