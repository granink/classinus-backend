# Changing a document Classinus created

**English version** · [Version française](BROUILLONS_DOCUMENTS.fr.md)

Every Word, PDF and PowerPoint file Classinus generates keeps its draft (text and style) in the private table `brouillons_documents`. To change the file, the model edits the draft with `modifier_document_conversation` (`voir_brouillon`, then `brouillon_*` actions) and the server builds the file again with the same layout. The original file is never touched. The code is in `core/brouillons_documents.py`.

- Possible changes: replace, insert, delete or move a passage or a section; edit, add, delete or move a slide; change the title, colours, font and other style settings.
- Each version offered at creation has its own draft.
- No draft: files created before 26 December 2026, attached files, files edited by hand (including from the preview), Excel workbooks, long documents (`generer_document_long`) and presentations built on a person's template. They are changed with the file operations, as before.
- Drafts are included in the data export and deleted with the account.
