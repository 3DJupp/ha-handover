"""Removes secrets and replaces residents' names. Runs on every output."""
from __future__ import annotations

import re

WORDS = (r"password|passwort|passwd|passphrase|passcode|kennwort|pwd|token|secret|credentials?"
         r"|api[ _-]?key|access[ _-]?key|private[ _-]?key|schlüsselcode")

SECRETS = [
    # JWT, for example Home Assistant long-lived tokens
    re.compile(r"eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}"),
    # user:password@ in addresses
    re.compile(r"(?<=://)[^/\s@]+:[^/\s@]+(?=@)"),
    # Home Assistant backup emergency key and similar grouped keys
    re.compile(r"\b(?:[A-Z0-9]{4}-){4,}[A-Z0-9]{4}\b"),
    # long keys: letters and digits mixed
    re.compile(r"(?<![A-Za-z0-9])(?=[A-Za-z+/=-]*\d)(?=[\d+/=-]*[A-Za-z])[A-Za-z0-9+/=]{32,}"),
]
# Here the label in front is kept. "password: ..." removes the rest of the line,
# because a passphrase may contain spaces.
LABELLED = re.compile(rf"(?i)((?:{WORDS})[\"'”“]?\s*[:=])\s*(?!\[)\S.*")
SENTENCE = re.compile(rf"(?i)((?:{WORDS})\s+(?:is|ist|lautet|war|was)\s*:?\s+)(?=\S*[\d!$%&#*])\S+")
BARE = re.compile(rf"(?i)((?:{WORDS})\s+)(?=[^\s,.;]*\d)[^\s,;]+")
CODE = re.compile(r"(?i)((?<![a-z])(?:pin|puk|code|türcode|alarmcode)s?(?:\s+(?:is|ist|lautet))?\s*[:=#]?\s*)\d[\d -]{2,}\d")
PAIRING = re.compile(r"(?<![\d-])(?:\d{4}-\d{3}-\d{4}|\d{3}-\d{2}-\d{3})(?![\d-])")

MAC = re.compile(r"\(?\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b\)?")
MAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]*\w")
IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


class Scrubber:
    """Callable filter for text.

    people:         names of residents
    anonymous:      one shared label instead of numbered pseudonyms (sale)
    replace_people: False keeps names, for text the user typed on purpose
    network:        also remove IP, MAC and e-mail addresses
    labels:         translated replacement texts
    """

    def __init__(self, people=(), anonymous=False, replace_people=True, network=True, labels=None):
        self.labels = {"removed": "[removed]", "address": "[address]",
                       "resident": "Resident {n}", "residents": "the residents", **(labels or {})}
        self.network = network
        self.hits = 0
        self.names: list[tuple[re.Pattern, str]] = []
        if not replace_people:
            return
        pairs: dict[str, str] = {}
        for i, full in enumerate(people, start=1):
            label = self.labels["residents"] if anonymous else self.labels["resident"].format(n=i)
            full = str(full).strip()
            parts = [p for p in re.split(r"[\s_]+", full) if p]
            # "van", "der", "de" are not names: they would be replaced in every sentence
            words = parts if len(parts) == 1 else [p for p in parts if len(p) > 2 and p[0].isupper()]
            for name in [full, *words]:
                if len(name) > 1:
                    pairs.setdefault(name, label)
        for name in sorted(pairs, key=len, reverse=True):
            self.names.append((self._name_pattern(name), pairs[name]))

    @staticmethod
    def _name_pattern(name: str) -> re.Pattern:
        """Finds "DeskAnna", "anna_phone" and "Annas", but not "Tim" in "Timer"."""
        low = r"[a-zà-öø-ÿß]"
        up = r"[A-ZÀ-ÖØ-Þ]"
        title = re.escape(name[0].upper() + name[1:])
        lower, upper = re.escape(name.lower()), re.escape(name.upper())
        return re.compile(rf"{title}(?=s?(?!{low}))s?(?!{low})|(?<!{low})(?<!{up}){lower}s?(?!{low})"
                          rf"|(?<!{up}){upper}(?!{up})")

    def _sub(self, rx, repl, text):
        text, n = rx.subn(repl, text)
        self.hits += n
        return text

    def __call__(self, text):
        if not isinstance(text, str):
            return text
        gone = self.labels["removed"]
        for rx in SECRETS:
            text = self._sub(rx, gone, text)
        for rx in (LABELLED, SENTENCE, BARE, CODE):
            text = self._sub(rx, lambda m: f"{m.group(1).rstrip()} {gone}", text)
        text = self._sub(PAIRING, gone, text)
        if self.network:
            for rx in (MAC, MAIL, IPV4):
                text = self._sub(rx, self.labels["address"], text)
        for rx, label in self.names:
            text = rx.sub(lambda _m, label=label: label, text)
        return text

    def tree(self, obj, skip=()):
        """Filters nested data. Keys in `skip` hold internal ids and stay as they are."""
        if isinstance(obj, dict):
            return {k: v if k in skip else self.tree(v, skip) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [self.tree(v, skip) for v in obj]
        return self(obj)


def people_from_states(states) -> list[str]:
    names = []
    for s in states or []:
        if s["entity_id"].startswith("person."):
            name = (s.get("attributes") or {}).get("friendly_name") or ""
            if name and not re.search(r"(?i)\badmin|\bmcp\b|home ?assistant", name):
                names.append(name)
    return names
