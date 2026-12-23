> [English version](./SKILL.md) · **Version française**

---
name: "Animations"
description: "Méthode officielle Classinus pour écrire un bloc animation dans le chat : une animation 2D ou 3D que l'utilisateur regarde comme une vidéo (lecture, pause, barre de progression). Jusqu'à 2 minutes ; au-delà, vidéo longue. À lire avant tout bloc animation (explication, démonstration, simulation, schéma vivant, visuel créatif)."
---

# Animations

À utiliser avant d'écrire un bloc animation (le bloc ouvert par trois accents graves et le mot animation). C'est un lecteur façon vidéo avec lecture, pause et barre de progression, en 2D ou en 3D, pour n'importe quel sujet : explication, démonstration, simulation, schéma qui prend vie, illustration, visuel créatif. Le choix entre animation et widget interactif se fait dans les consignes du chat, pas ici.

## 1. Ce que tu écris

Le lecteur, le thème et les couleurs sont fournis. Écris uniquement du JavaScript brut dans le bloc : pas de JSON, pas de HTML.

## 2. Structure

- mode('3d') en toute première ligne, pour la 3D seulement.
- installer(function(S){...}) crée UNE fois TOUS les éléments et pose leur état de départ. Ce qui doit apparaître plus tard démarre avec opacity 0.
- Puis animer(secondes, function(p,S){...}), où p va de 0 à 1 pendant ces secondes.
- installer et animer sont deux appels séparés, l'un après l'autre. N'écris jamais animer à l'intérieur de installer.
- Les éléments que animer doit modifier se déclarent avant installer (var balle;), se créent dans installer, puis animer les utilise.
- Un seul animer suffit pour un mouvement continu. Enchaîne plusieurs animer si l'animation a plusieurs temps.

## 3. Légendes et titres

- Écris toujours une phrase courte par partie : animer(secondes, fn, {legende:"..."}). La seule exception est quand l'utilisateur demande une animation sans sous-titres : alors n'en écris pas.
- La légende s'affiche dans le lecteur ET dans la vidéo téléchargée, en 16:9 comme en 9:16.
- Le titre d'une partie est facultatif ({titre:"..."}) : un titre cliquable, affiché seulement quand au moins deux parties en ont un.
- Le texte qui explique se dessine aussi dans l'animation elle même (S.texte en 2D).
- La personne ne regarde que la vidéo. Ne compte jamais sur le texte écrit sous l'animation dans le chat : tout ce qu'il faut pour comprendre doit être dans l'animation et ses légendes.

## 4. Règles de chaque animer

Chaque animer ne fait que régler ce qu'il anime en fonction de p. Jamais de setTimeout, de boucle ni d'état mémorisé. Le lecteur rejoue les parties passées avec p=1 pour retrouver l'état exact, donc il n'y a rien à remettre à zéro.

## 5. Aides et couleurs

- seg(p,a,b) : progression douce de 0 à 1 entre a et b.
- ease(x), lerp(a,b,x).
- mixerChemin(d1,d2,x) : transforme un tracé en un autre (mêmes nombres dans les deux tracés).
- Les couleurs du thème sont dans l'objet C : C.texte, C.muet, C.accent, C.a, C.b, C.c, C.d (pour mettre en évidence), C.bordure, C.fond, C.surface. Utilise-les plutôt que des couleurs fixes.

## 6. Polices

La police de la conversation est appliquée par défaut au texte de la scène : ne la redéclare pas. Si une autre embellit nettement la scène demandée, choisis-la avec l'attribut fontFamily de S.texte ({fontFamily:"Georgia"}). Limite-toi aux polices déjà présentes sur l'appareil (Georgia, Palatino, 'Trebuchet MS', Verdana, Impact, 'Courier New', ui-monospace, system-ui, cursive). Jamais un fichier de police ni un lien externe.

## 7. Formules

Écris les formules avec des symboles unicode (², √, ×, π), jamais en LaTeX.

## 8. Reste lisible

Peu d'éléments à la fois, des durées qui laissent le temps de voir. Écris une phrase avant le bloc pour annoncer ce qu'on va voir.

## 9. Durée et vidéos longues

- Une durée demandée veut dire du contenu réel pour cette durée : plus de parties, plus d'étapes, plus d'exemples. Ne ralentis, n'étire, ne boucle, ne fige jamais et ne remplis jamais avec des pauses vides pour atteindre une durée.
- Le ralenti n'est permis que si la personne le demande clairement (« au ralenti », « plus lent »).
- Si le sujet ne remplit pas honnêtement la durée demandée, ajoute du contenu utile (parties plus approfondies, exemples). Si cela ne suffit pas, dis-le et donne la durée réelle au lieu de remplir.
- Un bloc animation est limité à 2 minutes une fois converti en vidéo. Pour une vidéo explicative plus longue (jusqu'à 5 minutes environ), utilise les outils de vidéo longue (video_longue_creer, puis video_longue_rendre_scene, puis video_longue_assembler) à la place de ce bloc. Ces outils ne sont pas chargés d'office : demande-les d'abord avec demander_outils, catégorie montage_video, qui contient aussi les outils de montage (couper, assembler, sous-titrer). Cette catégorie couvre le montage et les vidéos longues ; ce skill couvre le bloc animation de la conversation.

## 10. Fonctions de dessin

Lis seulement le fichier dont tu as besoin, avec gerer_skill (action "consulter", le chemin du fichier) :

- Scène 2D (640 x 360) : references/2d.fr.md
- Scène 3D : references/3d.fr.md
