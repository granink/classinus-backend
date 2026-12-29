"""
Registre des outils (bras) MCP actifs.

POUR AJOUTER UN NOUVEL OUTIL :
Ajoute une entree dans SERVEURS_MCP ci-dessous. C'est le seul fichier a
modifier. Ni mcp_tools.py (le moteur generique) ni main.py n'ont besoin
d'etre touches.

Deux modes d'authentification sont supportes, car les serveurs MCP ne
s'authentifient pas tous pareil :
- pas de cle du tout (ex: Wolfram)          -> url_builder seul
- cle envoyee en header HTTP (ex: Tavily)  -> url_builder + headers_builder
  (jamais de cle dans une URL : elle finit en clair dans les logs)

Chaque *_builder est une fonction qui recoit (get_secret, user_id, agent_id)
et retourne soit une URL (str), soit des headers (dict), soit None. Les
parametres user_id/agent_id sont ignores par la plupart des outils (cle
API globale, comme Tavily/Wolfram) ; ils ne sont utiles que pour un outil
"par utilisateur" (cle "necessite_utilisateur": True), ou chaque utilisateur
connecte son propre compte plutot que d'utiliser une cle partagee par
toute l'app. Pour Notion specifiquement, la connexion est scopee par
user_id seul (compte unifie, juillet 2026) : un utilisateur connecte a
Notion depuis n'importe quel agent l'est automatiquement pour tous les
autres agents de la plateforme -> voir connexions/notion.py.

POUR UN OUTIL "PAR UTILISATEUR" (ex: Notion) :
Ajoute "necessite_utilisateur": True dans son entree. Le dispatcher
(mcp_tools.py) l'ignore alors automatiquement si aucun utilisateur n'est
connecte a l'app, ou si headers_builder renvoie None (utilisateur connecte a
l'app mais pas encore a CET outil POUR CET AGENT) -> pas de bloc if/else
a ecrire ici.
"""

import logging, os

from connexions.notion import obtenir_token_valide
from connexions.higgsfield_mcp import obtenir_token_valide as obtenir_token_higgsfield
from connexions.platform_mcp_oauth import obtenir_token_valide as obtenir_token_platform_mcp
from core.fonctions_desactivees import est_desactivee, outils_desactives

from core.registre_outils_serveurs import (  # noqa: F401,E402
    SERVEURS_MCP,
    URL_DIAGNOSTIC_CLASSTECH_DEFAUT,
    _headers_execution_code,
    _headers_google_drive,
    _headers_google_workspace,
    _headers_higgsfield,
    _headers_netlify_mcp,
    _headers_notion,
    _headers_platform_mcp,
    _headers_railway_mcp,
    _headers_render_mcp,
    _headers_supabase_mcp,
    _headers_tavily,
    _headers_vercel_mcp,
    _headers_video,
    _url_diagnostic_classtech,
    _url_execution_code,
    _url_generation,
    _url_github,
    _url_google_drive,
    _url_google_workspace,
    _url_higgsfield,
    _url_mcp_constant,
    _url_navigateur,
    _url_netlify_mcp,
    _url_notion,
    _url_railway_mcp,
    _url_supabase_mcp,
    _url_tavily,
    _url_vercel_mcp,
    _url_video,
    _url_wolfram,
)


from core.permissions_outils import NOMS_GOOGLE_DRIVE  # noqa: E402

# Serveurs MCP personnels dont les outils portent un prefixe (voir
# "prefixe_outils" dans SERVEURS_MCP). Leur catalogue est trop grand et change
# trop souvent pour une liste a la main : un outil de ces serveurs est
# SENSIBLE (confirmation obligatoire) sauf s'il est reconnu en lecture seule.
PREFIXES_SERVEURS_PERSONNELS = tuple(
    s["prefixe_outils"] for s in SERVEURS_MCP if s.get("prefixe_outils")
) + ("custommcp_",)

# Connecteurs sans "prefixe_outils" au registre (Notion, et les outils de
# ressources de Notion, GitHub et Drive) : même règle de lecture que les autres.
# GitHub garde ses actions listées dans OUTILS_SENSIBLES (un seul outil à actions).
PREFIXES_CONNECTEURS_PAR_NOM = ("notion-", "notion_", "google_drive_", "github_")

# Premier mot du nom reel (tirets lus comme "_") d'un outil de lecture seule.
VERBES_LECTURE_SERVEURS_PERSONNELS = {
    "get", "list", "search", "fetch", "read", "describe", "whoami",
    "aggregate", "count", "query", "domain", "environment", "http",
    # Verbes français des outils du pont Netlify et de futurs MCP internes.
    "lister", "consulter", "rechercher", "lire", "explorer", "obtenir", "verifier",
}

# Lectures seules dont le nom commence par "generate" (verbe volontairement
# absent de la liste ci-dessus : "generate" cree souvent quelque chose, comme
# la generation d'une video ou d'un domaine public).
LECTURES_EXPLICITES_SERVEURS_PERSONNELS = {
    "generate_typescript_types", "generate_route",
    # Lecture seule du MCP Microsoft Graph Enterprise en préversion.
    "microsoft_graph_get", "microsoft_graph_suggest_queries", "microsoft_graph_list_properties",
    # Lectures de Notion et de Drive dont le premier mot n'est pas un verbe de lecture.
    "ai_search", "download_attachment", "download_skill", "download_file_content",
    "check_mcp_next_steps", "show_advanced_analysis_next_steps", "view_version",
}

# Outils en apparence de lecture mais qui exposent un secret (valeur de
# variable, identifiants) ou fabriquent un acces : toujours confirmes.
LECTURES_A_CONFIRMER_SERVEURS_PERSONNELS = {
    "get_access_to_vercel_url", "web_fetch_vercel_url", "get_shared_env_var",
    "get_project_env", "filter_project_envs", "get_bucket_credentials",
    "list_variables", "get_edge_config_token", "get_edge_config_tokens",
}


def _nom_reel_connecteur(nom_outil):
    """(préfixe, nom réel lu avec des "_") d'un outil de connecteur classé par son verbe, ou None."""
    for prefixe in PREFIXES_SERVEURS_PERSONNELS + PREFIXES_CONNECTEURS_PAR_NOM:
        if nom_outil.startswith(prefixe):
            return prefixe, nom_outil[len(prefixe):].replace("-", "_")
    if nom_outil in NOMS_GOOGLE_DRIVE:
        return "", nom_outil
    return None


def est_outil_sensible_serveur_personnel(nom_outil):
    """
    True si `nom_outil` (nom expose au LLM, prefixe compris) vient d'un
    connecteur et n'est pas reconnu en lecture seule. Une seule règle pour
    tous les connecteurs : ce qui n'est pas reconnu comme une lecture est une
    écriture. False pour tout autre outil (les autres suivent OUTILS_SENSIBLES).
    """
    trouve = _nom_reel_connecteur(nom_outil)
    if trouve is None:
        return False
    prefixe, reel = trouve
    # Un outil externe arbitraire n'a pas de convention de lecture fiable :
    # même un nom qui commence par get/list doit être confirmé par l'utilisateur.
    if prefixe == "custommcp_":
        return True
    if reel in LECTURES_A_CONFIRMER_SERVEURS_PERSONNELS:
        return True
    if reel in LECTURES_EXPLICITES_SERVEURS_PERSONNELS:
        return False
    return reel.split("_")[0] not in VERBES_LECTURE_SERVEURS_PERSONNELS


