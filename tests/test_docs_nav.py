"""Todo .md de docs/adr, docs/blocks e docs/plans está na navegação do site (zensical.toml).

Na imagem do CI, `docs/` fica fora pelo .dockerignore: o teste é pulado ali e vale no
`make check`, que monta docs/ e o zensical.toml no contêiner.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).parent.parent
DOCS = ROOT / "docs"
NAV_FILE = ROOT / "zensical.toml"
FOLDERS = ("adr", "blocks", "plans")

pytestmark = pytest.mark.skipif(
    not (DOCS / "adr").is_dir() or not NAV_FILE.is_file(),
    reason="docs/ ou zensical.toml ausentes (imagem do CI: docs/ fica fora pelo .dockerignore)",
)


def _paths(node: Any) -> list[str]:
    """Todos os caminhos da navegação, em qualquer nível de aninhamento."""
    if isinstance(node, str):
        return [node]
    if isinstance(node, list):
        return [p for item in node for p in _paths(item)]
    if isinstance(node, dict):
        return [p for value in node.values() for p in _paths(value)]
    return []


def nav_paths() -> list[str]:
    data = tomllib.loads(NAV_FILE.read_text(encoding="utf-8"))
    return _paths(data["project"]["nav"])


def test_every_adr_block_and_plan_is_in_the_navigation() -> None:
    nav = set(nav_paths())
    missing = [
        p.relative_to(DOCS).as_posix()
        for folder in FOLDERS
        for p in sorted((DOCS / folder).glob("*.md"))
        if p.relative_to(DOCS).as_posix() not in nav
    ]
    assert missing == [], f"fora da navegação do zensical.toml: {missing}"


def test_every_navigation_entry_exists() -> None:
    absent = [p for p in nav_paths() if not (DOCS / p).is_file()]
    assert absent == [], f"navegação aponta para arquivos inexistentes: {absent}"


def test_navigation_has_no_duplicates() -> None:
    paths = nav_paths()
    assert len(paths) == len(set(paths))


def test_paths_helper_walks_nested_sections() -> None:
    nav = [{"A": "a.md"}, {"B": ["b/1.md", {"C": ["b/c/2.md"]}]}]
    assert _paths(nav) == ["a.md", "b/1.md", "b/c/2.md"]
