# Changelog

## 0.3.2

- Fixed: the page for rooms, devices and automations could not be saved in large
  homes. The message was "Maximum number of form fields 1000 exceeded".
- Fixed: channels, phases and firewall rules that Home Assistant stores as part of
  another device were listed as devices of their own.
- Fixed: computers and phones that UniFi finds in the network were listed as devices.
- Vehicle identification numbers in names taken from Home Assistant are removed.
- The folder no longer claims to contain no passwords. It says that passwords do not
  belong in it.
- Documentation: the sidebar entry has to be switched on after the installation.

## 0.3.1

- Fixed: text in the fields was small enough for iPhones to zoom in when a field is
  tapped. All fields now have the same, larger text size.
- Logo without the white box on dark backgrounds.
- Documentation: options, permissions, limits, help and license.
- MIT license.
- English example home and emergency folder.

## 0.3.0

- The secret filter recognises many more ways to write a password or PIN, for
  example "Tresorcode 4711" or "The password for the router is ...".
- It also notices a secret whose label is in the field next to it.
- Fixed: hidden devices and rooms were still named in the texts of automations.
- The emergency overview fits on the first page, no more almost empty second page.
- Questionnaire and review page: fields line up in even rows, labels are short and
  the explanation stands below the field.
- Icon and logo.

## 0.2.0

- Works for any home: device facts come from Home Assistant itself.
- German and English.
- Questionnaire as a form. It starts empty, nothing invented is printed.
- Review page to hide or correct rooms, devices and automations.
- Preview before saving.
- The secret filter now covers the questionnaire as well.
- The sale folder no longer contains resident names from the questionnaire.
- Fixed: the add-on could not be built from the repository.
- Fixed: rooms without a floor and devices without a room were missing.
- Fixed: the list of apps stayed empty and showed updates that did not exist.

Questionnaires from the 0.1 prototype have a different structure and are not
imported. The old file is left untouched.

## 0.1.0

- Prototype.