NOMS_PLATEFORMES_PAR_PREFIXE = {
    "higgsfield_": "Higgsfield",
    "vercel_": "Vercel",
    "railway_": "Railway",
    "supabase_": "Supabase",
    "gmail_": "Gmail",
    "gdocs_": "Google Docs",
    "gsheets_": "Google Sheets",
    "gslides_": "Google Slides",
    "gcal_": "Google Calendar",
    "gchat_": "Google Chat",
    "gclass_": "Google Classroom",
    "gpeople_": "Google People",
    "ms365_": "Microsoft",
    "render_": "Render",
    "cloudflare_": "Cloudflare",
    "netlify_": "Netlify",
}


def plateforme_outil_personnel(nom_outil):
    """
    Nom lisible de la plateforme d'où vient un outil MCP préfixé.
    Les services Google gardent leur nom complet dans les confirmations,
    au lieu des préfixes techniques qui évitent les collisions.
    """
    for prefixe in PREFIXES_SERVEURS_PERSONNELS:
        if nom_outil.startswith(prefixe):
            if prefixe == "custommcp_":
                return "Serveur MCP personnalisé"
            return NOMS_PLATEFORMES_PAR_PREFIXE.get(prefixe, prefixe.rstrip("_").capitalize())
    return None


# Outils qui MODIFIENT reellement quelque chose chez l'utilisateur (creation,
# edition, suppression, deplacement...). main.py interrompt le flux et
# demande une confirmation explicite avant d'executer l'un de ces outils,
# quel que soit le serveur MCP dont il provient. Pour l'instant aucun
# outil d'ecriture n'est dans `outils_autorises` ci-dessus (donc cette
# liste n'a pas encore d'effet visible) : elle sert de garde-fou pret a
# l'emploi le jour ou on active par ex. "notion-create-pages".
OUTILS_SENSIBLES = {
    "notion-create-pages",
    "notion-update-page",
    "notion-move-pages",
    "notion-duplicate-page",
    "notion-create-database",
    "notion-update-data-source",
    "notion-create-comment",
    "notion-create-view",
    "notion-update-view",
    "notion-create-attachment",
    # 19/09/2026 (demande Bourama, répartition validée) -- les 8 outils
    # parmi les 25 nouveaux (voir REGISTRE_AFFICHAGE_OUTILS plus bas) qui
    # écrivent réellement quelque chose ou déclenchent une action côté
    # Notion (création/modification de dossier ou fichier, transformation
    # d'une page, lancement/pilotage d'une session d'agent tiers) : même
    # logique que les outils d'écriture Notion ci-dessus, TOUJOURS
    # interrompus pour confirmation avant exécution.
    "notion-create-folder",
    "notion-update-folder",
    "notion-create-file-upload",
    "notion-convert-page-to-skill",
    "notion-upload-skill",
    "notion-spawn-session",
    "notion-send-message-to-session",
    "notion-stop-session",
    # Google Drive (01/09) -- ÉCRIVENT réellement dans le Drive de
    # l'utilisateur (creation/copie de fichier), meme logique que les
    # outils d'ecriture Notion/GitHub ci-dessus : TOUJOURS interrompus
    # pour confirmation avant execution.
    "create_file",
    "copy_file",
    # Higgsfield (20/10/2026, demande de Bourama) : lance une generation
    # video par la cle API, potentiellement payante, donc TOUJOURS
    # interrompue pour confirmation avant execution.
    "lancer_video_higgsfield",
    # Image Higgsfield (25/10/2026) : payante aussi, donc TOUJOURS interrompue pour confirmation.
    "generer_image_higgsfield",
    # Fonctions MCP-only (31/10/2026) : payantes sur le compte partage, donc
    # TOUJOURS interrompues pour confirmation avant execution.
    "generer_mcp_higgsfield",
    # ÉCRIT réellement sur un dépôt GitHub (voir
    # core/serveur_mcp_github.py, gerer_depot_github action
    # "modifier_fichier", consolidé le 26/08, ex modifier_fichier_depot_github) :
    # TOUJOURS interrompu pour confirmation, que ce soit en mode "direct"
    # (commit sur la branche de base) ou "branche_pr" (nouvelle branche,
    # Pull Request). Aucun des deux modes n'est silencieux. Format
    # "nom_outil:action" (voir plus bas pour gerer_document_bibliotheque) :
    # seule cette action est sensible, "explorer" et "lire_fichier" non.
    "gerer_depot_github:modifier_fichier",
    # 25/10/2026 (demande Bourama) : ouvrir un domaine du réseau du workspace d'exécution de code
    # n'est jamais automatique, l'élève doit confirmer. Valable pour la conversation seulement.
    "gerer_execution_code:demander_acces_reseau",
    # 04/12/2026 (demande Bourama) : pousser tout un clone vers GitHub en un commit, et publier une page avec un
    # lien public, sont des actions au nom de la personne : TOUJOURS confirmées, comme modifier_fichier.
    "gerer_execution_code:pousser_github",
    "gerer_execution_code:publier_page",
    # 04/11/2026 (hackathon Vultr, étape 6) : l'action finale dans le navigateur (envoyer, payer,
    # supprimer, publier) n'est jamais automatique : la personne confirme après avoir vu la capture.
    "gerer_navigateur:submit",
    "gerer_navigateur:demander_acces_reseau",
    # Actions GitHub ajoutées le 20/10/2026 qui écrivent ou agissent au nom
    # de la personne connectée : toutes interrompues pour confirmation.
    "gerer_depot_github:creer_issue",
    "gerer_depot_github:commenter",
    "gerer_depot_github:fermer_ou_rouvrir_issue",
    "gerer_depot_github:creer_branche",
    "gerer_depot_github:ouvrir_pull_request",
    "gerer_depot_github:supprimer_fichier",
    "gerer_depot_github:fusionner_pull_request",
    "gerer_depot_github:etoiler",
    "gerer_depot_github:forker",
    "gerer_depot_github:creer_depot",
    "gerer_depot_github:relancer_ci",
    # Entrées "supprimer_programme"/"supprimer_matiere"/"supprimer_chapitre"/
    # "supprimer_document_programme"/"supprimer_exercice_programme"/
    # "supprimer_examen" retirées le 29/08/2026 -- ces outils n'existent
    # plus (fonctionnalité "Programme" désactivée et isolée, voir
    # _desactive_programme/LISEZ_MOI_NE_JAMAIS_REUTILISER.md).
    # Consolidé le 26/08 en une action de gerer_comportement, renommé gerer_configuration le 25/10 (voir format
    # "nom_outil:action" expliqué plus bas pour gerer_document_bibliotheque).
    "gerer_configuration:supprimer",
    # Skills avec dossier et fichiers (25/10/2026) : deux actions destructives.
    "gerer_skill:supprimer",
    "gerer_skill:supprimer_fichier",
    # Catalogue public des skills (24/11/2026) : publier rend un skill visible par tout le monde, retirer
    # le cache aux autres, mettre_a_jour remplace le contenu d'une copie. Toujours confirmé par la plateforme.
    "gerer_comportement_public:publier",
    "gerer_comportement_public:retirer",
    "gerer_comportement_public:mettre_a_jour",
    # Portés depuis core/serveur_mcp_espace.py le 17/08 (demande Bourama :
    # "ajoute à Clovis tout ce que Claude peut faire") -- mêmes garanties
    # que côté MCP externe (destructive_hint=True là-bas), transposées
    # ici via OUTILS_SENSIBLES puisque c'est le mécanisme propre à
    # l'agent interne.
    # Consolidé le 26/08 en une action de gerer_document_bibliotheque (et
    # non plus un outil séparé) : clé "nom_outil:action" -- seule cette
    # action précise est sensible, pas les 11 autres du même outil (voir
    # _est_outil_sensible dans main.py, qui sait lire ce format composite).
    "gerer_document_bibliotheque:supprimer",
    # Dossiers de la bibliothèque personnelle (22/08, demande Bourama) :
    # peut supprimer des fichiers avec le dossier (voir
    # core/dossiers_bibliotheque.py:supprimer_dossier) -- irréversible,
    # toujours confirmé, même logique que les autres suppressions ci-dessus.
    # Consolidé le 26/08 en une action de gerer_dossier_bibliotheque (voir
    # format "nom_outil:action" expliqué au-dessus pour
    # gerer_document_bibliotheque:supprimer).
    "gerer_dossier_bibliotheque:supprimer",
    # 28/10/2026 : action réelle du palier 80 % (vide les caches, qui
    # se reconstruisent seuls ensuite, jamais les données des applis).
    "vider_cache_applis",
    # 28/10/2026 : actions réelles du serveur diagnostic Class-Tech
    # (palier 100 %, sans root). Bip, vibration, appli photo : effet
    # physique. revoquer_permission : retire vraiment un accès.
    "tester_haut_parleur",
    "tester_vibreur",
    "tester_camera",
    "revoquer_permission",
    # 28/10/2026 : palier root DESACTIVE (19 outils, confirmation
    # exigee pour chacun, meme les lectures : un telephone roote
    # expose tout le systeme). Activation seulement sur ordre de Bourama.
    "root_verifier_acces",
    "root_lire_infos_root",
    "root_lister_fichiers_systeme",
    "root_lire_fichier_systeme",
    "root_lire_erreurs_noyau",
    "root_lire_paniques_passees",
    "root_lire_partitions",
    "root_verifier_integrite",
    "root_lire_batterie_brute",
    "root_lire_temperatures",
    "root_reinitialiser_stats_batterie",
    "root_lire_firmware",
    "root_valider_slot_demarre",
    "root_lister_processus",
    "root_lire_wakelocks",
    "root_nettoyer_fichiers_crash",
    "root_vider_cache_dalvik",
    "root_forcer_trim",
    "root_redemarrer",
}

