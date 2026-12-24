> **English version** · [Version française](./README.fr.md)

# Word charts (lot 3)

State on 24/12/2026: done on branch `chantier/graphiques-word`, not merged.

- `core/graphiques_word.py`: `:::graphique type title` block + table + `:::` gives a native, editable Word chart with a numbered caption. Unusable data stays as a table, with a warning.
- Model instructions: Word tool description, long document writer, `documents-word` skill (both languages).
- Known limit: the fallback preview of the frontend (`ApercuWordSecours`, docx-preview) does not draw charts. The normal preview (server PDF) does.
- Lots 1 and 2 are handled in another session and touch `core/generation_word_riche.py`.
- Before merging into `main`: delete this folder, update the knowledge base sheet and the Documentation page (French and English).
