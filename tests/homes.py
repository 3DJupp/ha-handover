"""Invented homes. Nothing in here comes from a real household."""
import copy

SECRET = "-".join(["invented", "for", "tests", "9"])   # not a real password


def _device(i, name, entry, area=None, **more):
    return {"id": f"{i:032x}", "name": name, "name_by_user": None, "manufacturer": None, "model": None,
            "area_id": area, "config_entries": [entry], "primary_config_entry": entry, "entry_type": None,
            "disabled_by": None, "via_device_id": None, **more}


def _auto(name, area=None, labels=(), state="on", **config):
    eid = "automation." + name.lower().replace(" ", "_")
    return {"entity_id": eid, "state": state, "name": name, "area_id": area, "labels": list(labels),
            "config": {"alias": name, **config}}


MANIFESTS = [{"domain": d, "name": n, "integration_type": k, "iot_class": c} for d, n, k, c in [
    ("hue", "Philips Hue", "hub", "local_push"), ("shelly", "Shelly", "device", "local_push"),
    ("zha", "Zigbee Home Automation", "hub", "local_polling"), ("met", "Met.no", "service", "cloud_polling"),
    ("mobile_app", "Mobile App", "device", "local_push"), ("tado", "Tado", "hub", "cloud_polling"),
    ("acme_oven", "Acme Oven", "device", "cloud_polling"), ("acme_lamp", "Acme Lamp", "device", "local_push"),
    ("webostv", "LG webOS TV", "device", "local_push"), ("template", "Template", "helper", "local_push"),
    ("google_drive", "Google Drive", "service", "cloud_polling")]]

LARGE = {
    "missing": [],
    "config": {"version": "2026.12.1", "time_zone": "Europe/Berlin", "language": "de", "location_name": "Haus Lindenweg"},
    "floors": [{"floor_id": "eg", "name": "Erdgeschoss", "level": 0}, {"floor_id": "og", "name": "Obergeschoss", "level": 1}],
    "areas": [{"area_id": "kueche", "name": "Küche", "floor_id": "eg"},
              {"area_id": "wohnzimmer", "name": "Wohnzimmer", "floor_id": "eg"},
              {"area_id": "bad", "name": "Bad", "floor_id": "og"},
              {"area_id": "zimmer", "name": "Mias Zimmer", "floor_id": "og"},
              {"area_id": "garten", "name": "Garten", "floor_id": None}],
    "labels": [{"label_id": "sicherheit", "name": "Sicherheit"}, {"label_id": "privat", "name": "Privat"}],
    "config_entries": [{"entry_id": f"e_{m['domain']}", "domain": m["domain"], "state": "loaded"} for m in MANIFESTS],
    "manifests": MANIFESTS,
    "devices": [
        _device(1, "Hue Bridge", "e_hue", "wohnzimmer", manufacturer="Signify", model="Hue Bridge"),
        _device(2, "Deckenlampe", "e_hue", "wohnzimmer", manufacturer="Signify", model="Hue white"),
        _device(3, "Rollladen Terrasse", "e_shelly", "wohnzimmer", manufacturer="Shelly", model="Shelly Plus 2PM"),
        _device(4, "Wassermelder", "e_zha", "kueche", manufacturer="Aqara", model="Leak sensor"),
        _device(5, "Backofen", "e_acme_oven", "kueche", manufacturer="Acme", model="Acme Bake 3"),
        _device(6, "Thermostat", "e_tado", "bad", manufacturer="tado", model="Heizkörperthermostat"),
        _device(7, "Mias Lampe", "e_acme_lamp", "zimmer", manufacturer="Acme", model="Glow"),
        _device(8, "Fernseher", "e_webostv", "wohnzimmer", manufacturer="LG", model="OLED"),
        _device(9, "Gartenpumpe", "e_shelly", "garten", manufacturer="Shelly", model="Shelly Plug S"),
        _device(10, "Mias Handy", "e_mobile_app", None, manufacturer="Example"),
        _device(11, "Forecast", "e_met", None, entry_type="service"),
        _device(12, "Steckdose Flur", "e_shelly", None, manufacturer="Shelly", model="Shelly Plug S"),
        _device(13, "Bewegungsmelder", "e_zha", "bad", manufacturer="Aqara", model="Motion"),
        _device(14, "Bewegungsmelder", "e_zha", "bad", manufacturer="Aqara", model="Motion")],
    "entities": [], "states": [
        {"entity_id": e, "attributes": {"friendly_name": n}} for e, n in [
            ("person.mia", "Mia Muster"), ("person.jonas", "Jonas Muster"), ("cover.terrasse", "Rollladen Terrasse"),
            ("light.decke", "Deckenlampe"), ("binary_sensor.wasser", "Wassermelder Küche"), ("switch.pumpe", "Gartenpumpe")]],
    "automations": [
        _auto("Wasseralarm", "kueche", ["sicherheit"], description="Meldet Nässe in der Küche sofort aufs Handy von Mia.",
              triggers=[{"trigger": "state", "entity_id": "binary_sensor.wasser", "to": "on"}],
              actions=[{"action": "notify.mobile_app_mia"}]),
        _auto("Rollladen abends", "wohnzimmer", triggers=[{"trigger": "sun", "event": "sunset", "offset": "00:20:00"}],
              actions=[{"action": "cover.close_cover", "target": {"entity_id": "cover.terrasse"}}]),
        _auto("Garten bewässern", "garten", state="off", trigger={"platform": "time", "at": "06:00:00"},
              action=[{"service": "switch.turn_on", "entity_id": "switch.pumpe"}, {"delay": "00:15:00"},
                      {"service": "switch.turn_off", "entity_id": "switch.pumpe"}]),
        _auto("Tagebuch", None, ["privat"], triggers=[])],
    "addons": [{"name": "Zigbee2MQTT", "slug": "45df7312_zigbee2mqtt", "version": "2.7.0", "state": "started", "update_available": True},
               {"name": "Cloudflared", "slug": "9074a9fa_cloudflared", "version": "6.0.0", "state": "started", "update_available": False}],
    "backup": {"next_automatic_backup": "2026-12-22T03:45:00+00:00", "backups": [
        {"date": "2026-12-20T03:45:00+00:00", "agents": {"hassio.local": {"size": 1500000000, "protected": True},
                                                          "google_drive.x": {"size": 1500000000, "protected": True}}}]},
}

