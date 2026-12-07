# Confidentiality audit, points 14 to 16

[English version] · [Français](README.fr.md)

Worksite register of the branch `fix/audit-confidentialite`. To delete from the branch before it is merged (rule of `CLAUDE.md`).

State on 7 December 2026.

## Done on this branch

- Point 14, public repository: the owner's e-mail address and account identifier removed from two migrations, a test file and a comment; a Vercel account name removed from a comment in `api/main.py`. Guard test in `tests/test_audit_confidentialite.py`. New section "Public repository" in `docs/DONNEES_ET_SECURITE.md`.
- Point 15, data sent to AI providers: checked that no adapter sends an account identifier or an e-mail address, and added a test that keeps it so. Data flows documented in `docs/DONNEES_ET_SECURITE.md`.
- Point 16, account deletion: the real production schema was compared with the purge (read only). Two tables were missing from the purge and are now added: `contenus_par_matiere.enseignant_id` and `sauvegarde_avant_recuperation_20261115.user_id`. The model access list `acces_anticipe_modeles` is now purged by e-mail address, like `deblocages_modeles`. A test compares the migrations with the purge.

## Decisions kept, with their reason

- Text sent to providers is not pseudonymized: the conversation and the memory are the product.
- The purge stays step by step and best effort: one failing table must not block the account deletion.
- `journal_actions` is kept on purpose (security).
- `signalements_bibliotheque.plaignant_email` is not purged: the column is mandatory and the rows are copyright complaints.

## Waiting for the project owner

- Privacy policy (table `contenu_legal`, key `confidentialite`, edited by hand in Supabase): it does not mention the kept action journal. Suggested sentence: "For security, we keep a journal of sensitive actions. When an account is deleted, the journal is no longer linked to it, and the deletion line keeps the e-mail address."
- Make the repository private or keep it public.
- Rewrite the Git history to remove the old values, or accept that they stay in it.
- Age of the people using the service, provider settings (no training, retention, agreements), providers listed in the privacy policy.
- Database: adding `ON DELETE CASCADE` links to the tables that have none would make the deletion atomic. It changes the production database, so it is not done here.
- The two new purged tables are not in the data export (`exporter_mes_donnees`): the first is empty, the second is a one time backup.