# Actions sensibles qui ne peuvent JAMAIS devenir "Toujours autoriser" (05/11/2026, hackathon
# Vultr) : la personne doit confirmer à chaque fois. Le bouton n'est pas proposé, aucune
# autorisation permanente n'est enregistrée, et une autorisation déjà en base pour ces actions
# est ignorée.
AUTORISATION_PERMANENTE_INTERDITE = frozenset({
    "gerer_navigateur:submit",
    "gerer_navigateur:demander_acces_reseau",
    "gerer_execution_code:demander_acces_reseau",
})


from core.registre_outils_affichage import REGISTRE_AFFICHAGE_OUTILS  # noqa: F401,E402

# --- Verbes des actions (24/09/2026, demande Bourama : regroupement des
# outils qui s'enchaînent et petite icône d'action) ---
# Un même verbe = une même petite icône ("sous-icône") et un même
# libellé, PARTOUT : "supprimer" a la même corbeille pour la bibliothèque,
# les dossiers, les skills, le catalogue public, et "delete" pour un outil
# d'une appli connectée. Un futur outil qui utilise l'un de ces verbes est
# donc couvert sans rien toucher d'autre. Ajouter un verbe = une ligne ici.
#
# Clé = un mot d'une action ("chercher_par_contenu" -> "chercher", coupé
# sur "_") OU d'un nom d'outil connecté ("notion-search" -> "search", coupé
# sur "-" et "_"). Le premier mot reconnu l'emporte (voir
# verbe_de_action / core/profils_agents.py:_nom_lisible et le frontend,
# lib/outils.ts:sousIconePour).
# Valeur = (libellé français ou None, nom d'export lucide-react).
# libellé None : verbes anglais des outils d'applis connectées, dont le
# libellé complet existe déjà dans REGISTRE_AFFICHAGE_OUTILS (jamais recomposé).
VERBES_ACTIONS = {
    # Actions des outils Classinus (français)
    "chercher": ("Recherche", "Search"),
    "trouver": ("Recherche", "Search"),
    "lister": ("Liste", "List"),
    "consulter": ("Consultation", "Eye"),
    "lire": ("Lecture", "Eye"),
    # 28/10/2026 : verbes des outils diagnostic Class-Tech (80 et 100).
    "detecter": ("Détection", "Search"),
    "tester": ("Test", "FlaskConical"),
    "vider": ("Nettoyage", "Trash2"),
    "analyser": ("Analyse", "Activity"),
    "revoquer": ("Retrait", "ShieldOff"),
    "verifier": ("Vérification", "Check"),
    "root": ("Root", "ShieldAlert"),
    "ouvrir": ("Ouverture", "Eye"),
    "explorer": ("Exploration", "Eye"),
    "creer": ("Création", "Plus"),
    "ajouter": ("Ajout", "Plus"),
    "lancer": ("Lancement", "Play"),
    "demarrer": ("Démarrage", "Play"),
    "activer": ("Activation", "Power"),
    "executer": ("Exécution", "Zap"),
    "arreter": ("Arrêt", "Square"),
    "publier": ("Publication", "Upload"),
    "modifier": ("Modification", "Pencil"),
    "renommer": ("Renommage", "Pencil"),
    "mettre": ("Mise à jour", "Pencil"),
    "definir": ("Réglage", "Pencil"),
    "nommer": ("Nommage", "Pencil"),
    "supprimer": ("Suppression", "Trash2"),
    "effacer": ("Effacement", "Trash2"),
    "retirer": ("Retrait", "Minus"),
    "declasser": ("Déclassement", "Minus"),
    "ranger": ("Rangement", "FolderInput"),
    "classer": ("Classement", "FolderInput"),
    "deplacer": ("Déplacement", "Move"),
    "fusionner": ("Fusion", "Merge"),
    "copier": ("Copie", "Copy"),
    "donner": ("Envoi", "Download"),
    # Noms d'outils des applis connectées (anglais, libellé jamais recomposé)
    "search": (None, "Search"),
    "query": (None, "Search"),
    "fetch": (None, "Eye"),
    "get": (None, "Eye"),
    "read": (None, "Eye"),
    "show": (None, "Eye"),
    "list": (None, "List"),
    "create": (None, "Plus"),
    "update": (None, "Pencil"),
    "delete": (None, "Trash2"),
    "move": (None, "Move"),
    "duplicate": (None, "Copy"),
    "copy": (None, "Copy"),
    "download": (None, "Download"),
    "upload": (None, "Upload"),
    "send": (None, "Send"),
    "spawn": (None, "Play"),
    "stop": (None, "Square"),
    "convert": (None, "ArrowRightLeft"),
    "check": (None, "Check"),
    # Navigateur de la boîte (04/11/2026) : mots rares, donc sans effet sur les autres outils.
    "click": (None, "MousePointerClick"),
    "screenshot": (None, "Camera"),
    "submit": (None, "Send"),
}


