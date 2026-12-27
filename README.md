# HA Handover

A Home Assistant add-on that creates a printable handover folder for people who
did not build your smart home: family in an emergency, a house sitter, a buyer
or the next administrator.

The folder says **where** logins are kept, never **what** they are.

**Status:** experimental. German and English.

![Start page with the three steps](docs/images/start.png)

## Install

1. In Home Assistant open **Settings > Add-ons (Apps) > Store**, choose
   **Repositories** in the menu and add `https://github.com/3DJupp/ha-handover`.
2. Install and start **HA Handover**, then open it from the sidebar.

This needs Home Assistant OS or a supervised installation. The first install
takes a few minutes because the image is built on your device. No token and no
YAML required. For Container installations see [Command line](#command-line).

## Use

1. **Fill in the questionnaire:** contacts, locations, accounts, outage plan.
   It starts with prompts only. Whatever you leave open is printed as
   "to be filled in", so nobody follows made-up instructions.
2. **Check rooms, devices and automations:** hide what is private, mark what is
   important, correct whether a device works without the server.
3. **Preview and save** as HTML and PDF, also stored in `/share/ha-handover`.

| Folder | For | Contains |
| --- | --- | --- |
| Emergency | family, people you trust | almost everything, without conditions and open issues |
| House sitter | short absences | outages, automations, controls, rooms |
| Sale | buyers, tenants | devices and reset steps, no resident names |
| Technical | next administrator | everything, plus conditions and open issues |

[`examples/`](examples) shows folders of an invented home and an unfilled one.

## Privacy

- Runs locally. No upload, no telemetry, no changes to Home Assistant.
- Passwords, tokens, keys, PINs and pairing codes are removed from everything,
  the questionnaire included. This is pattern matching and can miss things, so
  look at the preview before you share a folder.
- Hidden rooms and devices are not named in the generated automation texts either.
  Descriptions you wrote in Home Assistant are printed as they are.
- Residents become "Resident 1, 2 ..." in names taken from Home Assistant. In the
  sale folder this also applies to the questionnaire, and only contacts marked
  "Show to buyers" appear.
- Text you type yourself keeps names and addresses in the other folders.
- Automations labelled `private` or `privat` never appear. The labels
  `critical`, `important`, `security` and their German names mark important ones.

## Good to know

- "Without server" is an estimate based on what each integration says about
  itself. Test what matters by switching the server off once.
- Automations read best when they have a description. Without one, the text is
  derived from trigger and action.

## Command line

```sh
cd ha_handover
pip install -r requirements.txt     # the PDF also needs Pango
export HA_TOKEN=...                 # token of an administrator, only used for reading
python -m handover --ha-url http://homeassistant.local:8123 \
    --answers ../examples/answers.example.yaml --role emergency --out folder.html --pdf
```

## Contribute

- **Language:** copy `ha_handover/handover/locales/en.yaml` and translate it.
- **Device facts:** add a line to `ha_handover/handover/integrations.yaml`.
- **Tests:** `pip install pytest pytest-aiohttp && python -m pytest`. Test data must
  be invented, never taken from a real home.
