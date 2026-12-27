import datetime as dt

import pytest

import homes
from handover import answers as qa
from handover.i18n import Translator
from handover.render import ROLES, build, write_pdf
from handover.snapshot import build_snapshot

NOW = dt.datetime(2026, 12, 21, 9, 0, tzinfo=dt.timezone.utc)
DE = Translator("de")


def rooms(s):
    return {a["name"]: [d["name"] for d in a["devices"]] for f in s["floors"] for a in f["areas"]}


def test_rooms_without_floor_and_devices_without_room_are_kept():
    s = build_snapshot(homes.large(), {}, DE, NOW)
    r = rooms(s)
    assert r["Garten"] == ["Gartenpumpe"]
    assert r[""] == ["Steckdose Flur"]
    assert r["Bad"].count("Bewegungsmelder") == 2
    names = [d for v in r.values() for d in v]
    assert "Mias Handy" not in names and "Forecast" not in names
    assert s["counts"]["devices"] == len(names) == 12


def test_offline_estimate_comes_from_manifest_and_can_be_corrected():
    oven, lamp = f"{5:032x}", f"{7:032x}"
    s = build_snapshot(homes.large(), {"review": {"offline": {lamp: {"state": "yes", "note": "Taste am Fuß"}}}}, DE, NOW)
    d = {x["id"]: x for f in s["floors"] for a in f["areas"] for x in a["devices"]}
    assert "bitte prüfen" in d[oven]["offline"] and "Internet" in d[oven]["offline"]
    assert d[oven]["maker"] == "Acme Bake 3" and d[oven]["link"] == "Acme Oven (Cloud)"
    assert d[lamp]["offline"] == "Ja: Taste am Fuß"


def test_hiding():
    raw = homes.large()
    raw["devices"].append(homes._device(20, "Fernseher", "e_hue", "wohnzimmer"))
    review = {"hidden_areas": ["bad"], "hidden_devices": [f"{8:032x}"], "hidden_automations": ["automation.wasseralarm"]}
    s = build_snapshot(raw, {"review": review, "settings": {"exclude_words": ["GARTEN"]}}, DE, NOW)
    assert "Bad" not in rooms(s) and "Fernseher" not in rooms(s)["Wohnzimmer"]
    assert [a["name"] for a in s["automations"]] == ["Rollladen abends"]
    everything = build_snapshot(raw, {"review": review}, DE, NOW, for_review=True)
    assert "Bad" in rooms(everything) and "Fernseher" in rooms(everything)["Wohnzimmer"]
    assert "Tagebuch" not in [a["name"] for a in everything["automations"]]


@pytest.mark.parametrize("review", [{"hidden_devices": [f"{3:032x}"]}, {"hidden_areas": ["wohnzimmer"]}])
def test_hidden_things_are_not_named_in_automations(review):
    raw = homes.large()
    raw["entities"] = [{"id": "x1", "entity_id": "cover.terrasse", "device_id": f"{3:032x}"}]
    raw["automations"][1]["area_id"] = None
    raw["automations"][1]["config"]["actions"].append({"action": "cover.stop_cover", "target": {"device_id": f"{3:032x}"}})
    a = qa.normalize({**homes.ANSWERS, "review": review})
    html = build(raw, a, "sitter", NOW)["html"]
    assert "Rollladen abends" in html and "Rollladen Terrasse" not in html
    assert "ausgeblendet" in html
    # the review page still has to show what is meant
    s = build_snapshot(raw, a, DE, NOW, for_review=True)
    assert "Rollladen Terrasse" in str([x["does"] for x in s["automations"]])


def test_backup_and_warnings():
    s = build_snapshot(homes.large(), {}, DE, NOW)
    assert s["backup"]["last"] == "20.12.2026 04:45"        # local time
    assert s["backup"]["encrypted"] and s["remote"] == ["Cloudflare Tunnel"]
    assert any("Zigbee2MQTT" in w for w in s["warnings"])
    assert any("älter als 30" in w for w in build_snapshot(homes.large(), {}, DE, NOW + dt.timedelta(days=60))["warnings"])