def verbe_de_action(texte):
    """
    Premier mot reconnu (voir VERBES_ACTIONS) dans une action ou un nom
    d'outil, ou None. Coupe sur "_" et "-" : "dossier_creer_fichier" ->
    "creer", "notion-ai-search" -> "search".
    """
    if not texte:
        return None
    for mot in texte.replace("-", "_").split("_"):
        if mot in VERBES_ACTIONS:
            return mot
    return None


def libelle_outil_plateforme(nom_outil):
    """
    Libellé lisible d'un outil d'un serveur MCP personnel (Higgsfield, Vercel,
    Railway, Supabase) absent du registre (21/10/2026, demande Bourama). Leur
    catalogue compte des centaines d'outils qui changent souvent : le texte est
    donc composé à partir du nom réel, sans le préfixe de la plateforme puisque
    son logo joue ce rôle. Exemple : "vercel_list_projects" -> "List projects".
    Renvoie None si le nom n'a pas le préfixe d'une de ces plateformes ou s'il
    ne reste rien après le préfixe : l'appelant garde alors son comportement
    habituel.
    """
    if not isinstance(nom_outil, str):
        return None
    for prefixe in PREFIXES_SERVEURS_PERSONNELS:
        if nom_outil.startswith(prefixe):
            if prefixe == "custommcp_":
                # Serveurs ajoutés par l'élève : le nom contient un code interne, la carte de
                # confirmation affiche « Action sur <nom du serveur> » à la place.
                return None
            reste = nom_outil[len(prefixe):].replace("-", "_")
            mots = [mot for mot in reste.split("_") if mot]
            if not mots:
                return None
            texte = " ".join(mots)
            return texte[0].upper() + texte[1:]
    return None

