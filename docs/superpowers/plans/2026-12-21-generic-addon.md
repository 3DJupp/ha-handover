# Generic add-on implementation plan

**Goal:** turn the prototype into an add-on any Home Assistant user can run.
**Spec:** `docs/superpowers/specs/2026-12-21-generic-addon-design.md`
**Stack:** Python 3.13, aiohttp, Jinja2, PyYAML, WeasyPrint, pytest.
**Execution:** in one session, tests first per task.

All engine files are in `ha_handover/handover/`.

- [x] **1. Filter** `scrub.py`: `Scrubber(people, anonymous, replace_people, network)`;
  passwords, tokens, PINs, HA backup keys, pairing codes. Names match inside
  identifiers but not inside other words ("Tim" / "Timer"); "van der" is no name.
- [x] **2. Languages** `i18n.py`, `locales/{de,en}.yaml`: `Translator(lang)`, English
  fallback; a test keeps the key sets and placeholders equal.
- [x] **3. Automations** `describe.py`: old and new syntax, single values instead of
  lists, templates, blueprints, `repeat`, disabled steps. One odd automation must
  never stop the folder.
- [x] **4. Snapshot** `snapshot.py`, `integrations.yaml`: areas without floor, devices
  without area, user corrections, manifests for the offline estimate.
- [x] **5. Questionnaire** `answers.py`: schema, validation, suggestions.
- [x] **6. Rendering** `render.py`, `template.html`, `__main__.py`.
- [x] **7. Collection and web UI** `collect.py`, `server.py`: preview, form, review
  page, save to `/share`.
- [x] **8. Packaging** Dockerfile without `BUILD_FROM`, CI, docs, invented examples.

**Review focus**
- New user prints without filling anything in: no invented content.
- Home without floors, areas, backups or Supervisor: still a complete folder.
- Home Assistant restarting while the page is open: message, no crash, no data loss.
- HTML typed in the questionnaire: shown as text.
- Password typed in the questionnaire: never in HTML, PDF or `/share`.
