"""Turns raw Home Assistant data into the compact format the folder is made from."""
from __future__ import annotations

import datetime as dt
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from .describe import Describer, Namer, is_part
from .i18n import Translator

# Not part of the house: phones, trackers, services that own devices
NOT_HOUSE = {"mobile_app", "bermuda", "ibeacon", "bluetooth", "hassio", "sun", "backup", "cloud",
             "systemmonitor", "music_assistant", "go2rtc", "hacs", "watchman"}
NOT_HOUSE_TYPES = {"helper", "system", "virtual", "entity"}
# These integrations create a device for everything in the network, even computers
NETWORK = {"unifi"}
IMPORTANT_LABELS = {"critical", "important", "security", "kritisch", "wichtig", "sicherheit"}
PRIVATE_LABELS = {"private", "privat"}
REMOTE_ADDONS = {"cloudflared": "Cloudflare Tunnel", "tailscale": "Tailscale", "wireguard": "WireGuard",
                 "zerotier": "ZeroTier", "nginxproxymanager": "Nginx Proxy Manager", "duckdns": "DuckDNS"}
AGENTS = {"google_drive": "Google Drive", "onedrive": "OneDrive", "cloudflare_r2": "Cloudflare R2",
          "cloud": "Home Assistant Cloud", "aws_s3": "Amazon S3", "azure_storage": "Azure Storage",
          "synology_dsm": "Synology", "webdav": "WebDAV", "backblaze_b2": "Backblaze B2", "dropbox": "Dropbox"}


@lru_cache
def integration_table() -> dict:
    return yaml.safe_load((Path(__file__).parent / "integrations.yaml").read_text(encoding="utf-8"))


def _pretty(domain: str) -> str:
    return domain.replace("_", " ").title()


def _date(value, tz) -> dt.datetime | None:
    try:
        d = dt.datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return d.replace(tzinfo=d.tzinfo or dt.timezone.utc).astimezone(tz)


def _timezone(name):
    try:
        return ZoneInfo(name)
    except (KeyError, ValueError, OSError, TypeError):
        return dt.timezone.utc


def offline_estimate(domain: str | None, iot_class: str | None) -> tuple[str, str]:
    """(state, hint). Unknown integrations are judged by what they say about themselves."""
    known = integration_table().get(domain)
    if known:
        return known["works"], known["hint"]
    if str(iot_class).startswith("cloud"):
        return "partly", "cloud_guess"
    if str(iot_class).startswith("local"):
        return "partly", "local_guess"
    return "unknown", ""


def _devices(raw, manifests, review, t) -> list[dict]:
    entries = {e["entry_id"]: e["domain"] for e in raw.get("config_entries") or []}
    kinds = defaultdict(set)
    for e in raw.get("entities") or []:
        if e.get("device_id"):
            kinds[e["device_id"]].add(e["entity_id"].split(".")[0])
    known = {d["id"]: d for d in raw.get("devices") or []}
    out = []
    for d in raw.get("devices") or []:
        if is_part(d, known):
            continue
        own = (d.get("primary_config_entry") or d.get("config_entry_id")
               or next(iter(d.get("config_entries") or []), None))
        domain = entries.get(own)
        m = manifests.get(domain, {})
        if d.get("disabled_by") or d.get("entry_type") == "service" or domain in NOT_HOUSE:
            continue
        if m.get("integration_type") in NOT_HOUSE_TYPES or kinds.get(d["id"]) == {"device_tracker"}:
            continue
        # a computer or phone in the network, not the access point or switch itself
        if domain in NETWORK and "device_tracker" in kinds[d["id"]] and "update" not in kinds[d["id"]]:
            continue
        # channels of one physical device, for example the relays of a Shelly
        if d.get("via_device_id") in known and not d.get("area_id") and m.get("integration_type") == "device":
            continue
        name = d.get("name_by_user") or d.get("name") or d.get("model") or t("device")
        name = re.sub(r"\s*\(?\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b\)?", "", name).strip()
        if not name or re.search(r"[0-9a-fA-F]{12,}", name):
            name = t("unnamed", x=d.get("model") or t("device"))
        state, hint = offline_estimate(domain, m.get("iot_class"))
        auto = t(f"offline.{state}") + (f": {t(f'hints.{hint}')}" if hint else "")
        fix = (review.get("offline") or {}).get(d["id"]) or {}
        if fix.get("state"):
            state = fix["state"]
        text = auto if not fix.get("state") else t(f"offline.{state}")
        if fix.get("note"):
            text = f"{t(f'offline.{state}')}: {fix['note']}"
        cls = str(m.get("iot_class"))
        where = "cloud" if cls.startswith("cloud") else "local" if cls.startswith("local") else ""
        label = m.get("name") or (_pretty(domain) if domain else "")
        parent = known.get(d.get("parent_device_id"))
        source = parent if parent and not (d.get("manufacturer") or d.get("model")) else d
        maker, model = source.get("manufacturer") or "", source.get("model") or ""
        if model.lower().startswith(maker.lower()):
            maker = ""
        out.append({"id": d["id"], "area_id": d.get("area_id"), "name": name,
                    "maker": f"{maker} {model}".strip(), "domain": domain or "",
                    "link": label + (f" ({t(f'link.{where}')})" if label and where else ""),
                    "works": state, "offline": text, "auto": auto})
    return out


