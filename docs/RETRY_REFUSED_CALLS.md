> **English version** · [Version française](./RETRY_REFUSED_CALLS.fr.md)

# Fixing a refused file creation call

When a `generer_` tool refuses a long content, the error message offers `corriger_appel_refuse` through `appeler_outil`. The model sends only the passages to change. The server rebuilds the full call from the one kept in the conversation. Each passage must exist exactly once, otherwise nothing runs. The server never guesses a correction. Code: `core/reprise_appels.py`.
