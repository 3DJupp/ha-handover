"""The files people see first: examples and version."""
import json
import re
from pathlib import Path

import pytest
import yaml

import handover
from handover import answers as qa
from handover.render import ROLES, build

ROOT = Path(__file__).parent.parent
EXAMPLES = ROOT / "examples"


@pytest.mark.parametrize("home, answers, lang", [
    ("demo-home.json", "answers.example.yaml", "de"), ("demo-home.en.json", "answers.example.en.yaml", "en")])
def test_example_home_is_complete(home, answers, lang):
    raw = json.loads((EXAMPLES / home).read_text(encoding="utf-8"))
    a = qa.load(EXAMPLES / answers)
    assert qa.open_items(a) == 0
    for role in ROLES:
        r = build(raw, a, role)
        assert r["lang"] == lang and r["filtered"] == 0 and 'class="todo"' not in r["html"]


def test_version_is_the_same_everywhere():
    version = yaml.safe_load((ROOT / "ha_handover/config.yaml").read_text(encoding="utf-8"))["version"]
    log = (ROOT / "ha_handover/CHANGELOG.md").read_text(encoding="utf-8")
    assert handover.__version__ == version == re.search(r"^## (\S+)", log, flags=re.M)[1]