# --- Categorisation pour demander_outils (19/09/2026, demande Bourama) ---
# Le pool total d'outils actifs (verifie en base le 19/09 : 40 sur le
# serveur "generation" + 45 Notion + 7 Drive + github/tavily) est devenu
# trop grand pour une seule recherche BM25 a plat : les 45 outils Notion
# se melangeaient entre eux et avec le reste, certains ne remontant
# quasiment jamais (signale par Bourama). Categories statiques, decidees
# a la main : un outil peut apparaitre dans plusieurs categories si
# besoin (simple liste Python, pas un mapping outil -> categorie unique).
#
# "notion" n'a volontairement AUCUNE liste figee ici : les 45 outils
# partagent tous le prefixe "notion-", verifie par prefixe dans
# outils_de_la_categorie() plus bas -- fiable meme si Notion ajoute encore
# des outils au connecteur, contrairement a une liste a remettre a jour a
# la main a chaque fois.
CATEGORIES_OUTILS = {
    "generation_documents": [
        "generer_document", "generer_document_word", "generer_document_long", "generer_document_excel",
        "generer_document_powerpoint", "generer_document_latex", "generer_code",
        "generer_site_zip", "generer_bundle", "generer_image", "detourer_objet_image",
        "exporter_donnees", "calculer_symbolique",
        # 21/11/2026 : travail sur les documents joints (modifier un fichier, fusionner, couper, tourner, remplir un PDF)
        "modifier_document_conversation", "fusionner_pdf", "decouper_pdf", "tourner_pages_pdf", "remplir_formulaire_pdf",
    ],
    # Exécution de code (24/10/2026, demande Bourama) : catégorie à part, retiré
    # de generation_documents où il ne créait aucun document. Il lance du code
    # et des commandes et gère des fichiers dans un espace de travail.
    # generer_code (qui écrit du code sans l'exécuter) reste dans
    # generation_documents.
    "execution_code": ["gerer_execution_code"],
    # Navigateur (04/11/2026, demande Bourama) : catégorie à part. Ouvrir un site ou une application, la voir
    # sur un écran de téléphone ou de bureau, la parcourir et la capturer n'a rien à voir avec lancer du code.
    # Même boîte Docker que l'exécution de code (27/11/2026 : le navigateur est dans la boîte du terminal), outil différent.
    "navigateur": ["gerer_navigateur"],
    # Montage vidéo (24/10/2026, demande Bourama) : disponible sans vidéo jointe, via
    # demander_outils comme les autres catégories. Distinct de recherche_web
    # (rechercher_video, lire_video = vidéos du web) et de higgsfield (génération IA).
    "montage_video": ["video_lister_outils", "video_executer_outil", "video_importer_fichier_conversation",
                      "video_longue_creer", "video_longue_rendre_scene", "video_longue_assembler", "video_longue_etat"],
    # rechercher_image range ici (avec Tavily), pas dans generation_documents :
    # onglet="rechercher" dans REGISTRE_AFFICHAGE_OUTILS ci-dessus, c'est une
    # recherche d'image EXISTANTE sur le web, pas une creation (voir
    # generer_image, qui lui reste dans generation_documents).
    "recherche_web": [
        "tavily_search", "tavily_extract", "tavily_crawl", "tavily_map",
        "tavily_research", "rechercher_image", "rechercher_video", "rechercher_video_libre", "lire_video",
    ],
    "bibliotheque": [
        "gerer_document_bibliotheque", "gerer_dossier_bibliotheque",
        "gerer_fichier_conversation",
    ],
    # Vidéo ou audio joint par l'étudiant (26/10/2026) : catégorie à part, pour ne pas
    # tirer les trois gros outils de la bibliothèque quand on veut seulement lire un média.
    "media_joint": ["lire_media_conversation"],
    # Document joint par l'étudiant (27/10/2026) : catégorie à part, même raison que media_joint.
    # 21/11/2026 : les outils qui travaillent sur ce document (modifier, fusionner, couper, tourner, remplir) sont donnés avec.
    "document_joint": [
        "lire_document_conversation", "modifier_document_conversation", "fusionner_pdf", "decouper_pdf",
        "tourner_pages_pdf", "remplir_formulaire_pdf",
    ],
    # Archive zip jointe par l'étudiant (30/11/2026) : catégorie à part, même raison que document_joint.
    # generer_bundle (ajouter, retirer, déplacer un fichier) et gerer_skill (importer les skills du zip)
    # sont donnés avec, car la liste de l'archive y renvoie : sans eux, le modèle verrait une consigne
    # pour un outil qui ne lui est pas proposé ce tour-ci.
    "archive_jointe": ["lire_zip_conversation", "generer_bundle", "gerer_skill"],
    "catalogue_public": [
        "gerer_entree_catalogue_public", "gerer_dossier_catalogue_public",
        "gerer_programme_catalogue_public",  # 22/09/2026
        "ajouter_commentaire_catalogue_public", "supprimer_commentaire_catalogue_public",  # 22/09/2026
    ],
    # Livres et PDF trouvés HORS de Classinus (Internet Archive), 09/10/2026,
    # demande Bourama. Catégorie à part : rangés dans recherche_web ou
    # catalogue_public, ces outils seraient confondus avec la recherche web ou
    # avec le catalogue interne (le modèle ouvrirait le catalogue public pour
    # un livre qui n'y est pas).
    "documents_externes": ["rechercher_document_externe", "lire_document_internet_archive", "lire_document_externe"],
    "base_connaissance": ["gerer_base_connaissance"],
    "pedagogie": [
        "gerer_avancement_notions", "consulter_avancement_notion",
        "verifier_consignes_code_actif", "consulter_signalement",
        "consulter_signalements_pertinents", "enregistrer_note_signalement",
        "rattacher_signalement_notion", "lire_reponses_qcm",
        "changer_mode_conversation",  # 25/09/2026
    ],
    # 25/10/2026 : configuration et skills séparés (gerer_comportement renommé gerer_configuration).
    "configuration": ["gerer_configuration"],
    "skills": ["gerer_skill", "gerer_comportement_public"],
    "memoire": [
        "memoire_sommaire", "memoire_lire", "memoire_ecrire", "memoire_completer",
    ],
    "telephone_etudiant": [
        "gerer_dossier_telephone", "explorer_dossier", "gerer_action_mobile",
        "lire_temps_ecran", "gerer_session_concentration",
    ],
    "historique": [
        "lister_conversations_historique", "lire_conversation_historique",
        "rappeler_resultat_outil", "rappeler_echange_conversation", "marquer_sujet_clos",  # 28/09/2026
    ],
    # Minuteurs du chat (20/09/2026, demande Bourama, chat seulement).
    "minuteur": ["gerer_minuteur"],
    # lister_actions_disponibles retire le 19/09/2026 (chantier "agent
    # applicatif continu", decision Bourama) : la liste des actions est
    # desormais injectee automatiquement dans le prompt systeme, plus
    # jamais demandee par un outil.
    "agent_applicatif": [
        "executer_action_application",
        "executer_clic_generique", "montrer_element_application", "ecrire_dans_champ",
        "lire_page",
        "pointer_ecran", "marquer_ecran", "cliquer_ecran", "taper_clavier", "appuyer_touches", "ouvrir_application", "lire_ecran",
        "lire_ecran_telephone", "marquer_ecran_telephone",
        "lire_editeur", "montrer_dans_editeur", "ecrire_dans_editeur",
        "desactiver_canal_en_direct",
    ],
    "github": ["gerer_depot_github"],
    # Higgsfield, version de Classinus (26/10/2026, demande de Bourama) : outils de notre propre
    # API (clé partagée), disponibles pour tout le monde sans connexion. Catégorie séparée de
    # "higgsfield" (plus bas, par préfixe) qui est le compte Higgsfield de l'utilisateur :
    # avant, les deux étaient mélangés et l'IA ne savait pas les distinguer.
    "higgsfield_classinus": [
        "lancer_video_higgsfield", "consulter_video_higgsfield",
        "generer_image_higgsfield", "consulter_image_higgsfield",
        "estimer_cout_higgsfield", "annuler_generation_higgsfield",
        "lancer_genjutsu_higgsfield",
        # Moteur de fond (31/10/2026) : registre des capacites, fonctions
        # MCP-only via notre MCP partage (API toujours en premier) et sante
        # du compte partage. Le MCP personnel de l'utilisateur reste la
        # categorie "higgsfield" ci-dessus, inchangee.
        "lister_capacites_higgsfield", "generer_mcp_higgsfield",
        "etat_mcp_partage_higgsfield",
    ],
    "google_drive": [
        "search_files", "read_file_content", "download_file_content",
        "list_recent_files", "get_file_metadata", "create_file", "copy_file",
    ],
    # 28/10/2026 : outils du serveur diagnostic Class-Tech.
    # Elargie le 28/10/2026 : base + palier 80 % + palier 100 %. Un nom
    # pas encore exposé par le serveur reste sans effet (le filtre
    # outils_de_la_categorie croise avec les outils réels).
    "diagnostic_classtech": [
        "ping_serveur", "verifier_chaine", "resumer_symptome",
        "detecter_telephone", "lire_batterie", "lire_conso_batterie",
        "lire_stockage", "lister_gros_fichiers", "vider_cache_applis",
        "lister_applis", "lire_crashs_recents", "lister_applis_inutilisees",
        "lire_version_systeme", "lire_erreurs_recentes", "lire_etat_reseau",
        "lire_infos_wifi", "tester_capteurs",
        "tester_ecran_tactile", "tester_gps", "tester_micro",
        "tester_haut_parleur", "tester_vibreur", "tester_camera",
        "tester_boutons", "analyser_memoire_vive", "analyser_cpu",
        "analyser_applications_gourmandes", "lister_permissions_risquees",
        "revoquer_permission", "verifier_securite", "verifier_mises_a_jour",
        # 03/11/2026 : outils profonds sans root (lecture seule).
        "lire_temperatures_internes", "lire_historique_batterie",
        "lire_trafic_par_appli", "lire_fluidite_ecran",
        "lire_saturation_systeme", "lire_reveils_planifies",
        "lire_journaux_systeme", "lire_carte_systeme",
        "lire_memoire_dans_le_temps", "lire_verrous_veille",
    ],
}

# Categories reconnues par prefixe de nom d'outil plutot que par liste
# figee (voir commentaire au-dessus de CATEGORIES_OUTILS).
CATEGORIES_OUTILS_PAR_PREFIXE = {
    "google_gmail": "gmail_",
    "google_docs": "gdocs_",
    "google_sheets": "gsheets_",
    "google_slides": "gslides_",
    "google_calendar": "gcal_",
    "google_chat": "gchat_",
    "google_classroom": "gclass_",
    "google_people": "gpeople_",
    "microsoft_mcp": "ms365_",
    "render_mcp": "render_",
    "cloudflare_mcp": "cloudflare_",
    "netlify_mcp": "netlify_",
    "notion": "notion-",
    # Serveurs MCP personnels (20/10/2026) : le prefixe est AJOUTE par
    # mcp_tools.py au nom reel de chaque outil (voir "prefixe_outils" dans
    # SERVEURS_MCP), contrairement a "notion-" qui fait deja partie du nom.
    "vercel": "vercel_",
    "railway": "railway_",
    "supabase": "supabase_",
    "higgsfield": "higgsfield_",
    # Serveurs MCP ajoutés par l'utilisateur lui-même (Render, un CRM...) : leur nom d'outil
    # commence par custommcp_ puis un code interne, donc aucune des catégories ci-dessus ne les
    # contient. Sans celle-ci, l'IA cherchait « Render » dans la catégorie render_mcp, la
    # connexion officielle, la trouvait vide et répondait qu'elle ne voyait rien.
    "serveurs_personnalises": "custommcp_",
}

