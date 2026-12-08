# Classinus repositories: roles and links

[English version] · [Français](REPOSITORIES.fr.md)

This page tells a reader which Classinus repository does what, and how the repositories are connected.

## Place in the Classinus ecosystem

State on 7 December 2026. All repositories listed here are under `github.com/granink`. Some code and workflows still use the former owner name `petitboura`; GitHub redirects those addresses to `granink` (checked on 7 December 2026). Only what is written in the repositories is stated here: where a role or a link is not documented, the table says so.

**This repository:** The FastAPI API behind Classinus: AI engines, tools, document processing and MCP services. It also contains the sealed-box service (`boites_service`) used for code execution and the browser tool.

| Repository | Role | Links with the others |
|---|---|---|
| `classinus-frontend` | The Classinus interface (Next.js 14, React 18, TypeScript). The same code base is used for the website, the Android and iOS apps (Capacitor) and the Windows app (Electron). | Calls `classinus-backend` (variable `NEXT_PUBLIC_API_URL`) and Supabase. Its workflow `ota.yml` publishes the Android over-the-air updates in `classinus-updates` on each push to `main`. Its workflow `publier-pc.yml` publishes the Windows installers in `classinus-updates-pc` when a `pc-vX.Y.Z` tag is pushed, and fetches `class-tech` to embed the phone relay in the installer. |
| `classinus-backend` | The FastAPI API behind Classinus: AI engines, tools, document processing and MCP services. It also contains the sealed-box service (`boites_service`) used for code execution and the browser tool. | Used by `classinus-frontend`, by `maame-frontend` and by `thonny-classinus`. The Thonny-specific instructions given to the AI live here, in `core/consignes_thonny.txt`. |
| `classinus-mobile` | Historical reference: the original native Android (Kotlin) and iOS (Swift) projects. Most capabilities were migrated to Capacitor plugins in `classinus-frontend` (status recorded on 26 August 2026). The code does not prove that a feature is deployed today. | Its capabilities now live mostly in `classinus-frontend`. |
| `classinus-updates` | Serves the over-the-air updates of the Android app: a `latest.json` file and one `bundle.zip` release per version. It contains no source code. | Filled automatically by the workflow `ota.yml` of `classinus-frontend`. Independent from `classinus-updates-pc`. Nothing is edited by hand here. |
| `classinus-updates-pc` | Hosts the Windows installers of the Classinus PC app (`Classinus-Setup-X.Y.Z.exe`) and the description files read by electron-updater. It contains no source code. | Filled automatically by the workflow `publier-pc.yml` of `classinus-frontend`. Independent from `classinus-updates`. Nothing is edited by hand here. |
| `thonny-classinus` | A Thonny plugin that adds a Classinus panel to the right of the editor, so a student can ask Classinus about their code and errors. | Talks to the Classinus server (`CLASSINUS_BACKEND_URL`) and to the sign-in service (`CLASSINUS_SUPABASE_URL`). The server adds the Thonny instructions itself (`core/consignes_thonny.txt` in `classinus-backend`). |
| `class-tech` | Intelligent technical diagnostics, starting with phones and then PCs, powered by an AI model. Its README states that the repository is under construction. | The workflow `publier-pc.yml` of `classinus-frontend` fetches this repository and runs its `relais/construire_exe.py` script to embed the phone relay in the Windows installer. Its other links with Classinus are not documented yet. |
| `maame-frontend` | Maame, a voice assistant in Bambara (installable web app) served at maame.classinus.com. It was split from `classinus-frontend` on 6 December 2026. | Uses `classinus-backend` and the Supabase project of Classinus. Its chat components are copies of those of `classinus-frontend`, so a fix made there does not arrive here by itself. |
| classinus-docs (private) | Private repository for the internal documentation of Classinus: work registers, session notes, archived originals and the migration inventory. Not readable by the public. | Receives the internal documents moved out of the repositories above. |
| classinus-update (without the final s) | A fork of `classinus-updates`. Its role is not documented. | Unknown. |
| the four `-ancien-fork` repositories | Forks of `classinus-backend`, `classinus-frontend`, `classinus-updates` and `thonny-classinus`, described in the migration inventory as historical snapshots. Their current use is not documented. | Unknown. |
