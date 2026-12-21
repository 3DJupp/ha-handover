# HA Handover as a generic add-on: design

Approved in conversation on 2026-12-21.

**Why:** any Home Assistant user should be able to install this and hand their
home over to family, a house sitter, a buyer or the next administrator.
The prototype was tailored to one household.

**Goals**
- Install from the repository URL, open, use. No token, no YAML.
- Guided questionnaire that starts empty. Home Assistant pre-fills prompts it can
  justify. Unanswered items print as "to be filled in", never as sample data.
- German and English, chosen from the Home Assistant language. More languages by
  adding one file.
- Device facts come from Home Assistant's integration manifests, refined by a
  small table, correctable by the user per device.
- Every output passes the secret filter, questionnaire included. A preview shows
  the folder before it is saved.
- Tests with invented homes, and an automatic test build of the add-on.

**Non-goals:** change report, reminders, other sources (router, NAS).
**Anti-goals:** a wrong instruction in an emergency folder; a password on paper;
writing anything to Home Assistant.

**Approaches**
1. *Rework the add-on* (picked): PDF needs system packages only an add-on
   reliably brings; the sidebar and login come for free.
2. HACS integration: also works without Supervisor, but PDF creation is fragile.
3. Hosted web app: rejected, the data must stay local.

**Decisions**
- The engine lives inside the add-on folder, so nothing has to be copied.
- In the questionnaire, passwords, keys and PINs are removed. Addresses the user
  typed on purpose (IP, e-mail) stay, except in the sale folder.
- The sale folder replaces resident names everywhere.
- Repository content is in English; the interface is translated.
- Git history is not rewritten without asking.
