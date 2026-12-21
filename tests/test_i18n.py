import re

import yaml

from handover import i18n


def flat(tree, prefix=""):
    for k, v in tree.items():
        assert isinstance(k, str), f"quote the key {k!r}"
        if isinstance(v, dict):
            yield from flat(v, f"{prefix}{k}/")
        else:
            yield prefix + k, v


def test_every_language_has_the_same_keys_and_placeholders():
    tables = {p.stem: dict(flat(yaml.safe_load(p.read_text(encoding="utf-8"))))
              for p in i18n.LOCALES.glob("*.yaml")}
    en = tables["en"]
    for lang, table in tables.items():
        assert table.keys() == en.keys(), lang
        for key, text in table.items():
            assert isinstance(text, str), f"{lang}: {key}"
            if key != "date_format":
                assert set(re.findall(r"\{(\w+)\}", text)) == set(re.findall(r"\{(\w+)\}", en[key])), f"{lang}: {key}"


def test_language_choice():
    assert i18n.pick_language("auto", "de-CH") == "de"
    assert i18n.pick_language("en-GB") == "en"
    assert i18n.pick_language("xx", None) == "en"
