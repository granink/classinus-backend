-- Index de la clé étrangère des signalements vers les produits publics.
-- Évite un scan complet des signalements lors d'un retrait ou d'une suppression de produit.
create index if not exists signalements_bibliotheque_produit_public_id_idx
on public.signalements_bibliotheque (produit_public_id)
where produit_public_id is not null;
