/*
  Textes de la page Abonnements : les reperes de noms de modeles passent des anciens noms de palier au groupe
  (16/12/2026, demande de Bourama). ETAPE 2 SUR 3, A LANCER APRES le deploiement du nouveau serveur.

  Avant : {modeles:ultra}, {modeles:max}, {modeles:premium}, {modeles:pro}, {modeles:essentiel}.
  Apres : {modeles:groupe_1} (Elite), {modeles:groupe_2} (Puissant), {modeles:groupe_3} (Avance),
          {modeles:groupe_4} (Standard), {modeles:groupe_5} (Basique).
  Le serveur remplit chaque repere avec les vrais modeles du groupe (core/liste_attente.py).

  Ne pas lancer avant le deploiement : l'ancien serveur ne connait pas ces reperes et les afficherait tels quels.
  Retire aussi palier_nom_essentiel, remplace par palier_nom_free (etape 1).
  Relancer ce fichier est sans danger.
*/

update public.textes_modeles_llm
set texte = replace(replace(replace(replace(replace(texte,
      '{modeles:ultra}', '{modeles:groupe_1}'),
      '{modeles:max}', '{modeles:groupe_2}'),
      '{modeles:premium}', '{modeles:groupe_3}'),
      '{modeles:pro}', '{modeles:groupe_4}'),
      '{modeles:essentiel}', '{modeles:groupe_5}'),
    updated_at = now()
where texte like '%{modeles:%';

delete from public.textes_modeles_llm where cle = 'palier_nom_essentiel';
