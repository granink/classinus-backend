from core.document_propre import auteur_du_document, nettoyer_contenu


def test_auteur_jamais_l_assistant():
    assert auteur_du_document("Classinus") == ""
    assert auteur_du_document(" Awa Traoré ") == "Awa Traoré"


def test_messages_de_chat_retires():
    texte = "# Titre\n*Fin du guide « Gestion » ---*\n(Le chapitre 2 est à venir.)\nFin du document.\nSuite utile."
    assert nettoyer_contenu(texte) == "# Titre\nSuite utile."


def test_italique_ouvert_sur_plusieurs_lignes():
    assert nettoyer_contenu("*Fin du guide « X » ---\nLe repère.*") == "*\nLe repère.*"


def test_contenu_normal_intact():
    texte = "Les charges à venir de la partie 2.\nLa fin du document comptable est datée.\n```\n(chapitre à venir)\n```"
    assert nettoyer_contenu(texte) == texte
