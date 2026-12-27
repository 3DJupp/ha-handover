<p align="center"><img src="docs/images/logo.png" alt="HA Handover" width="250"></p>

# HA Handover

A Home Assistant app (add-on) that creates a printable handover folder for people
who did not build your smart home: family in an emergency, a house sitter, a buyer
or the next administrator.

[![CI](https://github.com/3DJupp/ha-handover/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/3DJupp/ha-handover/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/3DJupp/ha-handover?include_prereleases)](https://github.com/3DJupp/ha-handover/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/3djupp)

[Deutsche Kurzfassung](README.de.md)

The folder says **where** logins are kept, never **what** they are.

> [!WARNING]
> **Experimental.** Read every folder before you print it or pass it on.
>
> - The password filter matches patterns and can miss something. Do not write
>   passwords into the questionnaire in the first place.
> - Parts of the code were written with the help of AI (Claude).

## Install

[![Add repository to my Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2F3DJupp%2Fha-handover)

1. Use the button above. Or open **Settings > Apps > Install app**, choose
   **Repositories** in the menu and add `https://github.com/3DJupp/ha-handover`.
   Older versions of Home Assistant say "Add-ons" instead of "Apps".
2. Install and start **HA Handover**, then open it with the button on its info page.
   To keep it in the sidebar, switch on **Show in sidebar** there.

This needs Home Assistant OS or a supervised installation, on `amd64` or `aarch64`.
The first install takes a few minutes because the image is built on your device.
No token and no YAML required. For Container installations see
[Command line](#command-line).

## Use

All pictures show an invented home.

1. **Fill in the questionnaire:** contacts, locations, accounts, outage plan.
   It starts with prompts only. Whatever you leave open is printed as
   "to be filled in", so nobody follows made-up instructions.

   ![Questionnaire with the sections "Your home" and "Contacts"](docs/images/questionnaire.png)

2. **Check rooms, devices and automations:** hide what is private, mark what is
   important, correct whether a device works without the server.

   ![Device check with the devices of the kitchen](docs/images/review.png)

3. **Preview and save** as HTML and PDF, also stored in `/share/ha-handover`.

   <img src="docs/images/folder.png" alt="Page 1 of the emergency folder with contacts, first steps and locations" width="560">

| Folder | For | Contains |
| --- | --- | --- |
| Emergency | family, people you trust | almost everything, without conditions and open issues |
| House sitter | short absences | outages, automations, controls, rooms |
| Sale | buyers, tenants | devices and reset steps, no resident names |
| Technical | next administrator | everything, plus conditions and open issues |

[`examples/`](examples) shows folders of the invented home and an unfilled one.
[Emergency folder in English (PDF)](examples/emergency-en.pdf)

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
- Names of people without an entry under **People** in Home Assistant are not
  recognised. Add them in the questionnaire under "Other names to hide".
- Text you type yourself keeps names and addresses in the other folders.
- Automations can reveal private things, such as reminders to take medicine.
  Automations labelled `private` or `privat` never appear. The labels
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
    --answers ../examples/answers.example.en.yaml --role emergency --out folder.html --pdf
```

## Support

- Something is broken or missing? [Open an issue](https://github.com/3DJupp/ha-handover/issues).
  Never attach a real folder or a password.
- Security problem? See [SECURITY.md](SECURITY.md).
- This is a hobby project. If it is useful to you, you can say thanks with a coffee:

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/3djupp)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-3djupp-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/3djupp)

## Contribute

Translations, device facts and bug reports are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
