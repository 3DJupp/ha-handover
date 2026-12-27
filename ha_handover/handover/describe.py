"""Describes automations in plain words, by rule, without any outside service."""
from __future__ import annotations

import logging
import re

from .i18n import Translator

LOG = logging.getLogger(__name__)
TEMPLATE = re.compile(r"\{\{|\{%")
ID = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")


def as_list(value) -> list:
    if value is None:
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def is_template(value) -> bool:
    return isinstance(value, str) and bool(TEMPLATE.search(value))


def is_part(device: dict, devices: dict) -> bool:
    """True for a channel, a phase or a rule that Home Assistant stores as a child of
    another device. A child in a room of its own counts as a device."""
    parent = devices.get(device.get("parent_device_id"))
    return bool(parent) and device.get("area_id") in (None, parent.get("area_id"))


class Namer:
    """Turns entity, device and area ids into the names people know."""

    def __init__(self, raw: dict, t: Translator, hidden_devices=(), hidden_areas=()):
        self.t = t
        self.hidden_areas = set(hidden_areas)
        self.hidden_devices = {d["id"] for d in raw.get("devices") or []
                               if d["id"] in hidden_devices or d.get("area_id") in self.hidden_areas}
        # parts are not on the review page, so they follow their parent
        by_id = {d["id"]: d for d in raw.get("devices") or []}
        self.hidden_devices |= {d["id"] for d in by_id.values()
                                if d.get("parent_device_id") in self.hidden_devices and is_part(d, by_id)}
        self.hidden_entities = {e["entity_id"] for e in raw.get("entities") or []
                                if e.get("device_id") in self.hidden_devices or e.get("area_id") in self.hidden_areas}
        self.names = {s["entity_id"]: (s.get("attributes") or {}).get("friendly_name")
                      for s in raw.get("states") or []}
        self.registry = {e["id"]: e["entity_id"] for e in raw.get("entities") or [] if e.get("id")}
        self.devices = {d["id"]: d.get("name_by_user") or d.get("name") for d in raw.get("devices") or []}
        self.areas = {a["area_id"]: a["name"] for a in raw.get("areas") or []}
        self.labels = {x["label_id"]: x["name"] for x in raw.get("labels") or []}
        self.missing = False

    def quote(self, text) -> str:
        return self.t("quote", x=text)

    def _join(self, items: list[str]) -> str:
        items = list(dict.fromkeys(items))
        if len(items) > 4:
            return self.t("and_more", x=", ".join(items[:3]), n=len(items) - 3)
        return ", ".join(items)

    def entity(self, value) -> str:
        if isinstance(value, str) and "," in value and not is_template(value):
            value = [v.strip() for v in value.split(",")]
        out = []
        for eid in as_list(value):
            if is_template(eid):
                out.append(self.t("target.computed"))
                continue
            eid = self.registry.get(eid, eid)
            if eid in self.hidden_entities:
                out.append(self.t("target.hidden"))
                continue
            out.append(self.quote(self.names.get(eid) or str(eid).split(".", 1)[-1].replace("_", " ")))
        return self._join(out) or self.t("target.none")

    def device(self, value) -> str:
        out = []
        for did in as_list(value):
            if is_template(did):
                out.append(self.t("target.computed"))
            elif did in self.hidden_devices:
                out.append(self.t("target.hidden"))
            elif did in self.devices:
                out.append(self.quote(self.devices[did] or self.t("device")))
            else:
                self.missing = True
                out.append(self.t("target.unknown_device"))
        return self._join(out) or self.t("target.none")

    def target(self, step: dict) -> str:
        tgt = step.get("target") if isinstance(step.get("target"), dict) else {}
        data = step.get("data") if isinstance(step.get("data"), dict) else {}
        merged = {**{k: v for k, v in step.items() if k in ("entity_id", "device_id")}, **data, **tgt}
        if is_template(step.get("target")):
            return self.t("target.computed")
        out = []
        if merged.get("entity_id"):
            out.append(self.entity(merged["entity_id"]))
        if merged.get("device_id"):
            out.append(self.device(merged["device_id"]))
        for a in as_list(merged.get("area_id")):
            out.append(self.t("target.computed") if is_template(a)
                       else self.t("target.hidden") if a in self.hidden_areas
                       else self.t("target.area", x=self.quote(self.areas.get(a, a))))
        for x in as_list(merged.get("label_id")):
            out.append(self.t("target.label", x=self.quote(self.labels.get(x, x))))
        return ", ".join(out) or self.t("target.none")


