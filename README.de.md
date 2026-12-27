<p align="center"><img src="docs/images/logo.png" alt="HA Handover" width="250"></p>

# HA Handover

Eine Home-Assistant-App (Add-on), die eine druckbare Übergabemappe erstellt: für
die Familie im Notfall, die Urlaubsvertretung, Käufer oder die nächste
Administration.

[![CI](https://github.com/3DJupp/ha-handover/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/3DJupp/ha-handover/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/3DJupp/ha-handover?include_prereleases)](https://github.com/3DJupp/ha-handover/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/3djupp)

[English version, more detailed](README.md)

In der Mappe steht, **wo** Zugangsdaten liegen, nie die Zugangsdaten selbst.

> [!WARNING]
> **Experimentell.** Lies jede Mappe, bevor du sie druckst oder weitergibst.
>
> - Der Passwortfilter arbeitet mit Mustern und kann etwas übersehen. Trage
>   Passwörter gar nicht erst in den Fragebogen ein.
> - Teile des Codes sind mit Hilfe von KI (Claude) entstanden.

## Installieren

[![Repository zu meinem Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2F3DJupp%2Fha-handover)

1. Knopf oben benutzen. Oder **Einstellungen > Apps** öffnen, dort im App-Store
   im Menü **Repositories** wählen und `https://github.com/3DJupp/ha-handover`
   eintragen. Ältere Versionen sagen "Add-ons" statt "Apps".
2. **HA Handover** installieren, starten und **Benutzeroberfläche öffnen** wählen. Für
   einen festen Platz dort **In Seitenleiste anzeigen** einschalten.

Nötig ist Home Assistant OS oder eine Supervised-Installation. Die erste
Installation dauert einige Minuten, weil das Image auf deinem Gerät gebaut wird.

## Benutzen

Alle Bilder zeigen ein erfundenes Haus.

1. **Fragebogen ausfüllen.** Was offen bleibt, wird auch so gedruckt.

   ![Fragebogen](docs/images/questionnaire-de.png)

2. **Räume, Geräte und Automationen prüfen.** Privates ausblenden, Einschätzungen
   korrigieren.

   ![Geräteprüfung](docs/images/review-de.png)

3. **Vorschau ansehen und speichern**, als HTML und PDF, auch in `/share/ha-handover`.

   <img src="docs/images/folder-de.png" alt="Seite 1 der Notfallmappe" width="560">

Es gibt vier Mappen: Notfall, Urlaubsvertretung, Verkauf und Technik. Fertige
Beispiele liegen in [`examples/`](examples), etwa die
[Notfallmappe (PDF)](examples/emergency-de.pdf).

## Datenschutz

- Läuft lokal. Kein Upload, keine Telemetrie, keine Änderungen an Home Assistant.
- Bewohner werden in Namen aus Home Assistant zu "Bewohner 1, 2 ...". Was du selbst
  eintippst, behält Namen und Adressen, außer in der Mappe für den Verkauf.
- Automationen können Privates verraten, zum Beispiel Erinnerungen an Medikamente.
  Mit dem Label `privat` erscheinen sie nie.
- "Ohne Server" ist eine Schätzung. Teste Wichtiges, indem du den Server einmal
  ausschaltest.

## Unterstützung

Fehler und Wünsche bitte als [Issue](https://github.com/3DJupp/ha-handover/issues),
gern auch auf Deutsch. Lade nie eine echte Mappe oder ein Passwort hoch.
Das hier ist ein Hobbyprojekt. Wenn es dir hilft, freue ich mich über einen Kaffee:

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/3djupp)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-3djupp-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/3djupp)

## Lizenz

[MIT](LICENSE)
