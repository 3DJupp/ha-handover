# Contributing

Issues and pull requests are welcome, in English or German.

**Never use data from a real home.** No real folders, names, addresses, tokens or
passwords in issues, tests, screenshots or commits. Use the invented home in
`examples/` or `tests/homes.py`.

## Easy ways to help

- **Language:** copy `ha_handover/handover/locales/en.yaml` to a new file named
  after the language, for example `fr.yaml`, and translate the values. Copy
  `ha_handover/translations/en.yaml` as well.
- **Device facts:** add a line to `ha_handover/handover/integrations.yaml` that says
  whether an integration works without the server.
- **Password filter:** report a spelling the filter misses, with an invented
  password. The patterns are in `ha_handover/handover/scrub.py`.

For larger changes please open an issue first.

## Tests

```sh
pip install -r ha_handover/requirements.txt pytest pytest-aiohttp
python -m pytest
```

The PDF test needs Pango. Every pull request also builds the image for `amd64` and
`aarch64`.

## Pull requests

- One topic per pull request, with a test if behaviour changes.
- Add a line to `ha_handover/CHANGELOG.md`.
- AI tools are fine. Read and understand the result before you submit it, and
  mention it in the pull request.
