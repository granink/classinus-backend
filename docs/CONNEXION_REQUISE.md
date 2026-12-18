# Sign-in required in the chat

[English version] · [Français](CONNEXION_REQUISE.fr.md)

Two cases where Classinus must say clearly that a sign-in is needed, instead of answering as if nothing were wrong.

## 1. The session no longer exists

Example: the person signs out from another device. The browser still sends its old token.

- `api/auth.py`: `utilisateur_optionnel` still returns `None`, but notes on the request when Supabase explicitly refused the token (statuses 400, 401, 403, or a missing session). The dependency `session_refusee_par_supabase` exposes that fact to a route. No extra call to Supabase.
- `api/chat.py`: when the token was refused, the route answers with the fixed message `SESSION_EXPIREE` (French or English from `Accept-Language`) and never calls the model.
- A real visitor (no token) and a Supabase outage (network error, 429, 5xx) never get this message: the chat continues as before.

## 2. A visitor asks for a tool reserved for accounts

For a visitor, the servers reserved for accounts (connectors, code execution) are removed from the catalogue.

- `core/routage_outils.py`: `note_outils_reserves_aux_comptes` builds a note, with the list of reserved servers taken from the registry (`necessite_utilisateur`) and the sentence `CONNEXION_REQUISE_POUR_OUTIL` in both languages.
- `core/boucle_agent.py`: when `demander_outils` finds nothing (or the catalogue is empty) and `compte_connecte` is false, the note is added to the answer given to the model. The parameter is true by default, so resume paths and other callers do not change.
- `core/main.py`: passes `compte_connecte=bool(user_id)` on the main chat paths.

Limits: the note only appears when the model searches for a tool and finds nothing. The model says the sentence, and is asked to repeat it word for word, which is not guaranteed.

Tests: `tests/test_session_refusee.py`, `tests/test_connexion_requise_outils.py`.