# a fresh installation, English, no floors, areas, labels, backups or Supervisor
SMALL = {
    "missing": ["backup"], "config": {"version": "2026.12.1", "time_zone": "Europe/London", "language": "en-GB", "location_name": "Home"},
    "floors": None, "areas": [], "labels": [], "entities": None, "manifests": None, "backup": None,
    "config_entries": [{"entry_id": "e", "domain": "acme_lamp", "state": "loaded"}],
    "devices": [_device(1, "Lamp", "e")], "states": [], "automations": [],
}
EMPTY = {"config": {}, "states": [], "areas": [], "devices": []}

ANSWERS = {
    "house": {"name": "Haus Lindenweg", "summary": "Lichtschalter und Heizung gehen auch ohne Server.",
              "storage": "Ordner „Haus“ im Arbeitszimmer", "renew": "jedes halbe Jahr"},
    "contacts": [{"role": "Kennt das Smarthome", "name": "Alex Beispiel", "phone": "0170 0000001", "purpose": "Server und Automationen"},
                 {"role": "Elektrofirma", "name": "Elektro Muster", "phone": "0211 000000", "purpose": "Sicherungen", "sale": True}],
    "emergency_steps": ["Lichtschalter normal benutzen.", "Alex Beispiel anrufen."],
    "locations": [{"what": "Server", "where": "Abstellraum, Regal links"}, {"what": "Hauptwasserhahn", "where": "Keller"}],
    "outages": [{"case": "Stromausfall", "effects": "Server startet danach von selbst.", "steps": ["15 Minuten warten."]}],
    "controls": [{"where": "Wohnzimmer", "what": "Taster für den Rollladen", "offline": "yes"}],
    "access": [{"what": "Home Assistant", "where": "Passwortmanager, Ordner „Haus“"}],
    "server": [{"what": "Installation", "value": "Home Assistant OS auf einem Mini-PC"}],
    "teardown_general": ["Backup erstellen.", "Server ausschalten."],
    "teardown_sale": ["Hue Bridge zurücksetzen.", "Hersteller-Konten löschen."],
    "subscriptions": [{"service": "Google Drive", "purpose": "Backups", "term": "monatlich", "cancel": "nach dem letzten Backup"}],
}


def large():
    return copy.deepcopy(LARGE)


def small():
    return copy.deepcopy(SMALL)
