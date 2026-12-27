# Security

## Report a problem

Please report security problems privately, not as an issue:
[Report a vulnerability](https://github.com/3DJupp/ha-handover/security/advisories/new).

Describe the steps with invented data. Never send a real folder, token or password.
This is a hobby project, so an answer can take a few days.

Only the latest version receives fixes.

## What counts

- A password, token or PIN ends up in a folder although the filter should catch it.
  A single spelling the filter misses can also be reported as a normal issue, as
  long as the password in it is invented.
- Hidden rooms or devices, or names of residents, appear where they should not.
- Someone can open the app without logging in to Home Assistant.

## Known limits

The filter matches patterns and cannot find every secret. Saved folders in
`/share/ha-handover` are not encrypted.
