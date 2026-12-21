"""Translations. One YAML file per language in locales/, English is the fallback."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

LOCALES = Path(__file__).parent / "locales"
FALLBACK = "en"


def available() -> dict[str, str]:
    return {p.stem: _load(p.stem)["language_name"] for p in sorted(LOCALES.glob("*.yaml"))}


@lru_cache
def _load(lang: str) -> dict:
    return yaml.safe_load((LOCALES / f"{lang}.yaml").read_text(encoding="utf-8"))


def pick_language(*wanted) -> str:
    """First supported language: ("auto", "de-CH") gives "de"."""
    known = {p.stem for p in LOCALES.glob("*.yaml")}
    for w in wanted:
        short = str(w or "").replace("_", "-").split("-")[0].lower()
        if short in known:
            return short
    return FALLBACK


class Translator:
    def __init__(self, lang: str = FALLBACK):
        self.lang = pick_language(lang)

    @staticmethod
    def _find(tree, key):
        """Keys may contain dots themselves, such as "house.name" next to "house"."""
        while isinstance(tree, dict):
            if key in tree:
                return tree[key]
            head, _, key = key.partition(".")
            if head not in tree or not key:
                return None
            tree = tree[head]
        return None

    def __call__(self, key: str, **values):
        found = self._find(_load(self.lang), key)
        if found is None:
            found = self._find(_load(FALLBACK), key)
        if found is None:
            return key
        return found.format(**values) if values and isinstance(found, str) else found

    def has(self, key: str) -> bool:
        return self._find(_load(FALLBACK), key) is not None
