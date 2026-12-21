"""The questionnaire: structure, checks and suggestions."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

from .i18n import Translator, available

# section: (kind, {field: type}, fields that must be filled in)
SCHEMA: dict[str, tuple[str, dict, tuple]] = {
    "house": ("fields", {"name": "text", "summary": "long", "storage": "text", "renew": "text"},
              ("name", "summary")),
    "contacts": ("rows", {"role": "text", "name": "text", "phone": "text", "purpose": "text", "sale": "check"},
                 ("name", "phone")),
    "emergency_steps": ("lines", {}, ()),
    "locations": ("rows", {"what": "text", "where": "text"}, ("where",)),
    "outages": ("rows", {"case": "text", "effects": "long", "steps": "lines"}, ("steps",)),
    "controls": ("rows", {"where": "text", "what": "text", "offline": "offline"}, ()),
    "access": ("rows", {"what": "text", "where": "text"}, ("where",)),
    "server": ("rows", {"what": "text", "value": "text"}, ()),
    "teardown_general": ("lines", {}, ()),
    "teardown_sale": ("lines", {}, ()),
    "subscriptions": ("rows", {"service": "text", "purpose": "text", "term": "text", "cancel": "text"}, ()),
    "settings": ("fields", {"language": "language", "extra_names": "lines", "exclude_words": "lines"}, ()),
}
REVIEW = {"hidden_areas": list, "hidden_devices": list, "hidden_automations": list,
          "important": dict, "offline": dict}
OFFLINE = ("yes", "partly", "no")
MUST_HAVE_LINES = ("emergency_steps", "teardown_general")


class AnswersError(ValueError):
    pass


def _lines(value) -> list[str]:
    value = value.splitlines() if isinstance(value, str) else value or []
    if not isinstance(value, list):
        raise AnswersError("expected a list")
    return [str(x).strip() for x in value if x is not None and str(x).strip()]


def _value(kind, value):
    if kind == "lines":
        return _lines(value)
    if kind == "check":
        return value is True or str(value).lower() in ("on", "true", "yes", "1")
    if kind == "offline":           # YAML reads yes and no as true and false
        value = {True: "yes", False: "no"}.get(value, value) if isinstance(value, bool) else value
        return value if value in OFFLINE else ""
    if kind == "language":
        return value if value in available() else "auto"
    if isinstance(value, (dict, list)):
        raise AnswersError("expected text")
    return "" if value is None else str(value).strip()


def normalize(data) -> dict:
    """Checks structure and drops empty rows. Sections that are absent stay absent."""
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise AnswersError("The questionnaire must consist of named sections.")
    unknown = set(data) - set(SCHEMA) - {"review"}
    if unknown:
        raise AnswersError(f"Unknown sections: {', '.join(sorted(map(str, unknown)))}. "
                           "See examples/answers.example.yaml.")
    out = {}
    for section, (kind, fields, _) in SCHEMA.items():
        if section not in data:
            continue
        value = data[section]
        try:
            if kind == "lines":
                out[section] = _lines(value)
                continue
            rows = [value or {}] if kind == "fields" else value or []
            if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
                raise AnswersError("wrong structure")
            clean = [{f: _value(k, r.get(f)) for f, k in fields.items()} for r in rows]
        except AnswersError as e:
            raise AnswersError(f"{section}: {e}") from None
        out[section] = clean[0] if kind == "fields" else [r for r in clean if any(r.values())]
    review = data.get("review") or {}
    if review:
        out["review"] = {k: review[k] for k, typ in REVIEW.items() if isinstance(review.get(k), typ)}
    return out


def suggestions(raw: dict | None, t: Translator) -> dict:
    """Prompts for a new questionnaire. Never invents facts: only what to think about,
    plus names Home Assistant really knows."""
    s = lambda k: t(f"suggest.{k}")  # noqa: E731
    raw = raw or {}
    out = {
        "house": {"name": (raw.get("config") or {}).get("location_name") or ""},
        "contacts": [{"role": s(k)} for k in ("contact_tech", "contact_electric", "contact_provider")],
        "locations": [{"what": s(k)} for k in ("loc_server", "loc_router", "loc_fuse", "loc_water")],
        "outages": [{"case": s(k)} for k in ("case_power", "case_internet", "case_server")],
        "access": [{"what": s(k)} for k in ("acc_ha", "acc_backup", "acc_wifi", "acc_pwm")],
        "server": [{"what": s("srv_type")}],
        "subscriptions": [],
    }
    if any(e["domain"] == "cloud" for e in raw.get("config_entries") or []):
        out["subscriptions"].append({"service": "Home Assistant Cloud (Nabu Casa)",
                                     "purpose": s("sub_cloud_purpose")})
    from .snapshot import AGENTS
    agents = {a.split(".")[0] for b in (raw.get("backup") or {}).get("backups") or [] for a in b.get("agents") or {}}
    for a in sorted(agents & {"google_drive", "onedrive", "cloudflare_r2", "aws_s3", "azure_storage",
                              "backblaze_b2", "dropbox"}):
        out["subscriptions"].append({"service": AGENTS[a], "purpose": s("sub_storage_purpose")})
    return normalize(out)


def complete(answers: dict, raw: dict | None, t: Translator) -> dict:
    """Fills sections nobody has saved yet with suggestions."""
    empty = normalize({k: None for k in SCHEMA})
    return {**empty, **suggestions(raw, t), **answers}


def open_items(answers: dict) -> int:
    n = 0
    for section, (kind, _, required) in SCHEMA.items():
        value = answers.get(section)
        if kind == "lines":
            n += section in MUST_HAVE_LINES and not value
        elif required:
            rows = [value or {}] if kind == "fields" else value or [{}]
            n += sum(not r.get(f) for r in rows for f in required)
    return n


def load(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return normalize(yaml.safe_load(path.read_text(encoding="utf-8")))
    except yaml.YAMLError as e:
        raise AnswersError(f"{path.name} is not valid YAML: {e}") from None


def save(path: Path, answers: dict) -> None:
    """Writes to a second file first, so a power cut cannot destroy the answers."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(yaml.safe_dump(normalize(answers), allow_unicode=True, sort_keys=False), encoding="utf-8")
    os.replace(tmp, path)