NOMS_CATEGORIES_OUTILS = list(dict.fromkeys([*CATEGORIES_OUTILS.keys(), *CATEGORIES_OUTILS_PAR_PREFIXE.keys()]))

# ---------------------------------------------------------------------------
# Services que l'utilisateur peut connecter lui-même (26/10/2026, demande de Bourama).
# Données pures, lues par core/etat_connexions.py : l'IA sait ainsi lesquels existent, lesquels
# sont connectés, et peut proposer ceux qui ne le sont pas encore.
#
# "service" : nom du service côté connexions (identique à APPLIS_DISPONIBLES, frontend).
# "categorie" : catégorie de demander_outils qui contient les outils de ce service.
# "mots_cles" : mots français qui permettent de retrouver le service depuis un besoin exprimé
#   en langage libre (les noms d'outils sont en anglais et ne recoupent jamais le besoin).
# "proposable" : False pour un service masqué dans l'écran Connexions du site (Google Workspace
#   en préversion, Google Drive, Microsoft, Netlify, Cloudflare). Le proposer ferait afficher une
#   carte vide : à passer à True seulement quand le site l'affiche, sur décision de Bourama.
#   Source de vérité côté site : tests/verifier-connexions.mjs (visibleDansEspaceConnexions).
#   Un service non proposable n'apparaît ni dans l'état des connexions, ni dans les catégories
#   offertes à l'IA par demander_outils (voir CATEGORIES_SERVICES_MASQUES plus bas).
# ---------------------------------------------------------------------------
SERVICES_CONNECTABLES = [
    {"service": "github", "label": "GitHub", "categorie": "github", "proposable": True,
     "mots_cles": "github depot dépôt code repository repo commit branche pull request fichier source"},
    {"service": "notion", "label": "Notion", "categorie": "notion", "proposable": True,
     "mots_cles": "notion page base de données notes wiki espace de travail document"},
    {"service": "microsoft_mcp", "label": "Microsoft Enterprise", "categorie": "microsoft_mcp", "proposable": False,
     "mots_cles": "microsoft entra graph entreprise annuaire utilisateurs locataire azure"},
    {"service": "netlify_mcp", "label": "Netlify", "categorie": "netlify_mcp", "proposable": False,
     "mots_cles": "netlify site déployer deploiement déploiement hébergement build site web"},
    {"service": "render_mcp", "label": "Render", "categorie": "render_mcp", "proposable": True,
     "mots_cles": "render service déploiement hébergement serveur journaux logs backend"},
    {"service": "cloudflare_mcp", "label": "Cloudflare", "categorie": "cloudflare_mcp", "proposable": False,
     "mots_cles": "cloudflare dns workers domaine cdn pages cache"},
    {"service": "higgsfield_mcp", "label": "Higgsfield", "categorie": "higgsfield", "proposable": True,
     "mots_cles": "higgsfield vidéo video image génération générer créer film clip animation"},
    {"service": "vercel_mcp", "label": "Vercel", "categorie": "vercel", "proposable": True,
     "mots_cles": "vercel site déployer deploiement déploiement projet hébergement frontend domaine build"},
    {"service": "railway_mcp", "label": "Railway", "categorie": "railway", "proposable": True,
     "mots_cles": "railway service déployer deploiement déploiement backend serveur logs journaux projet"},
    {"service": "supabase_mcp", "label": "Supabase", "categorie": "supabase", "proposable": True,
     "mots_cles": "supabase base de données sql table postgres migration données requête"},
    {"service": "google_drive", "label": "Google Drive", "categorie": "google_drive", "proposable": False,
     "mots_cles": "google drive fichiers documents stockage"},
    {"service": "google_gmail_mcp", "label": "Gmail", "categorie": "google_gmail", "proposable": False,
     "mots_cles": "gmail mail email courriel messagerie brouillon"},
    {"service": "google_docs_mcp", "label": "Google Docs", "categorie": "google_docs", "proposable": False,
     "mots_cles": "google docs document texte"},
    {"service": "google_sheets_mcp", "label": "Google Sheets", "categorie": "google_sheets", "proposable": False,
     "mots_cles": "google sheets tableur classeur cellules"},
    {"service": "google_slides_mcp", "label": "Google Slides", "categorie": "google_slides", "proposable": False,
     "mots_cles": "google slides présentation diapositives"},
    {"service": "google_calendar_mcp", "label": "Google Calendar", "categorie": "google_calendar", "proposable": False,
     "mots_cles": "google calendar agenda événement rendez-vous"},
    {"service": "google_chat_mcp", "label": "Google Chat", "categorie": "google_chat", "proposable": False,
     "mots_cles": "google chat messages espaces conversation"},
    {"service": "google_classroom_mcp", "label": "Google Classroom", "categorie": "google_classroom", "proposable": False,
     "mots_cles": "google classroom cours élèves devoirs"},
    {"service": "google_people_mcp", "label": "Google People", "categorie": "google_people", "proposable": False,
     "mots_cles": "google people contacts profils"},
]

# Catégories des services masqués dans l'écran Connexions (28/10/2026, demande de Bourama).
# Calculées depuis SERVICES_CONNECTABLES : passer "proposable" à True suffit à les rendre à l'IA,
# aucune autre liste à retoucher. NOMS_CATEGORIES_OUTILS reste la liste complète (elle sert à
# retrouver les outils d'une catégorie et aux tests) ; seule la liste montrée à l'IA est filtrée,
# sinon elle croit que ces services existent et ne les propose pas comme il faut.
CATEGORIES_SERVICES_MASQUES = frozenset(s["categorie"] for s in SERVICES_CONNECTABLES if not s["proposable"])


def _categorie_entierement_masquee(nom_categorie):
    """True si tous les outils de cette catégorie appartiennent à des parties masquées (28/11/2026)."""
    noms = CATEGORIES_OUTILS.get(nom_categorie)
    return bool(noms) and set(noms) <= outils_desactives()


NOMS_CATEGORIES_PROPOSEES_A_L_IA = [
    n for n in NOMS_CATEGORIES_OUTILS
    if n not in CATEGORIES_SERVICES_MASQUES and not _categorie_entierement_masquee(n)
]


def _categories_services_pour_index(entrees):
    """Texte de l'index pour les catégories données (nom, texte), sans celles des services masqués."""
    return ", ".join(texte for nom, texte in entrees if nom not in CATEGORIES_SERVICES_MASQUES)


