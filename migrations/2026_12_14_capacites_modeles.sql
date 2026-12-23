/*
14/12/2026, demande de Bourama : savoir ce que sait faire chaque modele du selecteur (voir les
images, voir les videos, entendre l'audio, appeler des outils) pour envoyer chaque media a un modele
capable de le lire. Gemini reste le lecteur de secours quand le modele choisi ne sait pas.

Regle : les capacites d'un modele sont toujours verifiees AVANT son ajout (script
scripts/verifier_capacites_modele.py, qui ecrit la ligne SQL a coller dans la migration d'ajout).

Valeurs : true = verifie, sait faire. false = verifie, ne sait pas faire. NULL = pas encore verifie.
Un modele non verifie est traite comme ne sachant pas : le backend ne change donc rien pour lui
(Gemini lit le media, l'ancienne regle des outils s'applique). Rien ne casse tant que la colonne
est vide, et le script peut etre rejoue sans risque (IF NOT EXISTS).

Appliquee d'abord sur Clovis-staging. La production vient apres validation de Bourama.
*/

ALTER TABLE public.modeles_llm ADD COLUMN IF NOT EXISTS voit_images boolean;
ALTER TABLE public.modeles_llm ADD COLUMN IF NOT EXISTS voit_videos boolean;
ALTER TABLE public.modeles_llm ADD COLUMN IF NOT EXISTS entend_audio boolean;
ALTER TABLE public.modeles_llm ADD COLUMN IF NOT EXISTS appelle_outils boolean;
ALTER TABLE public.modeles_llm ADD COLUMN IF NOT EXISTS capacites_verifiees_le timestamptz;

COMMENT ON COLUMN public.modeles_llm.voit_images IS 'true = le modele lit une image envoyee directement (verifie). false = non. NULL = pas verifie, Gemini lit alors l''image.';
COMMENT ON COLUMN public.modeles_llm.voit_videos IS 'true = le modele lit une video envoyee directement (verifie). false = non. NULL = pas verifie, Gemini lit alors la video.';
COMMENT ON COLUMN public.modeles_llm.entend_audio IS 'true = le modele entend un audio envoye directement (verifie). false = non. NULL = pas verifie, Gemini ou la transcription le lit alors.';
COMMENT ON COLUMN public.modeles_llm.appelle_outils IS 'true = le modele appelle des outils (verifie). false = non. NULL = pas verifie, l''ancienne regle du code s''applique.';
COMMENT ON COLUMN public.modeles_llm.capacites_verifiees_le IS 'Date de la derniere verification des quatre capacites par scripts/verifier_capacites_modele.py. NULL = jamais verifie.';