def _dedupe(devices) -> list[dict]:
    """One physical device often appears through two integrations. Same name in the
    same integration means two devices, those both stay."""
    seen, out = {}, []
    for d in sorted(devices, key=lambda d: d["domain"] in ("unifi", "devolo_home_network", "fritz")):
        if seen.setdefault(d["name"].lower(), d["domain"]) == d["domain"]:
            out.append(d)
    return sorted(out, key=lambda d: d["name"].lower())


def _backup(raw, tz, t) -> dict:
    info = raw.get("backup") or {}
    dated = [(d, b) for b in info.get("backups") or [] if (d := _date(b.get("date"), tz))]
    last = max(dated, key=lambda x: x[0]) if dated else None
    fmt = t("date_format")
    places = set()
    for _, b in dated:
        for agent in b.get("agents") or {}:
            domain, _, name = agent.partition(".")
            if name == "local" and domain in ("backup", "hassio"):
                places.add(t("agents.local"))
            elif domain == "hassio":
                places.add(t("agents.network", x=t("quote", x=name)))
            else:
                places.add(AGENTS.get(domain, _pretty(domain)))
    nxt = _date(info.get("next_automatic_backup"), tz)
    agents = (last[1].get("agents") or {}).values() if last else []
    return {"count": len(dated), "last": last[0].strftime(fmt) if last else "",
            "last_iso": last[0].isoformat() if last else "",
            "next": nxt.strftime(fmt) if nxt else "", "locations": sorted(places),
            "encrypted": any(a.get("protected") for a in agents),
            "size_gb": round(max((a.get("size") or 0 for a in agents), default=0) / 1e9, 1)}