# Services qui existent en DEUX versions : celle de Classinus (notre API, clé partagée, sans
# connexion) et celle du compte de l'utilisateur. Décision de Bourama (26/10/2026) : quand les
# deux sont disponibles, celle de l'utilisateur passe en premier, sauf s'il demande l'autre.
VERSIONS_DOUBLES = [
    {
        "service": "higgsfield_mcp",
        "label": "Higgsfield",
        "categorie_utilisateur": "higgsfield",
        "categorie_classinus": "higgsfield_classinus",
    },
]

# Texte compact envoye dans la description de demander_outils (voir
# routage_outils._outil_demander_outils) : les categories evidentes sont
# nommees seules, les autres ont une parenthese pour lever l'ambiguite.


def _sources_documents_externes_pour_index():
    """
    Noms des sources de documents externes actives, lus dans leur registre
    (core/sources_documents_externes.py) au lieu d'etre ecrits ici : ajouter
    ou desactiver une source change l'index sans toucher ce fichier. Import
    fait ici et non en haut du fichier : ce module ne contient que des
    donnees, il ne doit pas tirer les modules de recherche tant qu'on n'en
    a pas besoin.
    """
    from core.sources_documents_externes import noms_sources

    return ", ".join(noms_sources())


INDEX_CATEGORIES_OUTILS = (
    "Catégories : "
    + _categories_services_pour_index([
        ("google_gmail", "google_gmail"),
        ("google_docs", "google_docs"),
        ("google_sheets", "google_sheets"),
        ("google_slides", "google_slides"),
        ("google_calendar", "google_calendar"),
        ("google_chat", "google_chat"),
        ("google_classroom", "google_classroom"),
        ("google_people", "google_people"),
        ("microsoft_mcp", "microsoft_mcp (Microsoft Graph Entra, lecture seule)"),
        ("render_mcp", "render_mcp"),
        ("cloudflare_mcp", "cloudflare_mcp"),
        ("netlify_mcp", "netlify_mcp"),
        ("notion", "notion"),
        ("google_drive", "google_drive"),
        ("github", "github (dépôts privés, issues, pull requests, commits, écriture ; pour lire le code d'un dépôt public, le cloner avec execution_code)"),
        ("vercel", "vercel (sites et déploiements)"),
    ])
    + ", "
    "railway (services et logs), supabase (base de données et SQL), "
    "higgsfield (compte Higgsfield de l'utilisateur : images, vidéos et tout le catalogue Higgsfield), "
    "higgsfield_classinus (génération de vidéo Higgsfield par l'API de Classinus, sans connexion), "
    "serveurs_personnalises (serveurs MCP ajoutés par l'utilisateur lui-même, quel que soit leur nom, "
    "par exemple Render ou un CRM ; le nom du serveur figure dans la description de chaque outil), "
    "generation_documents, "
    "execution_code (lancer du code et des commandes, gérer, modifier et chercher dans des fichiers dans un espace de travail, cloner un dépôt GitHub public avec git pour le lire, traiter une image ou une photo envoyée par la personne : recadrer, redimensionner, convertir), "
    "navigateur (ouvrir un site web dans un vrai navigateur, le parcourir, cliquer, remplir un formulaire, "
    "prendre une capture d'écran d'une page ; pas pour chercher une information sur le web), "
    "montage_video (créer ou modifier une vidéo : couper, assembler, sous-titrer, effets, animations ; aussi les vidéos explicatives longues de plusieurs minutes, jusqu'à 5 minutes, dessinées scène par scène avec Manim ; "
    "pas pour chercher une vidéo sur le web), "
    "recherche_web (web, actualité, images et vidéos ; pas le premier réflexe "
    "pour trouver un livre ou un PDF), bibliotheque (documents/dossiers "
    "personnels), catalogue_public, documents_externes (TOUT livre, manuel, PDF, "
    "thèse ou article à trouver en ligne, hors de Classinus ; sources : "
    f"{_sources_documents_externes_pour_index()}), base_connaissance (Classinus lui même), "
    + ("pedagogie (réponses aux QCM, mode de la conversation), " if est_desactivee("bureau")
       else "pedagogie (avancement, signalements), ")
    + "configuration (règles, style, procédures, comportements), skills, memoire, "
    + ("" if _categorie_entierement_masquee("telephone_etudiant")
       else "telephone_etudiant (mobile, écran, concentration), ")
    + "historique "
    "(conversations passées), agent_applicatif (actions dans l'appli), minuteur (minuteurs dans la conversation), diagnostic_classtech (diagnostic téléphone et PC)."
)


def outils_de_la_categorie(nom_categorie, outils_candidats):
    """
    Sous-ensemble de `outils_candidats` (liste au format outils_pour_llm,
    voir mcp_tools.py) appartenant a `nom_categorie`. Verifie d'abord
    CATEGORIES_OUTILS (liste figee de noms), puis
    CATEGORIES_OUTILS_PAR_PREFIXE (prefixe de nom, voir "notion").
    Categorie inconnue -> liste vide : jamais un repli silencieux sur
    toute la liste, un nom de categorie invalide doit rester sans
    resultat plutot que de chercher partout sans que personne ne le sache.
    """
    if isinstance(nom_categorie, str) and nom_categorie.startswith("mcp_"):
        # Catégorie propre à un serveur ajouté par l'utilisateur (une par serveur).
        try:
            from connexions.mcp_personnalises import categorie_pour_outil
        except Exception:
            return logging.getLogger(__name__).warning("outils_de_la_categorie : erreur ignorée", exc_info=True) or []
        return [o for o in outils_candidats if categorie_pour_outil(o["function"]["name"]) == nom_categorie]
    noms_fixes = set(CATEGORIES_OUTILS.get(nom_categorie, []))
    prefixe = CATEGORIES_OUTILS_PAR_PREFIXE.get(nom_categorie)
    return [
        o for o in outils_candidats
        if o["function"]["name"] in noms_fixes
        or (prefixe and o["function"]["name"].startswith(prefixe))
    ]


# ---------------------------------------------------------------------------
# Groupes et dependances d'outils pour demander_outils (21/10/2026, demande
# Bourama). Donnees pures, lues par core/completion_outils.py : ajouter une
# ligne ici suffit, aucun code a toucher.
#
# GROUPES_OUTILS : outils qui doivent toujours etre donnes ENSEMBLE. Si
# demander_outils en trouve un, il donne aussi tous les autres du groupe
# (dans les deux sens). Seuls les outils reellement presents dans le
# catalogue autorise du tour sont ajoutes : un nom absent est ignore sans
# erreur. Les outils de memoire ne sont pas ici : ils sont deja donnes a
# chaque tour (voir NOMS_OUTILS_MEMOIRE_TOUJOURS_DISPONIBLES, routage_outils.py).
# marquer_sujet_clos et rappeler_* ne sont volontairement dans aucun groupe :
# main.py les force lui-meme selon la taille de l'historique.
# ---------------------------------------------------------------------------
# Outils donnes a CHAQUE tour a un utilisateur connecte, sans passer par
# demander_outils. Source unique : routage_outils.py les injecte dans la liste
# d'outils, et construction_system_prompt.py les nomme a l'IA pour qu'elle les
# appelle directement au lieu de les chercher. Ajouter un outil ici suffit pour
# les deux.
OUTILS_TOUJOURS_PRESENTS = (
    "memoire_sommaire", "memoire_lire", "memoire_ecrire", "memoire_completer",
)


