# Current work register

[English version] · [Français](README.fr.md)

This folder contains work that has not yet been confirmed complete by the project owner. It is a coordination register, not a product feature list.

> **Important:** the entries are notes from earlier work sessions. Their status may have changed. Before resuming an item, inspect the current branch, current code, tests, and deployment. A note in this file is not proof that a feature is available to users.

## Working rules

1. Explain technical work in clear language and avoid unnecessary jargon.
2. Do not guess when a product decision or acceptance criterion is missing. Record the uncertainty explicitly.
3. Treat summaries as historical context. Check the actual repository and branch before relying on them.
4. Use the product name **Classinus** in user-facing text. Keep code identifiers unchanged.
5. Remove a work folder from this register only after its result has been merged and verified by the project owner.
6. Delete a work branch only after its changes have been merged and the result has been verified. If deletion is blocked, record the branch in `branches-a-supprimer/`.

## What counts as a work item?

A work item is a multi-step change that has not yet been merged or accepted. A merged item awaiting the project owner's review remains open until that review is complete.

## Folder structure

- One folder per work item, named in lowercase with hyphens.
- Each folder has a `RESUME.md` file with the goal, current status, affected repositories, branches, completed work, and open questions.
- `_modele/RESUME.md` is the template for new items.

## Current entries

- [Model input cost: prompt cache](cache-prompt-cout-entree/RESUME.md): earlier notes say two fixes were merged into `main` on 1 December, with production verification still pending. The notes also refer to a phase-one branch named `feat/journal-outils-paliers`; that branch was not present in the branch listing checked on 6 December. Verify the actual remaining code before resuming this item.
- [Tool permissions: allow, ask, block](permissions-outils/RESUME.md): the original note refers to `feat/permissions-outils`, which was not present in the branch listing checked on 6 December. A different branch, `feat/permissions-outils-sur-main`, exists; do not assume it is the same work without comparing its changes.
- [Bambara page: image and video search](page-bambara-visuels/RESUME.md): the notes describe work in `staging`. Do not present it as part of the production code without verifying its presence in `main` and in the deployed app.
- [The conversation should not wait before sending the question to the model](chat-ne-rien-attendre-avant-la-question/RESUME.md): the notes describe work performed directly on `main` from 2 December and list remaining groups and checks. Revalidate the current code and tests before claiming the work is complete.
- [Published sites](sites-publies/RESUME.md): the 6 December note records backend changes on `main`, including publication updates when workspace files change. It records the database migration as applied in production, but that live database state was not independently verified in this audit. The related tests are present in the repository but were not run here.
- [Source citations in conversation text](sources-puces-citations/RESUME.md): the 5 December note records server-side changes in `main`; production behavior still awaits the project owner's verification. The existence of the source prompt and helper code is not proof of a successful live citation flow.
- [Security audit fixes](correctifs-audit-securite/RESUME.md): fixes for the first six points of the 7 December repository audit (encrypted OAuth tokens, Row Level Security guaranteed, Docker socket proxy, security headers, signed updates). Code and Supabase migration done; the encryption key still has to be set on Railway and the box service redeployed.

## Source of truth

The current implementation is the code on the branch being inspected, supported by tests and configuration. This register only helps locate unfinished or owner-review work. It must not be used by itself to claim that a product feature is enabled.
