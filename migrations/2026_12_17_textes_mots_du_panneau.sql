/*
  Page Abonnements : les mots des groupes de modeles deviennent ceux du panneau (17/12/2026, demande de Bourama).
  Elite, Puissant, Avance, Standard, Basique (cles puissance_groupe_<n>). Relancer ce fichier est sans danger.
*/

update public.textes_modeles_llm
set texte = replace(replace(replace(replace(replace(replace(replace(texte, 'Modèles haut de gamme, milieu de gamme et légers', 'Modèles Puissant, Avancé et Standard'), 'Modèles élite', 'Modèles Élite'), 'Très bon marché, hors crédit', 'Basique, hors crédit'), 'modèle très bon marché', 'modèle Basique'), 'Haut de gamme', 'Puissant'), 'Milieu de gamme', 'Avancé'), 'Légers', 'Standard'),
    updated_at = now()
where langue = 'fr' and cle like 'attente\_%' and texte <> replace(replace(replace(replace(replace(replace(replace(texte, 'Modèles haut de gamme, milieu de gamme et légers', 'Modèles Puissant, Avancé et Standard'), 'Modèles élite', 'Modèles Élite'), 'Très bon marché, hors crédit', 'Basique, hors crédit'), 'modèle très bon marché', 'modèle Basique'), 'Haut de gamme', 'Puissant'), 'Milieu de gamme', 'Avancé'), 'Légers', 'Standard');

update public.textes_modeles_llm
set texte = replace(replace(replace(replace(replace(replace(texte, 'High end, mid range and light models', 'Powerful, Advanced and Standard models'), 'Very low cost, outside your credit', 'Basic, outside your credit'), 'a very low cost model', 'a Basic model'), 'High end', 'Powerful'), 'Mid range', 'Advanced'), 'Light', 'Standard'),
    updated_at = now()
where langue = 'en' and cle like 'attente\_%' and texte <> replace(replace(replace(replace(replace(replace(texte, 'High end, mid range and light models', 'Powerful, Advanced and Standard models'), 'Very low cost, outside your credit', 'Basic, outside your credit'), 'a very low cost model', 'a Basic model'), 'High end', 'Powerful'), 'Mid range', 'Advanced'), 'Light', 'Standard');
