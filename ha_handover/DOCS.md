# HA Handover

1. Start the add-on and open it with the button on its info page. To keep it in the
   sidebar, switch on **Show in sidebar** there.
2. Fill in the questionnaire. Only write **where** passwords are stored.
3. Check rooms, devices and automations. Hide what is private.
4. Open a preview, read it, then save. HTML and PDF are also stored in
   `/share/ha-handover`.

The language follows Home Assistant. You can choose another one for the folder
in the questionnaire.

**The folder is a snapshot.** Create and print it again after larger changes.

**Private automations:** some automations reveal more than others should know, such as
reminders to take medicine. The label `private` or `privat` keeps an automation out of every folder.
`critical`, `important` or `security` moves it to the top.

**Names:** residents are recognised by their entry under **People**. Add everyone else
in the questionnaire under "Other names to hide".

**Backups:** your answers are part of the add-on's data and included in Home
Assistant backups.

## Options

`log_level` sets how much detail the log contains: `debug`, `info` (default),
`warning` or `error`. Use `debug` only while you look for a problem. Restart the
app after a change.

## Permissions

| Permission | Why |
| --- | --- |
| Home Assistant API (`homeassistant_api`) | Reads rooms, devices, automations, integrations and backup dates. Home Assistant has no read-only version of this permission. The app only sends read commands. |
| Supervisor API (`hassio_api`, role `default`) | Reads the names and versions of the installed apps. |
| Shared folder (`share`, read and write) | Stores finished folders in `/share/ha-handover`. |
| Ingress | Opens the app inside Home Assistant, which handles the login. Once switched on, the sidebar entry is only visible to administrators. |

The app sends nothing to outside services.

## Limits

- Experimental. Read every folder before you print it or pass it on.
- The password filter matches patterns and can miss something, for example
  "router password Summer!". Never write a password into the questionnaire.
- Of the devices UniFi finds in the network, only access points, switches and gateways are
  listed. Other network integrations may still list computers and phones. Hide them on the
  review page.
- Saved folders are not encrypted. Other apps with access to `/share`, such as a
  Samba share, can read them.
- "Without server" is an estimate. Switch the server off once and test what matters.
- Texts for automations without a description are derived from trigger and action.
  They can be incomplete, and templates are not explained.
- Home Assistant OS or a supervised installation on `amd64` or `aarch64` only.

## Help

Look at the **Log** tab first. Then open an issue:
<https://github.com/3DJupp/ha-handover/issues>. Never attach a real folder, a
filled-in questionnaire or a password. The example home is enough to show a problem.

## License

MIT, copyright 2026 3DJupp.
<https://github.com/3DJupp/ha-handover/blob/main/LICENSE>