class Describer:
    def __init__(self, namer: Namer, t: Translator):
        self.n, self.t = namer, t

    # helpers ---------------------------------------------------------------

    def duration(self, d) -> str:
        """Accepts 30, "00:05:00" and {"minutes": 5}. Templates give a vague answer."""
        try:
            if isinstance(d, dict):
                secs = (float(d.get("days") or 0) * 86400 + float(d.get("hours") or 0) * 3600
                        + float(d.get("minutes") or 0) * 60 + float(d.get("seconds") or 0)
                        + float(d.get("milliseconds") or 0) / 1000)
            elif isinstance(d, str) and ":" in d:
                parts = [float(x) for x in d.lstrip("+-").split(":")]
                secs = sum(x * f for x, f in zip(parts, (3600, 60, 1)))
            else:
                secs = abs(float(d))
        except (TypeError, ValueError):
            return self.t("dur.some")
        secs = round(abs(secs))
        out = [self.t(f"dur.{k}", n=n) for k, n in
               (("h", secs // 3600), ("m", secs % 3600 // 60), ("s", secs % 60)) if n]
        return " ".join(out) or self.t("dur.s", n=0)

    def days(self, value) -> str:
        return ", ".join(self.t(f"days.{d}") for d in as_list(value))

    def clock(self, value) -> str:
        if isinstance(value, int):          # YAML reads 06:30:00 as a number of seconds
            value = f"{value // 3600:02d}:{value % 3600 // 60:02d}"
        value = str(value)
        return self.n.entity(value) if ID.match(value) else value[:5]

    def state(self, value) -> str:
        out = []
        for v in as_list(value):
            v = {True: "on", False: "off"}.get(v, v) if isinstance(v, bool) else v
            key = f"states.{str(v).lower()}"
            if is_template(v):
                out.append(self.t("target.computed"))
            else:
                out.append(self.t(key) if self.t.has(key) else self.n.quote(v))
        return ", ".join(out)

    def _for(self, text, step) -> str:
        return self.t("trigger.for", x=text, d=self.duration(step["for"])) if step.get("for") else text

    # triggers --------------------------------------------------------------

    def trigger(self, x: dict) -> list[str]:
        t = self.t
        if x.get("enabled") is False:
            return []
        if "triggers" in x and not x.get("trigger"):
            return [y for s in as_list(x["triggers"]) for y in self.trigger(s)]
        kind = x.get("trigger") or x.get("platform")
        if kind == "time":
            out = []
            for at in as_list(x.get("at")):
                if isinstance(at, dict):
                    text = t("trigger.time_from", x=self.n.entity(at.get("entity_id")))
                elif is_template(at):
                    text = t("trigger.computed_time")
                elif isinstance(at, str) and ID.match(at):
                    text = t("trigger.time_from", x=self.n.entity(at))
                else:
                    text = t("trigger.time", at=self.clock(at))
                out.append(t("trigger.days", x=text, days=self.days(x["weekday"])) if x.get("weekday") else text)
            return out
        if kind == "sun":
            ev = "sunset" if x.get("event") == "sunset" else "sunrise"
            off = x.get("offset")
            if off in (None, "", 0, "0", "00:00:00", "00:00"):
                return [t(f"trigger.{ev}")]
            before = str(off).startswith("-") or (isinstance(off, dict)
                                                  and any(float(v or 0) < 0 for v in off.values()))
            return [t("trigger.offset_before" if before else "trigger.offset_after",
                      d=self.duration(off), x=t(f"trigger.{ev}_noun"))]
        if kind == "state":
            who = self.n.entity(x.get("entity_id"))
            text = (t("trigger.state_to", x=who, to=self.state(x["to"])) if x.get("to") is not None
                    else t("trigger.state", x=who))
            return [self._for(text, x)]
        if kind == "numeric_state":
            who, a, b = self.n.entity(x.get("entity_id")), x.get("above"), x.get("below")
            a, b = (self.n.entity(v) if isinstance(v, str) and ID.match(v) else v for v in (a, b))
            key = ("between" if a is not None and b is not None else "above" if a is not None
                   else "below" if b is not None else "numeric")
            return [self._for(t(f"trigger.{key}", x=who, a=a, b=b), x)]
        if kind == "zone":
            key = "leave" if x.get("event") == "leave" else "enter"
            return [t(f"trigger.{key}", who=self.n.entity(x.get("entity_id")), x=self.n.entity(x.get("zone")))]
        if kind == "device":
            return [t("trigger.device", x=self.n.device(x.get("device_id")))]
        if kind == "calendar":
            return [t("trigger.calendar", x=self.n.entity(x.get("entity_id")))]
        if kind == "homeassistant":
            return [t("trigger.stop" if x.get("event") == "shutdown" else "trigger.start")]
        simple = {"tag": "tag", "time_pattern": "pattern", "event": "event", "template": "template",
                  "mqtt": "mqtt", "webhook": "webhook", "conversation": "conversation",
                  "persistent_notification": "notification"}
        if kind in simple:
            return [t(f"trigger.{simple[kind]}")]
        return [t("trigger.other", x=kind or "?")]

    # conditions ------------------------------------------------------------

    def condition(self, c) -> str | None:
        t = self.t
        if isinstance(c, str):
            return t("condition.template")
        if not isinstance(c, dict) or c.get("enabled") is False:
            return None
        if c.get("alias"):
            return c["alias"]
        kind = c.get("condition")
        if kind is None and any(k in c for k in ("and", "or", "not")):
            kind = "or"
        if kind == "trigger":
            return None
        if kind == "state":
            return t("condition.state", x=self.n.entity(c.get("entity_id")), s=self.state(c.get("state")))
        if kind == "time":
            out = [t(f"condition.{k}", t=self.clock(c[k])) for k in ("after", "before") if c.get(k) is not None]
            if c.get("weekday"):
                out.append(t("condition.on_days", days=self.days(c["weekday"])))
            return ", ".join(out) or None
        if kind == "sun":
            return ", ".join(t(f"condition.{k}", t=t(f"trigger.{c[k]}_noun"))
                             for k in ("after", "before") if c.get(k)) or None
        if kind == "numeric_state":
            return t("condition.numeric", x=self.n.entity(c.get("entity_id")))
        if kind == "zone":
            return t("condition.zone", x=self.n.entity(c.get("entity_id")), z=self.n.entity(c.get("zone")))
        if kind == "device":
            return t("condition.device", x=self.n.device(c.get("device_id")))
        return t("condition.template" if kind == "template" else "condition.group")

    # actions ---------------------------------------------------------------

    def _steps(self, steps, depth) -> list[str]:
        return [y for s in as_list(steps) for y in self.action(s, depth + 1)]

    def action(self, a, depth: int = 0) -> list[str]:
        t = self.t
        if not isinstance(a, dict) or a.get("enabled") is False or depth > 4:
            return []
        nested = [k for k in ("if", "choose", "parallel", "repeat", "sequence") if k in a]
        if nested and a.get("alias"):
            return [a["alias"]]
        if "choose" in a:
            named = [o["alias"] for o in as_list(a["choose"]) if isinstance(o, dict) and o.get("alias")]
            return named or [t("action.choose")]
        if "if" in a:
            return self._steps(a.get("then"), depth)
        if "parallel" in a:
            return self._steps(a["parallel"], depth)
        if "repeat" in a:
            inner = self._steps((a["repeat"] or {}).get("sequence"), depth)
            return [t("action.repeat", x=", ".join(inner))] if inner else []
        if "sequence" in a:
            return self._steps(a["sequence"], depth)
        if "delay" in a:
            return [t("action.wait", d=self.duration(a["delay"]))]
        if "wait_for_trigger" in a or "wait_template" in a:
            return [t("action.wait_event")]
        if a.get("scene"):
            return [t("action.scene", x=self.n.entity(a["scene"]))]
        act = a.get("action") or a.get("service") or ""
        if not act and a.get("device_id") and a.get("type"):
            act = f"{a.get('domain', '')}.{a['type']}"
        if not act:
            return []
        if is_template(act):
            return [t("action.choose")]
        return [self._service(act, a)]

    def _service(self, act: str, a: dict) -> str:
        t = self.t
        domain, _, verb = act.partition(".")
        if domain == "notify":
            return t("action.notify")
        if domain == "persistent_notification":
            return t("action.persistent")
        if domain == "tts" or act == "assist_satellite.announce":
            return t("action.tts")
        if domain == "script":
            name = self.n.target(a) if verb in ("turn_on", "toggle") else self.n.entity(act)
            return t("action.script", x=name)
        who = self.n.target(a)
        if domain == "scene":
            return t("action.scene", x=who)
        if domain == "climate" or domain == "water_heater":
            return t("action.climate", x=who)
        if domain == "vacuum":
            return t("action.vacuum", x=who)
        if domain == "alarm_control_panel":
            return t("action.alarm", x=who)
        key = {"turn_on": "on", "turn_off": "off", "toggle": "toggle", "lock": "lock", "unlock": "unlock",
               "open": "open", "close": "close", "open_cover": "open", "close_cover": "close",
               "open_valve": "open", "close_valve": "close", "set_cover_position": "position",
               "stop_cover": "stop", "press": "press", "play_media": "media", "media_play": "media"}.get(verb)
        if not key and domain in ("input_boolean", "input_number", "input_select", "input_text",
                                  "input_datetime", "number", "select", "counter", "timer"):
            key = "set"
        return t(f"action.{key}", x=who) if key else t("action.other", x=act)

    # whole automation ------------------------------------------------------

    def automation(self, cfg) -> dict:
        """Never raises: one odd automation must not stop the folder."""
        try:
            return self._automation(cfg)
        except Exception:  # noqa: BLE001
            LOG.warning("Could not describe an automation", exc_info=True)
            return {"summary": self.t("automation.unreadable"), "when": [], "only_if": [], "does": []}

    def _automation(self, cfg) -> dict:
        if not isinstance(cfg, dict):
            return {"summary": self.t("automation.unreadable"), "when": [], "only_if": [], "does": []}
        text = plain_description(cfg.get("description"))
        if "use_blueprint" in cfg:
            path = str((cfg["use_blueprint"] or {}).get("path", ""))
            name = re.sub(r"\.ya?ml$", "", path.split("/")[-1]).replace("_", " ").replace("-", " ")
            return {"summary": text or self.t("automation.blueprint", x=name),
                    "when": [self.t("automation.blueprint_when")], "only_if": [],
                    "does": [self.t("automation.blueprint_does", x=name)]}
        when = [y for x in as_list(cfg.get("triggers", cfg.get("trigger"))) for y in self.trigger(x)]
        only = [y for x in as_list(cfg.get("conditions", cfg.get("condition"))) if (y := self.condition(x))]
        does = self._steps(cfg.get("actions", cfg.get("action")), -1)
        when, only, does = (list(dict.fromkeys(x)) for x in (when, only, does))
        if not text:
            first = when[0] if when else self.t("automation.manual")
            if len(when) > 1:
                first = self.t("automation.more", x=first)
            text = self.t("automation.sentence", when=first, does=does[0]) if does else first
            text = (text[0].upper() + text[1:]).rstrip(".") + "."
        return {"summary": text, "when": when, "only_if": only, "does": does}


def plain_description(desc) -> str:
    """First ordinary paragraph of a description that may contain Markdown."""
    for para in re.split(r"\n\s*\n", str(desc or "")):
        p = " ".join(x for x in para.splitlines() if not x.strip().startswith("#")).strip()
        if not p or p.startswith(("-", "* ", "|", "`")) or set(p) <= set("-_= "):
            continue
        p = re.sub(r"\s+", " ", re.sub(r"\*+|`+|(?<!\w)_+|_+(?!\w)", "", p))
        if len(p) <= 400:
            return p
        return p[:400].rsplit(" ", 1)[0] + " …"
    return ""