GROUPES_OUTILS = {
    "ecran_pc": [
        "lire_ecran", "pointer_ecran", "marquer_ecran", "cliquer_ecran",
        "taper_clavier", "appuyer_touches", "ouvrir_application",
    ],
    "ecran_telephone": ["lire_ecran_telephone", "marquer_ecran_telephone"],
    "editeur": ["lire_editeur", "montrer_dans_editeur", "ecrire_dans_editeur"],
    "actions_application": [
        "executer_action_application", "executer_clic_generique",
        "montrer_element_application", "ecrire_dans_champ",
    ],
    "documents_externes": [
        "rechercher_document_externe", "lire_document_externe", "lire_document_internet_archive",
    ],
    "video": ["rechercher_video", "rechercher_video_libre", "lire_video"],
    "montage_video": ["video_lister_outils", "video_executer_outil", "video_importer_fichier_conversation",
                      "video_longue_creer", "video_longue_rendre_scene", "video_longue_assembler", "video_longue_etat"],
    "conversations_passees": ["lister_conversations_historique", "lire_conversation_historique"],
    "bibliotheque": [
        "gerer_document_bibliotheque", "gerer_dossier_bibliotheque", "gerer_fichier_conversation",
    ],
    "telephone": ["gerer_dossier_telephone", "explorer_dossier", "gerer_session_concentration"],
    "skills": ["gerer_skill", "gerer_comportement_public"],
    "site": ["generer_site_zip"],
}

# ---------------------------------------------------------------------------
# Familles de categories qui se combinent (03/11/2026, demande Bourama).
# Donnees pures, lues par core/consignes_outils.py. Quand demander_outils donne
# des outils d'une categorie listee ici, la reponse ajoute la consigne de cette
# categorie, et rappelle de demander aussi les categories "avec" que l'IA n'a
# pas encore. Pas de prompt systeme, pas de fusion de categories : l'IA garde
# des categories separees et sait seulement lesquelles vont ensemble.
#
# Une categorie peut avoir plusieurs partenaires dans "avec", et une meme
# categorie peut figurer dans plusieurs familles (les consignes s'ajoutent).
# Ajouter une famille = ajouter une ligne ici, aucun code a toucher.
# Chaque nom de categorie doit exister dans CATEGORIES_OUTILS ou
# CATEGORIES_OUTILS_PAR_PREFIXE (verifie par tests/test_consignes_outils.py).
# ---------------------------------------------------------------------------
FAMILLES_OUTILS = {
    "depots_et_code": {
        "github": {
            "avec": ["execution_code"],
            "consigne": (
                "Les outils GitHub servent à trouver et lister : les dépôts de l'utilisateur "
                "(action mes_depots), la recherche d'un dépôt public (action chercher_depots), "
                "les issues, les pull requests et les commits. Pour récupérer le code d'un dépôt "
                "public, ou le modifier et le tester, combine-les avec l'exécution de code : "
                "trouve le dépôt avec GitHub, puis clone-le avec git dans l'espace d'exécution de code."
            ),
        },
        "execution_code": {
            "avec": ["github"],
            "consigne": (
                "L'exécution de code lance du code et des commandes dans un espace de travail. "
                "Pour cloner un dépôt public, trouve d'abord son adresse avec les outils GitHub "
                "(recherche d'un dépôt, liste des dépôts de l'utilisateur), puis clone-le ici avec git."
            ),
        },
    },
}

# DEPENDANCES_OUTILS : un outil qui exige qu'un autre soit appele AVANT lui
# (sens unique). {outil: [outils a donner avec lui]}. Pour les serveurs MCP
# dont le catalogue est trop grand pour une liste a la main, voir
# FOURNISSEURS_PARAMETRES_PAR_PREFIXE juste en dessous.
DEPENDANCES_OUTILS = {
    # Notion : lire d'abord la source avec notion-fetch (schema et adresse).
    "notion-query-multiple-data-sources": ["notion-fetch"],
    "modifier_document_conversation": ["gerer_execution_code"],  # secours (25/12)
}

# FOURNISSEURS_PARAMETRES_PAR_PREFIXE : pour les serveurs MCP personnels, un
# outil dont un parametre OBLIGATOIRE est un identifiant (projectId,
# serviceId...) a besoin de l'outil qui fournit cet identifiant. Regle par
# parametre et non par outil : elle couvre aussi les outils ajoutes plus tard
# par le serveur (schemas lus en direct, voir mcp_tools.py). Verifie le
# 21/10/2026 sur les schemas reels de Railway, Vercel et Supabase.
# {prefixe de nom: {parametre obligatoire: outil qui le fournit}}
FOURNISSEURS_PARAMETRES_PAR_PREFIXE = {
    "railway_": {
        "projectId": "railway_list-projects",
        "serviceId": "railway_list-services",
        "environmentId": "railway_list-services",
    },
    "vercel_": {
        "teamId": "vercel_list_teams",
        "projectId": "vercel_list_projects",
    },
    "supabase_": {
        "project_id": "supabase_list_projects",
    },
}

# ---------------------------------------------------------------------------
# Regle GENERALE des identifiants (27/10/2026, demande Bourama) : elle
# s'applique toute seule a TOUT serveur MCP, integre ou personnalise, y
# compris ceux qui seront ajoutes plus tard. Quand un outil exige un
# parametre obligatoire qui est un identifiant (workflowId, service_id,
# project-id, ou simplement id), le module core/completion_outils.py lit le
# schema reel de l'outil, cherche dans le MEME serveur l'outil de lecture qui
# fournit cet identifiant (list_workflows pour workflowId) et le donne avec.
# Les regles ecrites a la main plus haut (FOURNISSEURS_PARAMETRES_PAR_PREFIXE,
# DEPENDANCES_OUTILS) restent prioritaires : la regle generale ne fait que
# completer ce qu'elles ne couvrent pas. Donnees pures, rien a coder pour
# ajuster.
# ---------------------------------------------------------------------------

# Verbes (premier mot du vrai nom de l'outil, sans le prefixe de Classinus) des
# outils de lecture qui peuvent fournir un identifiant.
VERBES_FOURNISSEURS_IDENTIFIANTS = ("list", "search", "find", "query", "lookup", "browse")

# Mots interchangeables pour les identifiants : un serveur qui appelle
# « workspace » ce qu'un outil appelle « team » reste couvert. Utilise
# seulement quand aucun outil ne porte exactement le nom de l'identifiant.
SYNONYMES_IDENTIFIANTS = (
    {"team", "workspace", "organization", "org", "owner", "account"},
)

# Nombre maximal d'outils fournisseurs ajoutes pour un seul identifiant.
PLAFOND_FOURNISSEURS_PAR_IDENTIFIANT = 3
