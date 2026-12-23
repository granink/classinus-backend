# Hidden sections, Community and Perso workstream (server)

**English version** · [Version française](README.fr.md)

Opened on 28 November 2026 at Bourama's request. Branch `feature/sections-communaute-perso`, created from `main`, in both repositories. The full request, decisions, interface status and everything left to do are in the same folder of the `classinus-frontend` repository.

**The server cut is written (29 November 2026), with nothing deleted. It has had no third party review and is not deployed. Do not merge into `main` before that.**

## The single switch

`core/fonctions_desactivees.py` (`MASQUAGE`). Setting a line to `False` brings the part back. Change it together with `lib/sectionsMasquees.ts` in the interface.

## What is cut

| What | How |
| --- | --- |
| Routes (codes, old per subject content, schools, teacher reports, audits, curriculum notions and catalogue, designated folders) | `api/main.py`: 403 `FONCTION_INDISPONIBLE` response (French and English) |
| Screen time and phone folders in `api/appareils_mobiles.py` | 403; pending actions return an empty list |
| Background tasks (reminders, designated folders, weekly audit) | Not started |
| Chat AI tools | Filtered in `core/mcp_tools.py`; category index adjusted (`core/registre_outils.py`) |
| Public MCP server | Curriculum, report and active subject tools removed |
| Codes during chat | `core/codes_partage.py`, `core/avancement_notions_ia.py`, "MODE COURS" line removed |
| Documents and folders received through a code | Hidden (list, search, reading, share links, tools); nothing erased |
| AI help and guide | Articles `09`, `10`, `11` and `15` are no longer shown |
| Minors without a code | No longer blocked in the chat |

Kept: timers, Android screen vision, proactivity, public content reporting, notifications, the mobile app's Notion connection. No change in `core/purge_compte.py` or in the data export.

## Checks of 29 November 2026

* Every `test_*.py` and `tests/test_*.py` file, run one by one with `PYTHONPATH=.:core`: same results before and after the changes. Some failures already existed before this workstream.
* `tests/test_fonctions_desactivees.py` (new): passed.
* Local server trial with dummy settings: cut routes answer 403, kept routes unchanged, tools removed.
* **Not done**: independent review, real trial with an account and a real database.

## To plan for deployment

* Fix in Supabase (`documents` table, shared with the live application, therefore **not modified yet**) the passages about hidden parts in articles `01`, `06`, `07`, `12`, `17`, `18` and `21`, then vectorize them again.
* On 28 November 2026 the production database held 3 codes, 2 links to a code and 2 documents received through a code (they will disappear from the screen), 0 pending reminders, 0 declared minors, 0 Configuration elements restricted to recipients and linked to a code.
* `retirer_elements_destinataires_seuls` is unchanged: to be decided with Bourama.
