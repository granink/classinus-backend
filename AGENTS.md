# Règles strictes, à lire avant de toucher à quoi que ce soit

Ce fichier est pour tout assistant ou outil qui travaille sur ce dépôt (Claude, Codex, Cursor, Copilot, ou une personne).

1. Lire en entier le bloc « À LIRE EN PREMIER » en tête de `CLAUDE.fr.md`, avant la moindre modification.
2. Lancer `python scripts/verifier_regles.py` pour voir l'état réel du dépôt.
3. Interdit de pousser, de fusionner, de livrer ou de répondre « c'est fait » tant qu'une règle n'est pas respectée. Ce n'est pas une question à poser : on corrige.
4. Seul le message `LIVRAISON AUTORISÉE` de `python scripts/avant_de_livrer.py` permet de dire qu'un travail est terminé.
5. Les règles ne s'assouplissent jamais : on ne modifie pas le contrôle ni ses chiffres de base pour faire passer un travail.
6. Rien n'entre dans `main` sans le contrôle « Règles strictes » vert, pour tout le monde, propriétaire compris.

English: read the "À LIRE EN PREMIER" block at the top of `CLAUDE.md` before touching anything, run `python scripts/avant_de_livrer.py`, and never deliver or say a job is done while a rule is broken.
