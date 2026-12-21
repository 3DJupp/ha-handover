import pytest

from handover.describe import Describer, Namer, plain_description
from handover.i18n import Translator

RAW = {"states": [{"entity_id": "light.hall", "attributes": {"friendly_name": "Hall"}},
                  {"entity_id": "input_datetime.wake", "attributes": {"friendly_name": "Wake up"}}],
       "entities": [{"id": "abc", "entity_id": "light.hall"}],
       "devices": [{"id": "d1", "name": "Button", "name_by_user": None}],
       "areas": [{"area_id": "kitchen", "name": "Kitchen"}]}


def make(lang="en"):
    t = Translator(lang)
    return Describer(Namer(RAW, t), t)


def test_old_and_new_syntax_and_single_values():
    old = {"trigger": {"platform": "sun", "event": "sunset", "offset": "-00:30:00"},
           "action": {"service": "light.turn_on", "entity_id": "light.hall"}}
    new = {"triggers": [{"trigger": "sun", "event": "sunset", "offset": "-00:30:00"}],
           "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.hall"}}]}
    assert make().automation(old) == make().automation(new)
    assert make().automation(old)["summary"] == "30 min before sunset: turns on “Hall”."
    assert make("de").automation(old)["summary"] == "30 Min. vor Sonnenuntergang: schaltet ein: „Hall“."


@pytest.mark.parametrize("trigger, text", [
    ({"trigger": "time", "at": "07:15:00", "weekday": "mon"}, "at 07:15 (Mon)"),
    ({"trigger": "time", "at": 23400}, "at 06:30"),
    ({"trigger": "time", "at": "input_datetime.wake"}, "at the time set in “Wake up”"),
    ({"trigger": "time", "at": {"entity_id": "input_datetime.wake", "offset": "-0:10"}}, "at the time set in “Wake up”"),
    ({"trigger": "state", "entity_id": ["light.hall"], "to": "on", "for": 90}, "when “Hall” changes to on (for 1 min 30 s)"),
    ({"trigger": "state", "entity_id": "light.hall", "for": {"minutes": "{{ x }}"}}, "when “Hall” changes (for some time)"),
    ({"trigger": "numeric_state", "entity_id": "light.hall", "above": 0}, "when “Hall” rises above 0"),
    ({"trigger": "device", "device_id": "d1"}, "when “Button” triggers"),
    ({"trigger": "sun", "event": "sunrise", "offset": {"minutes": 15}}, "15 min after sunrise"),
    ({"trigger": "new.thing"}, "on a trigger of type new.thing"),
])
def test_triggers(trigger, text):
    assert make().trigger(trigger) == [text]


@pytest.mark.parametrize("action, out", [
    ({"action": "light.turn_off", "target": {"area_id": "kitchen"}}, ["turns off everything in “Kitchen”"]),
    ({"action": "light.turn_off", "target": {"entity_id": "abc"}}, ["turns off “Hall”"]),
    ({"action": "notify.mobile_app_annas_phone", "data": {"message": "secret"}}, ["sends a notification"]),
    ({"repeat": {"count": 2, "sequence": [{"delay": 5}]}}, ["repeats: waits 5 s"]),
    ({"type": "turn_on", "domain": "light", "device_id": "d1"}, ["turns on “Button”"]),
    ({"choose": [{"conditions": [], "sequence": []}]}, ["reacts differently depending on the situation"]),
    ({"if": [], "then": {"action": "cover.open_cover"}}, ["opens a device"]),
    ({"action": "{{ x }}"}, ["reacts differently depending on the situation"]),
    ({"action": "light.turn_on", "enabled": False}, []),
    ({"stop": "done"}, []), ({"variables": {"a": 1}}, []),
])
def test_actions(action, out):
    assert make().action(action) == out


def test_missing_device_is_noticed():
    d = make()
    d.trigger({"trigger": "device", "device_id": "gone"})
    assert d.n.missing


@pytest.mark.parametrize("cfg", [None, "x", {}, {"triggers": ["nonsense"]}, {"trigger": 5},
                                 {"use_blueprint": None}, {"condition": "{{ true }}"}])
def test_odd_automations_never_raise(cfg):
    assert make().automation(cfg)["summary"]


def test_description():
    assert plain_description("# Title\n\n**Turns** on `light.my_hall_lamp`\n\nmore") == "Turns on light.my_hall_lamp"
    assert plain_description(None) == ""
