"""Builds the finished folder (HTML, PDF) for one audience."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from . import answers as qa
from .i18n import Translator, pick_language
from .scrub import Scrubber, people_from_states
from .snapshot import build_snapshot

HERE = Path(__file__).parent
ROLES = {
    "emergency": ["glance", "outage", "rooms", "automations", "manual", "access", "infra", "shutdown",
                  "subscriptions"],
    "sitter": ["glance", "outage", "automations", "manual", "rooms"],
    "sale": ["glance", "rooms", "manual", "shutdown", "subscriptions"],
    "technical": ["glance", "warnings", "infra", "rooms", "automations", "outage", "access", "shutdown",
                  "subscriptions"],
}


@lru_cache
def environment() -> Environment:
    return Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True, trim_blocks=True,
                       lstrip_blocks=True, undefined=StrictUndefined)


def language(raw: dict, answers: dict) -> str:
    return pick_language((answers.get("settings") or {}).get("language"), (raw.get("config") or {}).get("language"))


def build(raw: dict, answers: dict, role: str, now=None) -> dict:
    """Returns {"html", "snapshot", "filtered", "lang"}. Everything passes the filter."""
    if role not in ROLES:
        raise ValueError(f"unknown role {role}")
    t = Translator(language(raw, answers))
    sale = role == "sale"
    full = qa.complete(answers, raw, t)
    people = people_from_states(raw.get("states")) + full["settings"]["extra_names"]
    labels = {k: t(f"scrub.{k}") for k in ("removed", "address", "resident", "residents")}

    snap = Scrubber(people, anonymous=sale, labels=labels).tree(
        build_snapshot(raw, full, t, now), skip=("id", "generated"))
    # People typed these themselves: names and addresses are intended, secrets are not.
    typed = Scrubber(people, anonymous=sale, replace_people=sale, network=sale, labels=labels)
    contacts = Scrubber(people, anonymous=sale, replace_people=sale, network=False, labels=labels)
    texts = {k: v for k, v in full.items() if k not in ("settings", "review", "contacts")}
    if sale:    # buyers must not find private contacts in other answers either
        for c in full["contacts"]:
            if not c["sale"] and len(c["name"]) > 2:
                typed.names.insert(0, (re.compile(re.escape(c["name"])), labels["removed"]))
    a = typed.tree(texts, skip=("offline",))
    a["contacts"] = contacts.tree([c for c in full["contacts"] if c["sale"] or not sale])

    n = qa.open_items(full)
    if n:
        snap["warnings"].append(t("warnings.answers", n=n))
    html = environment().get_template("folder.html").render(
        s=snap, a=a, role=role, chapters=ROLES[role], t=t)
    return {"html": html, "snapshot": snap, "filtered": typed.hits + contacts.hits, "lang": t.lang}


def write_pdf(html: str, path: Path) -> None:
    from weasyprint import HTML

    def no_fetch(url, *_, **__):
        raise ValueError("The folder does not load anything from outside")

    HTML(string=html, url_fetcher=no_fetch).write_pdf(path)