def build_snapshot(raw: dict, answers: dict, t: Translator, now: dt.datetime | None = None,
                   for_review: bool = False) -> dict:
    """for_review keeps hidden items, so that they can be shown again."""
    review = answers.get("review") or {}
    settings = answers.get("settings") or {}
    hidden = {k: set() if for_review else set(review.get(f"hidden_{k}") or [])
              for k in ("areas", "devices", "automations")}
    config = raw.get("config") or {}
    tz = _timezone(config.get("time_zone"))
    now = now or dt.datetime.now(tz)
    manifests = {m["domain"]: m for m in raw.get("manifests") or []}
    namer = Namer(raw, t, hidden["devices"], hidden["areas"])
    describer = Describer(namer, t)

    areas = {a["area_id"]: a for a in raw.get("areas") or []}
    by_area = defaultdict(list)
    for d in _devices(raw, manifests, review, t):
        if d["area_id"] not in hidden["areas"]:
            by_area[d["area_id"] if d["area_id"] in areas else None].append(d)
    # hide after removing duplicates, otherwise the twin of a hidden device would show up
    by_area = {k: [d for d in _dedupe(v) if d["id"] not in hidden["devices"]] for k, v in by_area.items()}

    floors = sorted(raw.get("floors") or [], key=lambda f: (-(f.get("level") or 0), f["name"]))
    groups, placed = [], set()
    for f in [*floors, None]:
        rooms = [{"id": a["area_id"], "name": a["name"], "devices": by_area.get(a["area_id"], [])}
                 for a in sorted(areas.values(), key=lambda a: a["name"].lower())
                 if a["area_id"] not in hidden["areas"] and a["area_id"] not in placed
                 and (f is None or a.get("floor_id") == f["floor_id"])]
        placed |= {r["id"] for r in rooms}
        if rooms:
            # without any floors a heading "Other rooms" would be odd
            groups.append({"name": f["name"] if f else t("other_rooms") if groups else "", "areas": rooms})
    if by_area.get(None):
        groups.append({"name": t("no_area"), "areas": [{"id": "", "name": "", "devices": by_area[None]}]})

    labels = {x["label_id"]: x["name"].lower() for x in raw.get("labels") or []}
    words = [w.lower() for w in settings.get("exclude_words") or [] if w.strip()]
    warnings, automations = [], []
    for a in raw.get("automations") or []:
        cfg = a.get("config") if isinstance(a.get("config"), dict) else {}
        name = str(cfg.get("alias") or a.get("name") or a["entity_id"])
        mine = {x for l in a.get("labels") or [] for x in (l.lower(), labels.get(l, ""))}
        if mine & PRIVATE_LABELS or any(w in name.lower() for w in words):
            continue
        if a["entity_id"] in hidden["automations"] or (a.get("area_id") and a["area_id"] in hidden["areas"]):
            continue
        namer.missing = False
        text = describer.automation(a.get("config"))
        name = re.sub(r"^[^\w„“\"(]+\s*", "", name) or name
        if namer.missing:
            warnings.append(t("warnings.missing_device", x=t("quote", x=name)))
        important = (review.get("important") or {}).get(a["entity_id"])
        automations.append({"id": a["entity_id"], "ref": a["entity_id"], "name": name,
                            "area": areas.get(a.get("area_id"), {}).get("name", ""),
                            "enabled": a.get("state", "on") != "off",
                            "labelled": bool(mine & IMPORTANT_LABELS),
                            "important": bool(mine & IMPORTANT_LABELS) if important is None else important,
                            **text})
    automations.sort(key=lambda x: (x["area"].lower(), x["name"].lower()))

    entries = raw.get("config_entries") or []
    title = lambda d: manifests.get(d, {}).get("name") or _pretty(d)  # noqa: E731
    counted = Counter(title(e["domain"]) for e in entries if e["domain"] not in NOT_HOUSE and
                      manifests.get(e["domain"], {}).get("integration_type") not in NOT_HOUSE_TYPES)
    broken = sorted({title(e["domain"]) for e in entries
                     if e.get("state") in ("setup_error", "setup_retry", "migration_error", "failed_unload")
                     and not e.get("disabled_by")})
    addons = sorted(({"name": x["name"], "version": x.get("version") or "", "running": x.get("state") == "started",
                      "outdated": bool(x.get("update_available"))} for x in raw.get("addons") or []),
                    key=lambda x: x["name"].lower())
    remote = sorted({label for x in raw.get("addons") or [] for key, label in REMOTE_ADDONS.items()
                     if key in x.get("slug", "").lower()})
    if any(e["domain"] == "cloud" for e in entries):
        remote.append(t("remote.cloud"))

    backup = _backup(raw, tz, t)
    if raw.get("missing"):
        warnings.insert(0, t("warnings.incomplete", x=", ".join(raw["missing"])))
    if "backup" not in (raw.get("missing") or []):
        if not backup["count"]:
            warnings.append(t("warnings.no_backup"))
        else:
            if len(backup["locations"]) < 2:
                warnings.append(t("warnings.few_backups"))
            if (now - dt.datetime.fromisoformat(backup["last_iso"])).days > 30:
                warnings.append(t("warnings.old_backup"))
    if broken:
        warnings.append(t("warnings.broken", x=", ".join(broken)))
    if any(x["outdated"] for x in addons):
        warnings.append(t("warnings.updates", x=", ".join(x["name"] for x in addons if x["outdated"])))
    if by_area.get(None):
        warnings.append(t("warnings.no_area", n=len(by_area[None])))

    return {
        "generated": now.strftime(t("date_format")),
        "ha": {"version": config.get("version") or "?", "time_zone": config.get("time_zone") or "?"},
        "counts": {"areas": len(areas) - len(hidden["areas"] & set(areas)),
                   "devices": sum(len(v) for v in by_area.values()), "automations": len(automations)},
        "floors": groups, "automations": automations, "integrations": counted.most_common(),
        "addons": addons, "backup": backup, "remote": remote, "warnings": warnings,
    }
