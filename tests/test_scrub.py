import pytest

from handover.scrub import Scrubber, people_from_states

# Invented values, put together here so that secret scanners do not report them
FAKE = "not" + "real"


@pytest.mark.parametrize("text, secret", [
    ("Passwort: hunter2", "hunter2"),
    ("WLAN-Passwort: correct horse battery", "battery"),
    ("The password is hunter2!", "hunter2"),
    ("Passwort hunter2", "hunter2"),
    ("wifi_password=abc", "abc"),
    ("PIN 1234", "1234"),
    ("Alarm-Code: 98 76 54", "98 76"),
    ("key AB12-CD34-EF56-GH78-JK90-LM12-NP34", "CD34"),
    ("http://admin:" + FAKE + "@router.local", FAKE),
    ("ghp_" + "a1B2c3D4" * 5, "a1B2c3D4"),
    (".".join(["eyJ" + "x" * 20] * 3), "eyJ"),
    ("Matter 3497-011-2332", "3497"),
    ("Tresorcode 4711", "4711"),
    ("Haustürcode: 4711", "4711"),
    ("Zugangscode ist 9931", "9931"),
    ("Geheimzahl 4711", "4711"),
    ("Zahlenschloss 4711", "4711"),
    ("PIN: 123", "123"),
    ("PIN (Alarm): 1234", "1234"),
    ("PIN der Zentrale: 1234", "1234"),
    ("Das Passwort für das WLAN ist Sommer2024", "Sommer"),
    ("The password for the router is summer2024", "summer"),
    ("Passwort WLAN: Sommer2024", "Sommer"),
    ("WLAN-Schlüssel: Sommerwiese99", "Sommer"),
    ("Netzwerkschlüssel 12345678901234567890", "123456"),
    ("Wifi key: abcDEF123", "abcDEF"),
    ("WPA2: abcDEF123", "abcDEF"),
    ("Recovery key ABCD-EFGH-1234", "ABCD"),
    ("PW: hallo", "hallo"),
    ("Passwörter: foo und bar", "foo"),
    ("passwords: foo", "foo"),
    ("Login: admin / hallo123", "hallo123"),
])
def test_secrets_are_removed(text, secret):
    s = Scrubber(network=False)
    assert secret not in s(text)
    assert s.hits


@pytest.mark.parametrize("text", [
    "Passwortmanager, Ordner Haus", "Das Passwort ist im Tresor", "0170 1234567", "+49 211 123-456",
    "Eintrag „Router“ im Passwortmanager", "Zigbee2MQTT", "Hauptwasserhahn im Keller", "Zeitcode",
    "sensor.living_room_temperature", "The password is in the safe",
    "Fehlercode 1234 bedeutet Störung", "Postcode 12345", "QR-Code am Gerät, Seite 12", "PIN 4 am ESP32",
    "PIN beim Nachbarn, Telefon: 0170 1234567", "PIN beim Nachbarn Telefon: 0170 1234567",
    "Passwort für den Router: im Tresor", "Passwort im Ordner 3 im Regal", "Backup-Schlüssel: 2. Schublade",
    "Passwort für das WLAN: 1Password, Ordner Haus", "Schlüssel: beim Nachbarn", "Login: siehe Passwortmanager",
    "In Kombination mit Szene 1234",
])
def test_locations_and_phone_numbers_stay(text):
    assert Scrubber(network=False)(text) == text


@pytest.mark.parametrize("what, where, stays", [
    ("WLAN-Passwort", "Sommer2024", False),
    ("PIN Alarmanlage", "4711", False),
    ("Alarmanlage PIN", "98 76 54", False),
    ("Backup-Schlüssel (Notfall-Kit)", "ABCD-EFGH-1234", False),
    ("WLAN-Passwort", "Rückseite des Routers", True),
    ("WLAN-Passwort", "2. Schublade", True),
    ("Router-Passwort", "1Password", True),
    ("PIN Alarmanlage", "Umschlag 2 im Tresor", True),
    ("Alarmanlage", "0170 1234567", True),
])
def test_secret_next_to_its_label_in_another_field(what, where, stays):
    s = Scrubber(network=False)
    out = s.tree({"rows": [{"what": what, "where": where}, {"what": what, "value": where}]})["rows"]
    assert (out[0]["where"] == where) is (out[1]["value"] == where) is stays
    assert out[0]["what"] == what
    assert s.hits == (0 if stays else 2)


def test_network_addresses():
    text = "192.168.1.5 me@example.org AA:BB:CC:DD:EE:FF"
    assert Scrubber(network=False)(text) == text
    out = Scrubber()(text)
    assert "192" not in out and "example" not in out and "AA:" not in out


def test_names_in_identifiers_but_not_in_words():
    s = Scrubber(["Tim van der Berg", "Anna"])
    assert s("DeskAnna anna_phone Annas Zimmer") == "DeskResident 2 Resident 2_phone Resident 2 Zimmer"
    assert s("Timer in der Küche, Sentiment, Bergung") == "Timer in der Küche, Sentiment, Bergung"
    assert s("Tim van der Berg") == "Resident 1"
    assert s("TIM kommt") == "Resident 1 kommt"


def test_sale_has_one_label():
    s = Scrubber(["Tim", "Anna"], anonymous=True)
    assert s("Tim, Anna") == "the residents, the residents"


def test_technical_users_are_no_residents():
    st = [{"entity_id": "person.a", "attributes": {"friendly_name": n}} for n in ("Anna", "Admin", None)]
    assert people_from_states(st) == ["Anna"]
