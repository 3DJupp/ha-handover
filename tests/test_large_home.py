"""Things that only show up in a large home with many integrations. All data is invented."""
import homes
from handover import answers as qa
from handover.i18n import Translator
from handover.render import build
from handover.scrub import Scrubber
from handover.server import APP, create_app
from handover.snapshot import build_snapshot

VIN = "ZZZ" + "ABC12" + "TEST9" + "0042"      # invented
DE = Translator("de")
ANSWERS = qa.normalize(homes.ANSWERS)


def child(i, name, parent, entry, area=None):
    """The way Home Assistant stores a channel or a rule: no config_entries, no maker."""
    return {"id": f"{i:032x}", "name": name, "name_by_user": None, "manufacturer": None, "model": None, "area_id": area,
            "config_entry_id": entry, "parent_device_id": f"{parent:032x}", "entry_type": None, "disabled_by": None}


def names(snapshot):
    return {d["name"]: d for f in snapshot["floors"] for a in f["areas"] for d in a["devices"]}


def network():
    raw = homes.large()
    raw["config_entries"].append({"entry_id": "e_unifi", "domain": "unifi", "state": "loaded"})
    raw["manifests"].append({"domain": "unifi", "name": "UniFi Network", "integration_type": "hub", "iot_class": "local_push"})
    raw["devices"] += [homes._device(50, "Access Point Flur", "e_unifi", manufacturer="Ubiquiti", model="AP"),
                       homes._device(51, "laptop-mia", "e_unifi", manufacturer="Example"),
                       child(52, "Allow Guests", 50, "e_unifi")]
    raw["entities"] = [{"entity_id": f"{d}.x{i}{n}", "device_id": f"{i:032x}"} for i, kinds in
                       ((50, ("device_tracker", "sensor", "update")), (51, ("device_tracker", "sensor")), (52, ("switch",)))
                       for n, d in enumerate(kinds)]
    return raw


async def test_review_page_with_more_than_1000_fields(aiohttp_client, tmp_path):
    raw = homes.large()
    raw["devices"] += [homes._device(1000 + i, f"Sensor {i}", "e_zha", "bad") for i in range(600)]

    async def collector():
        return raw
    client = await aiohttp_client(create_app(tmp_path, None, collector))
    ids = [d["id"] for d in raw["devices"]]
    form = [x for i in ids for x in (("seen_devices", i), (f"state:{i}", ""), (f"note:{i}", ""))]
    assert len(form) > 1000
    r = await client.post("/review", data=[*form, ("hide_devices", ids[-1])])
    assert r.status == 200
    assert qa.load(client.app[APP].answers_file)["review"]["hidden_devices"] == [ids[-1]]


def test_parts_of_a_device_are_not_listed():
    raw = homes.large()
    raw["devices"] += [child(60, "Phase A", 3, "e_shelly", "wohnzimmer"), child(61, "Phase B", 3, "e_shelly")]
    assert not {"Phase A", "Phase B"} & set(names(build_snapshot(raw, {}, DE)))


def test_part_in_another_room_is_listed_with_its_integration():
    raw = homes.large()
    raw["devices"].append(child(60, "Rollladen Küche", 3, "e_shelly", "kueche"))
    d = names(build_snapshot(raw, {}, DE))["Rollladen Küche"]
    assert d["domain"] == "shelly" and d["maker"] == "Shelly Plus 2PM"


def test_parts_of_a_hidden_device_stay_hidden_in_automations():
    raw = homes.large()
    raw["devices"].append(child(60, "Geheimer Kanal", 3, "e_shelly"))
    raw["entities"] = [{"entity_id": "switch.kanal", "device_id": f"{60:032x}"}]
    raw["states"].append({"entity_id": "switch.kanal", "attributes": {"friendly_name": "Geheimer Kanal"}})
    raw["automations"].append(homes._auto("Kanal", triggers=[{"trigger": "time", "at": "08:00:00"}],
                                          actions=[{"action": "switch.turn_on", "target": {"entity_id": "switch.kanal"}}]))
    assert "Geheimer Kanal" in build(raw, ANSWERS, "technical")["html"]
    hidden = {**ANSWERS, "review": {"hidden_devices": [f"{3:032x}"]}}
    assert "Geheimer Kanal" not in build(raw, hidden, "technical")["html"]


def test_network_clients_and_firewall_rules_are_not_devices():
    found = names(build_snapshot(network(), {}, DE))
    assert "Access Point Flur" in found
    assert not {"laptop-mia", "Allow Guests"} & set(found)


def test_maker_is_kept_without_a_model():
    raw = homes.large()
    raw["devices"].append(homes._device(70, "Lampe ohne Modell", "e_hue", "bad", manufacturer="Signify"))
    assert names(build_snapshot(raw, {}, DE))["Lampe ohne Modell"]["maker"] == "Signify"


def test_vehicle_number_is_removed():
    raw = homes.large()
    raw["devices"].append(homes._device(71, f"Auto - {VIN}", "e_acme_lamp", "garten"))
    for role in ("emergency", "sitter", "sale", "technical"):
        assert VIN not in build(raw, ANSWERS, role)["html"]
    s = Scrubber()
    assert s(f"Auto {VIN}") == "Auto [removed]"
    for harmless in ("SHELLYPLUSPLUGSEU", "12345678901234567", "shellyplusht12345", "IKEA MYGGSPRAY wrlss"):
        assert s(harmless) == harmless