@pytest.mark.parametrize("home", [homes.LARGE, homes.SMALL, homes.EMPTY])
@pytest.mark.parametrize("role", ROLES)
def test_every_home_gives_a_folder(home, role):
    for answers in ({}, qa.normalize(homes.ANSWERS)):
        html = build(home, answers, role, NOW)["html"]
        assert "</html>" in html and "None" not in html and "doc." not in html


def test_new_user_gets_blanks_not_inventions():
    r = build(homes.small(), {}, "emergency", NOW)
    assert r["lang"] == "en"
    assert r["html"].count("to be filled in") > 10
    assert "0170" not in r["html"] and "Beispiel" not in r["html"]


def test_update_tag_only_where_an_update_exists():
    html = build(homes.large(), {}, "technical", NOW)["html"]
    assert html.count('<span class="tag">Update</span>') == 1


def test_unread_data_is_reported():
    assert any("backup" in w for w in build(homes.small(), {}, "technical", NOW)["snapshot"]["warnings"])


def with_secrets():
    a = qa.normalize(homes.ANSWERS)
    a["access"][0]["where"] = f"Passwort: {homes.SECRET}"
    a["outages"][0]["steps"] = [f"password is {homes.SECRET}", "Mia Muster fragen"]
    a["house"]["summary"] = "<script>alert(1)</script> Jonas weiß mehr"
    a["server"].append({"what": "Router", "value": "192.168.1.1"})
    return a


@pytest.mark.parametrize("role", ROLES)
def test_secrets_never_reach_the_folder(role):
    raw = homes.large()
    raw["automations"][0]["config"]["description"] = f"Token: {homes.SECRET}"
    raw["devices"][0]["name_by_user"] = "Bridge 192.168.1.9 AA:BB:CC:DD:EE:01"
    r = build(raw, with_secrets(), role, NOW)
    assert homes.SECRET not in r["html"] and homes.SECRET not in str(r["snapshot"])
    assert "192.168.1.9" not in r["html"] and "AA:BB" not in r["html"]
    assert "<script>" not in r["html"] and "&lt;script&gt;" in r["html"]
    assert r["filtered"] >= 2


def test_names():
    sale = build(homes.large(), with_secrets(), "sale", NOW)["html"]
    for word in ("Mia", "Jonas", "Alex Beispiel", "automation."):
        assert word not in sale, word
    assert "Elektro Muster" not in sale     # a resident is called Muster too: rather hide too much
    emergency = build(homes.large(), with_secrets(), "emergency", NOW)["html"]
    assert "Mia Muster fragen" in emergency     # typed on purpose
    assert "Mias" not in emergency and "Bewohner 1 Zimmer" in emergency
    assert "192.168.1.1" in build(homes.large(), with_secrets(), "technical", NOW)["html"]


def test_language_setting_wins():
    a = {"settings": {"language": "en", "extra_names": [], "exclude_words": []}}
    assert "Emergency folder" in build(homes.large(), a, "emergency", NOW)["html"]


def test_pdf(tmp_path):
    write_pdf(build(homes.large(), qa.normalize(homes.ANSWERS), "emergency", NOW)["html"], tmp_path / "x.pdf")
    assert (tmp_path / "x.pdf").read_bytes()[:4] == b"%PDF"


# questionnaire -------------------------------------------------------------

def test_answers_roundtrip(tmp_path):
    a = qa.normalize({**homes.ANSWERS, "controls": [{"where": "x", "offline": False}, {"where": ""}]})
    assert a["controls"] == [{"where": "x", "what": "", "offline": "no"}]
    qa.save(tmp_path / "a.yaml", a)
    assert qa.load(tmp_path / "a.yaml") == a


@pytest.mark.parametrize("bad", ["text", {"haus": {}}, {"contacts": "x"}, {"contacts": [1]}, {"house": {"name": ["x"]}}])
def test_wrong_structure_is_explained(bad):
    with pytest.raises(qa.AnswersError):
        qa.normalize(bad)


def test_open_items():
    assert qa.open_items(qa.complete(qa.normalize(homes.ANSWERS), homes.LARGE, DE)) == 0
    assert qa.open_items(qa.complete({}, None, DE)) > 10


def test_deleted_suggestions_stay_deleted():
    assert qa.complete(qa.normalize({"locations": []}), homes.LARGE, DE)["locations"] == []
