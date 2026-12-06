/*
  Classinus : sites publiés (06/12/2026, demande de Bourama).

  Un site publié depuis le workspace d'une conversation se met maintenant à jour tout seul au même lien : le partage
  retient la conversation et la page d'origine, pour que le serveur republie la page dès que les fichiers du workspace
  changent. La mise à jour est datée.

  source_conversation_id, source_chemin : conversation et page .html du workspace d'où le site a été publié. Vides pour
    un widget, une animation ou un dessin partagé depuis le chat.
  mis_a_jour_a : dernière fois que le code du lien a été remplacé.
*/

alter table public.partages_visuels
  add column if not exists source_conversation_id text,
  add column if not exists source_chemin text,
  add column if not exists mis_a_jour_a timestamptz;

create index if not exists idx_partages_visuels_source
  on public.partages_visuels (user_id, source_conversation_id)
  where retire_a is null and source_conversation_id is not null;
