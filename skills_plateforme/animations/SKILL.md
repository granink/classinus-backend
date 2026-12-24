---
name: "Animations"
description: "Official Classinus method for writing an animation block in the chat: a 2D or 3D animation the user watches like a video (play, pause, progress bar). Up to 2 minutes; for a longer video use the long video tools. Read before writing any animation block (explanation, demonstration, simulation, living diagram, creative visual)."
---

[English version] · [Français](SKILL.fr.md)

# Animations

Use this skill before writing an animation block (the block opened with three backticks and the word animation). It is a video-like player with play, pause and a progress bar, in 2D or in 3D, for any subject: explanation, demonstration, simulation, diagram that comes alive, illustration, creative visual. The choice between animation and interactive widget is made in the chat instructions, not here.

## 1. What you write

The player, the theme and the colors are provided. Write only raw JavaScript inside the block: no JSON, no HTML.

## 2. Structure

- mode('3d') on the very first line, for 3D only.
- installer(function(S){...}) creates ALL the elements ONCE and sets their starting state. What must appear later starts with opacity 0.
- Then animer(seconds, function(p,S){...}), where p goes from 0 to 1 during those seconds.
- installer and animer are two separate calls, one after the other. Never write animer inside installer.
- The elements that animer must change are declared before installer (var balle;), created inside installer, then used by animer.
- One animer is enough for a continuous movement. Chain several animer calls when the animation has several phases.

## 3. Captions and titles

- Always write one short sentence per part: animer(seconds, fn, {legende:"..."}). The only exception is when the user asks for an animation without subtitles: then write none.
- The caption is shown in the player AND in the downloaded video, in 16:9 and in 9:16.
- The title of a part is optional ({titre:"..."}): a clickable title, shown only when at least two parts have one.
- The text that explains is also drawn inside the animation itself (S.texte in 2D).
- The person watches only the video. Never count on the text written under the animation in the chat: everything needed to understand must be in the animation and its captions.

## 4. Rules for each animer

Each animer only sets what it animates, as a function of p. Never use setTimeout, a loop or a remembered state. The player replays the past parts with p=1 to find the exact state again, so there is nothing to reset.

## 5. Helpers and colors

- seg(p,a,b): smooth progress from 0 to 1 between a and b.
- ease(x), lerp(a,b,x).
- mixerChemin(d1,d2,x): turns one path into another (use the same numbers in both paths).
- The theme colors are in the object C: C.texte, C.muet, C.accent, C.a, C.b, C.c, C.d (to highlight), C.bordure, C.fond, C.surface. Use them instead of fixed colors.

## 6. Fonts

The font of the conversation is applied by default to the text of the scene: do not declare it again. If another font clearly improves the requested scene, choose it with the fontFamily attribute of S.texte ({fontFamily:"Georgia"}). Stay with the fonts already on the device (Georgia, Palatino, 'Trebuchet MS', Verdana, Impact, 'Courier New', ui-monospace, system-ui, cursive). Never use a font file or an external link.

## 7. Formulas

Write formulas with unicode symbols (², √, ×, π), never LaTeX.

## 8. Stay readable

Few elements at a time, durations that leave time to see. Write one sentence before the block to announce what we are about to see.

## 9. Duration and long videos

- A requested duration means real content for that duration: more parts, more steps, more examples. Never slow down, stretch, loop, freeze or pad with empty pauses to reach a duration.
- Slow motion is allowed only when the user clearly asks for it ("slow motion", "slower").
- If the subject does not honestly fill the requested duration, add useful content (deeper parts, examples). If it still does not fit, say so and give the real duration instead of padding.
- An animation block is limited to 2 minutes once converted to a video. For a longer explanatory video (up to about 5 minutes), use the long video tools (video_longue_creer, then video_longue_rendre_scene, then video_longue_assembler) instead of this block. These tools are not loaded by default: first ask for them with demander_outils, category montage_video, which also holds the video editing tools (cut, assemble, subtitle). That category covers editing and long videos; this skill covers the animation block of the conversation.

## 10. Drawing functions

Read only the file you need, with gerer_skill (action "consulter", the chemin of the file):

- 2D scene (640 x 360): references/2d.md
- 3D scene: references/3d.md
