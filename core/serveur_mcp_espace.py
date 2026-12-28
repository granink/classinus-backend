"""
Serveur MCP public "Mon espace" (Partie 3 du chantier MCP externe --
Bourama, 16/08/2026), pour Classinus exclusivement (dépôts clovis-backend +
classgpt-frontend, sans rapport avec djiguigne-backend/djiguigne-ai).

But : exposer à un client MCP externe (Claude, connecté par
l'utilisateur en dehors de l'app Classinus) les fonctionnalités de "Mon
espace" -- Bibliothèque, Ma mémoire, Mes comportements, Historique --
pour qu'il puisse les consulter/gérer sans repasser par l'interface web.

Différence fondamentale avec core/serveur_mcp_generation.py (serveur MCP
INTERNE, utilisé par la boucle d'appel d'outils du LLM de Classinus
lui-même pendant une conversation dans l'app, monté en localhost
uniquement -- voir _url_generation dans registre_outils.py) : ce
serveur-ci est destiné à être monté sur une route PUBLIQUE (voir Partie
1, squelette du serveur MCP public) derrière une authentification
externe réelle (voir Partie 2), pas juste des query params user_id/
agent_id injectés serveur-côté. Tant que les Parties 1/2 ne sont pas
branchées, ce fichier est autonome et suppose que `ctx` fournit déjà un
user_id de confiance (voir _user_id_authentifie ci-dessous -- à
brancher sur le vrai mécanisme d'auth externe une fois la Partie 2
prête, actuellement un simple relais du query param en attendant).

Convention reprise des serveurs MCP existants (voir docstring de
core/registre_outils.py et de serveur_mcp_generation.py) : la logique
Supabase est dupliquée ici plutôt qu'importée depuis les fichiers
api/*.py -- seuls les modules core/*.py (jamais api/*.py) sont
réutilisés, quand ils existent déjà (core/comportements_etudiants.py,
core/bibliotheque_fichiers.py, core/bibliotheque_rag.py,
core/codes_partage.py, core/bibliotheque_programme.py).

Liens bibliothèque <-> programme <-> comportements (16/08/2026, demande
Bourama) : voir core/bibliotheque_programme.py pour la logique
(classement many-to-many bibliothèque/programme, propriétaire des liens
de comportement). documents_programme (ancien mécanisme titre+lien
rattaché uniquement à un chapitre) n'est pas touché ni remplacé -- ce
qui suit s'ajoute en parallèle, la coexistence est assumée.

Classinus est mono-agent (agent Lirinus de l'ancien système
établissement/enseignant/étudiant : n'existe pas ici, résidu
djiguigne/api/roles.py obsolète depuis l'isolation du 12/08) --
AGENT_ID_ESPACE ci-dessous est une constante fixe ("clovis"), jamais un
paramètre fourni par l'appelant, cohérent avec AGENT_ID_PAR_DEFAUT déjà
en dur ailleurs (core/main.py, core/diagnostic.py, core/configuration.py,
core/retriever.py).

consulter_bibliotheque (recherche RAG dans la bibliothèque perso) et
lire_document_bibliotheque_en_entier existaient déjà côté agent interne
(core/serveur_mcp_generation.py) -- dupliqués ici le 18/08/2026 (demande
explicite de Bourama), même chose pour consulter_comportement,
chercher_dans_base_connaissances, lire_article_connaissance,
liste_articles_connaissance et consulter_matiere_active. Ce fichier
couvre donc désormais : bibliothèque (recherche + gestion complète),
mémoire (lire/modifier/effacer), comportements (lister/consulter/
ajouter/modifier/supprimer), historique (lecture seule, fils de
conversation), base de connaissances de l'agent (lecture seule), et
matière active débloquée par l'utilisateur.

Outils sensibles (écriture/suppression) : pas de boucle LLM interne ici
pour intercepter un appel avant exécution comme le fait core/main.py
via OUTILS_SENSIBLES (core/registre_outils.py) -- ce mécanisme est
propre à l'agent interne, pas transposable. Remplacé par l'annotation
MCP standard `destructive_hint=True` (voir mcp.types.ToolAnnotations),
signal que tout client MCP correctement implémenté (dont Claude) utilise
pour demander confirmation à l'utilisateur avant d'appeler l'outil.
"""

import logging
import os
import tempfile

import requests

from mcp.server.mcpserver import MCPServer as FastMCP, Context
from mcp.types import ToolAnnotations
from supabase import create_client, ClientOptions
from client_http_supabase import nouveau_client_http_supabase

from core.mcp_auth_public import (
    CHEMIN_AUTH_MCP_ESPACE,
    VerificateurJetonSupabase,
    construire_auth_settings,
    user_id_depuis_contexte as _user_id_verifie,
)
# Fonctionnalité "Programme" désactivée et isolée le 29/08/2026 (demande
# Bourama) -- voir _desactive_programme/LISEZ_MOI_NE_JAMAIS_REUTILISER.md.
# Anciens imports (ne jamais réactiver) :
#   from core.programme_llm import lister_mes_programmes_legers, obtenir_structure_programme,
#       obtenir_chapitres_matiere, obtenir_contenu_chapitre, obtenir_examens_programme
#   from core.programme_ecriture import ajouter_programme, modifier_programme, supprimer_programme,
#       ajouter_matiere, modifier_matiere, supprimer_matiere, ajouter_chapitre, modifier_chapitre,
#       supprimer_chapitre, ajouter_document, modifier_document, supprimer_document,
#       ajouter_exercice, modifier_exercice, supprimer_exercice, ajouter_examen, modifier_examen,
#       supprimer_examen, annuler_derniere_modification
from core.bibliotheque_fichiers import (
    enregistrer_fichier as _enregistrer_fichier,
    enregistrer_lien as _enregistrer_lien,
    lister_fichiers as _lister_fichiers,
    supprimer_fichier as _supprimer_fichier,
)
from core.bibliotheque_rag import (
    indexer_pdf_bibliotheque as _indexer_pdf_bibliotheque,
    indexer_texte_bibliotheque as _indexer_texte_bibliotheque,
    indexer_transcription_bibliotheque as _indexer_transcription_bibliotheque,
    chercher_bibliotheque as _chercher_bibliotheque,
    lire_document_bibliotheque_en_entier as _lire_document_bibliotheque_en_entier,
    formater_source_bibliotheque as _formater_source_bibliotheque,
)
from core.description_multimedia import (
    decrire_image_bibliotheque as _decrire_image_bibliotheque,
    transcrire_audio_bibliotheque as _transcrire_audio_bibliotheque,
)
from core.adresses_protegees import noter_personne, pour_lecture_interne
from core.fonctions_desactivees import retirer_du_serveur_mcp
from core.codes_partage import (
    propager_fichier_range_dossier as _propager_fichier_range_dossier,
)
# 24/11/2026 : le catalogue public des skills travaille sur la table skills (core/skills_publics.py).
# Le rattachement d'un comportement/document à un emplacement du programme
# dépendait de core/bibliotheque_programme.py, retiré du code actif.
# Stub volontaire : plus aucun type de lien/emplacement n'est autorisé,
# et les libellés déjà en base sont résolus à None au lieu de planter.
TYPES_LIEN_COMPORTEMENT: tuple[str, ...] = ()


def _libelle_emplacement(lien_type, lien_id):
    return None


# _proprietaire_lien_comportement retirée le 29/08/2026 (demande Bourama) :
# plus aucun appelant depuis le retrait de clovis_attacher_comportement_espace
# et le nettoyage de clovis_ajouter_comportement_espace (les deux seuls
# endroits qui vérifiaient la propriété d'un emplacement du programme).


def _lister_emplacements_document(fichier_id):
    return []
from core.dossiers_bibliotheque import (
    _proprietaire_dossier,
    creer_dossier as _creer_dossier,
    dossier_recu_masque as _dossier_recu_masque,
    lister_dossiers_visibles as _lister_dossiers,
    lister_fichiers_ids_visibles as _lister_fichiers_ids_dossier,
    ranger_fichier as _ranger_fichier,
    renommer_dossier as _renommer_dossier,
    retirer_fichier as _retirer_fichier,
    supprimer_dossier as _supprimer_dossier,
)

_SUPABASE_URL = os.environ.get("SUPABASE_URL")
_SUPABASE_SECRET = os.environ.get("SUPABASE_SECRET")
_supabase = create_client(_SUPABASE_URL, _SUPABASE_SECRET, options=ClientOptions(httpx_client=nouveau_client_http_supabase()))

# Clovis mono-agent : voir docstring en tête de fichier. Fixe, jamais un
# paramètre exposé aux outils ci-dessous.
AGENT_ID_ESPACE = "clovis"

# 17/08 (Bourama : "il faut qu'on puisse uploader tout") -- whitelist
# retirée, comme côté api/bibliotheque_utilisateur.py (à garder en
# phase si ça change là-bas). Seule la taille reste contrôlée.

mcp_espace = FastMCP(
    name="espace",
    token_verifier=VerificateurJetonSupabase(),
    auth=construire_auth_settings(CHEMIN_AUTH_MCP_ESPACE),
)

# RAPPEL NON NEGOCIABLE (Bourama, 18/08) -- POUR NE PAS OUBLIER :
# tout NOUVEL outil ajoute n'importe ou dans ce depot (ici, dans
# core/serveur_mcp_generation.py, ou ailleurs) doit systematiquement
# faire l'objet d'une question explicite a Bourama : "cet outil doit-il
# aussi etre expose sur le serveur MCP PUBLIC (ce fichier, mcp_espace) ?"
# -- jamais suppose oui, jamais suppose non, jamais ajoute ici sans
# validation prealable. Objectif : ne jamais en oublier un par
# inattention au fil des sessions futures.


def _user_id_authentifie(ctx: Context) -> str | None:
    """
    Point d'entrée UNIQUE pour récupérer l'identité de l'appelant dans ce
    fichier. Rebranché (voir Partie 2, core/mcp_auth_public.py) sur la
    vraie vérification de jeton OAuth Supabase : l'identité vient du jeton
    déjà validé par la librairie mcp, jamais d'un paramètre "user_id" fourni
    en clair par l'appelant.
    """
    return noter_personne(_user_id_verifie(ctx))


# --- Bibliothèque personnelle -----------------------------------------
# consulter_bibliotheque et lire_document_bibliotheque_en_entier
# existaient déjà côté agent interne (core/serveur_mcp_generation.py),
# dupliqués ici le 18/08 (demande explicite de Bourama) pour qu'un
# client MCP externe puisse aussi chercher par contenu dans la
# bibliothèque, pas seulement lister/gérer ses entrées.

@mcp_espace.tool(
    name="clovis_consulter_bibliotheque",
    title="Consulter la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True),
)
def consulter_bibliotheque(question: str, ctx: Context) -> str:
    """
    Cherche dans la bibliothèque personnelle de documents de cet
    utilisateur (section "Bibliothèque" de "Mon espace") les passages
    les plus pertinents pour répondre à `question`. Renvoie les extraits
    trouvés, chacun accompagné du nom et du lien de son document
    d'origine -- si tu juges utile de montrer un document en entier
    plutôt que de le résumer, inclus son lien dans ta réponse
    (![nom du fichier](url) pour une image, [nom du fichier](url) pour
    les autres types) -- le texte entre crochets DOIT être le vrai nom
    du fichier, jamais l'URL elle-même. Renvoie un message si rien de
    pertinent n'a été trouvé.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    try:
        resultats = _chercher_bibliotheque(question, user_id=user_id)
    except Exception as e:
        logging.error(f"ERREUR outil consulter_bibliotheque : {e}")
        return "Erreur : la recherche dans la bibliothèque a échoué, réessaie."
    if not resultats:
        return "Rien de pertinent trouvé dans la bibliothèque pour cette question."
    blocs = []
    for r in resultats:
        bloc = r["contenu"]
        source = _formater_source_bibliotheque(r)
        if source:
            bloc += f"\n{source}"
        blocs.append(bloc)
    return "\n\n---\n\n".join(blocs)


@mcp_espace.tool(
    name="clovis_lire_document_bibliotheque_en_entier",
    title="Lire un document en entier",
    annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True),
)
def lire_document_bibliotheque_en_entier(fichier_id: str, ctx: Context) -> str:
    """
    Renvoie le texte COMPLET d'un document de la bibliothèque
    personnelle, identifié par son `fichier_id` (vu via
    consulter_bibliotheque ou lister_bibliotheque). À utiliser quand les
    extraits de consulter_bibliotheque ne suffisent pas et qu'il te faut
    le contenu intégral du document.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    try:
        texte = _lire_document_bibliotheque_en_entier(fichier_id, user_id=user_id)
    except Exception as e:
        logging.error(f"ERREUR outil lire_document_bibliotheque_en_entier : {e}")
        return "Erreur : impossible de lire ce document, réessaie."
    if texte is None:
        return "Document introuvable, ou ne t'appartient pas."
    return texte


@mcp_espace.tool(
    name="clovis_lister_bibliotheque",
    title="Lister la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True),
)
def lister_bibliotheque(ctx: Context, limit: int = 20, offset: int = 0) -> str:
    """
    Liste les documents/liens/notes de la bibliothèque personnelle de cet
    utilisateur (section "Bibliothèque" de "Mon espace"), sans effectuer
    de recherche par contenu (voir consulter_bibliotheque pour ça).
    Renvoie pour chaque entrée : id, description, type, date d'ajout.
    Résultats paginés : `limit` (défaut 20, max 100) entrées à partir de
    `offset` (défaut 0). Si d'autres entrées existent au-delà, un rappel
    est ajouté en fin de réponse avec l'offset suivant à utiliser.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    try:
        # CORRECTIF 02/09/2026 : origine="bibliotheque" -> exclut_origine=
        # "chat", pour que les nouvelles origines "publique"/"code_partage"/
        # "ia_generee" restent visibles ici (voir bibliotheque_fichiers.py).
        fichiers = _lister_fichiers("utilisateur", user_id=user_id, exclut_origine="chat")
    except Exception as e:
        logging.error(f"ERREUR outil lister_bibliotheque : {e}")
        return "Erreur : impossible de lister la bibliothèque, réessaie."
    if not fichiers:
        return "Bibliothèque vide pour l'instant."
    total = len(fichiers)
    page = fichiers[offset:offset + limit]
    lignes = []
    for f in page:
        ligne = (
            f"- {f.get('description') or f.get('nom_fichier')} "
            f"({f.get('type_mime', 'inconnu')}, ajouté le {f.get('created_at', '?')})"
        )
        emplacements = _lister_emplacements_document(f["id"])
        if emplacements:
            ligne += " | classé dans : " + ", ".join(e["libelle"] for e in emplacements)
        ligne += f" [id: {f['id']}]"
        lignes.append(ligne)
    resultat = "\n".join(lignes)
    if offset + limit < total:
        resultat += (
            f"\n\n({offset + 1}-{offset + len(page)} sur {total}. "
            f"Pour la suite : offset={offset + limit}.)"
        )
    return resultat


@mcp_espace.tool(
    name="clovis_ajouter_lien_bibliotheque",
    title="Ajouter un lien à la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=True),
)
def ajouter_lien_bibliotheque(url: str, titre: str, ctx: Context) -> str:
    """
    Ajoute un lien à la bibliothèque personnelle de cet utilisateur.
    `url` : l'adresse à enregistrer. `titre` : nom donné à cette entrée
    (utilise l'URL elle-même si aucun titre pertinent n'est fourni).
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    url = (url or "").strip()
    if not url:
        return "Erreur : url manquante."
    titre_final = (titre or url).strip()
    try:
        ligne = _enregistrer_lien(
            url=url,
            nom_fichier=titre_final,
            niveau="utilisateur",
            uploade_par=user_id,
            user_id=user_id,
            description=titre_final,
        )
    except Exception as e:
        logging.error(f"ERREUR outil ajouter_lien_bibliotheque : {e}")
        return "Erreur : impossible d'enregistrer ce lien, réessaie."
    return f"Lien ajouté (id {ligne['id']})."


@mcp_espace.tool(
    name="clovis_ajouter_texte_bibliotheque",
    title="Ajouter une note à la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=True),
)
def ajouter_texte_bibliotheque(contenu: str, titre: str, ctx: Context) -> str:
    """
    Ajoute une note de texte libre à la bibliothèque personnelle de cet
    utilisateur (immédiatement consultable par consulter_bibliotheque).
    `contenu` : le texte à enregistrer. `titre` : nom donné à cette note.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    contenu = (contenu or "").strip()
    if not contenu:
        return "Erreur : contenu vide."
    titre = (titre or "").strip()
    nom_fichier = f"{titre or 'Note'}.txt"
    description = titre or (contenu[:80] + ("…" if len(contenu) > 80 else ""))
    try:
        ligne = _enregistrer_fichier(
            contenu=contenu.encode("utf-8"),
            nom_fichier=nom_fichier,
            type_mime="text/plain",
            niveau="utilisateur",
            uploade_par=user_id,
            user_id=user_id,
            description=description,
        )
    except Exception as e:
        logging.error(f"ERREUR outil ajouter_texte_bibliotheque : {e}")
        return "Erreur : impossible d'enregistrer cette note, réessaie."
    try:
        _indexer_texte_bibliotheque(contenu, fichier_id=ligne["id"], user_id=user_id)
    except Exception as e:
        logging.error(f"ERREUR vectorisation ajouter_texte_bibliotheque : {e}")
    return f"Note ajoutée (id {ligne['id']})."


@mcp_espace.tool(
    name="clovis_ajouter_document_bibliotheque",
    title="Ajouter un fichier à la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=True),
)
def ajouter_document_bibliotheque(
    nom_fichier: str, type_mime: str, ctx: Context,
    titre: str = "", description: str = "",
    contenu_base64: str = "", url_fichier: str = "",
    type_emplacement: str = "", emplacement_id: str = "",
) -> str:
    """
    Ajoute un fichier (PDF, image, audio ou vidéo) à la bibliothèque
    personnelle de cet utilisateur -- même effet que s'il l'avait
    uploadé lui-même depuis "Mon espace".

    IMPORTANT -- ne jamais demander nom_fichier ni type_mime à
    l'utilisateur, ce sont des détails techniques qu'il n'a pas à
    connaître : déduis-les TOUJOURS toi-même du contexte déjà présent
    dans la conversation. `nom_fichier` (avec son extension, ex.
    "cours_svt.pdf") : reprends le nom donné entre crochets juste après
    un upload ("[Document joint : cours_svt.pdf]", "[Image jointe :
    ...]", etc.), ou à défaut l'extension visible à la fin de
    `url_fichier` lui-même. `type_mime` (ex. "application/pdf",
    "image/png", "audio/mpeg", "video/mp4") : déduis-le de cette même
    extension (mapping standard extension -> type MIME) -- n'importe
    quel type de fichier est accepté, pas seulement ceux cités en
    exemple. Ces deux champs restent obligatoires pour l'outil, mais
    c'est TOI qui les remplis, jamais l'utilisateur.

    SI AUCUN FICHIER N'A ÉTÉ JOINT DU TOUT dans cette conversation
    (aucun "[Document joint : ...]", "[Image jointe : ...]", etc. --
    donc ni nom ni URL disponibles nulle part) : n'appelle PAS cet
    outil et ne demande surtout pas de lien ou de contenu base64 (trop
    technique). Dis simplement à l'utilisateur d'uploader/joindre le
    fichier dans la conversation, rien d'autre -- une fois joint, tu
    pourras l'ajouter directement sans lui redemander quoi que ce soit.

    Fournir SOIT `url_fichier` SOIT `contenu_base64` (jamais les deux à
    vide) : `url_fichier` -- lien réel d'un fichier déjà joint dans
    CETTE conversation (celui donné entre crochets "[Lien réel du
    fichier : ...]" après un upload chat) -- à privilégier
    systématiquement quand ce lien est disponible, le fichier est alors
    récupéré directement par le serveur, sans jamais faire transiter son
    contenu par le modèle. `contenu_base64` -- contenu du fichier encodé
    en base64 (jamais de contenu brut binaire), seulement si aucun lien
    réel n'existe déjà (fichier généré ou fourni autrement). `titre`/
    `description` : vraiment optionnels, propose-les si tu veux mais ne
    bloque jamais dessus -- repli automatique sur le nom du fichier si
    absents. Limite : 50 Mo. `type_emplacement`/`emplacement_id` :
    optionnels -- si fournis
    ("programme"/"matiere"/"chapitre"/"exercice"/"examen" + son id),
    classe directement ce document à cet endroit du programme dès
    l'ajout (équivalent à appeler classer_document_dans_programme
    juste après).
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."

    type_mime = (type_mime or "").strip().lower()
    if not type_mime:
        return "Erreur : type de fichier manquant."

    url_fichier = (url_fichier or "").strip()
    contenu_base64 = (contenu_base64 or "").strip()
    if not url_fichier and not contenu_base64:
        return "Erreur : fournis url_fichier (lien réel d'un fichier déjà joint dans la conversation) ou contenu_base64."

    if url_fichier:
        try:
            reponse = requests.get(pour_lecture_interne(url_fichier), timeout=30)
            reponse.raise_for_status()
            contenu = reponse.content
        except Exception as e:
            logging.error(f"ERREUR outil ajouter_document_bibliotheque (url_fichier={url_fichier}) : {e}")
            return "Erreur : impossible de récupérer le fichier à cette URL."
    else:
        import base64
        try:
            contenu = base64.b64decode(contenu_base64, validate=True)
        except Exception:
            return logging.getLogger(__name__).warning("ajouter_document_bibliotheque : erreur ignorée", exc_info=True) or "Erreur : contenu_base64 invalide (doit être du base64 valide)."

    if len(contenu) == 0:
        return "Erreur : fichier vide."
    # Limite de taille (50 Mo) retirée le 23/09/2026 (demande Bourama, "partout").

    nom_original = (nom_fichier or "fichier").strip()
    titre = (titre or "").strip()
    description = (description or "").strip()
    description_finale = (
        f"{titre} — {description}" if titre and description
        else (description or titre or nom_original)
    )

    try:
        ligne = _enregistrer_fichier(
            contenu=contenu,
            nom_fichier=nom_original,
            type_mime=type_mime,
            niveau="utilisateur",
            uploade_par=user_id,
            user_id=user_id,
            description=description_finale,
        )
    except Exception as e:
        logging.error(f"ERREUR outil ajouter_document_bibliotheque : {e}")
        return "Erreur : impossible d'enregistrer ce fichier, réessaie."

    if type_mime == "application/pdf":
        chemin_temp = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(contenu)
                chemin_temp = tmp.name
            _indexer_pdf_bibliotheque(chemin_temp, fichier_id=ligne["id"], user_id=user_id)
        except Exception as e:
            # Non bloquant, même logique que api/bibliotheque_utilisateur.py :
            # le fichier est déjà stocké, seule la recherche par contenu
            # (consulter_bibliotheque) sera indisponible pour celui-ci.
            logging.error(f"ERREUR vectorisation ajouter_document_bibliotheque (fichier_id={ligne['id']}) : {e}")
        finally:
            if chemin_temp:
                try:
                    os.remove(chemin_temp)
                except OSError:
                    pass
    elif type_mime.startswith("image/"):
        try:
            description_image = _decrire_image_bibliotheque(contenu, type_mime)
            if description_image:
                _indexer_texte_bibliotheque(description_image, fichier_id=ligne["id"], user_id=user_id)
        except Exception as e:
            logging.error(f"ERREUR vectorisation image ajouter_document_bibliotheque (fichier_id={ligne['id']}) : {e}")
    elif type_mime.startswith("audio/"):
        try:
            segments_audio = _transcrire_audio_bibliotheque(contenu, nom_original)
            if segments_audio:
                _indexer_transcription_bibliotheque(segments_audio, fichier_id=ligne["id"], user_id=user_id)
        except Exception as e:
            logging.error(f"ERREUR vectorisation audio ajouter_document_bibliotheque (fichier_id={ligne['id']}) : {e}")

    message = f"Fichier ajouté (id {ligne['id']})."
    # Classement dans le programme désactivé le 29/08/2026 (demande Bourama,
    # voir _desactive_programme/LISEZ_MOI_NE_JAMAIS_REUTILISER.md) --
    # type_emplacement/emplacement_id restent acceptés en paramètres pour ne
    # pas casser la signature de l'outil, mais ne font plus rien.
    if type_emplacement and emplacement_id:
        message += " Attention : le classement dans le programme n'est plus disponible."
    return message


@mcp_espace.tool(
    name="clovis_supprimer_document_bibliotheque",
    title="Supprimer un document de la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=True, open_world_hint=True),
)
def supprimer_document_bibliotheque(fichier_id: str, ctx: Context) -> str:
    """
    Supprime DÉFINITIVEMENT un document/lien/note de la bibliothèque
    personnelle de cet utilisateur, à partir de son id (voir
    lister_bibliotheque). SENSIBLE : le client doit confirmer avec
    l'utilisateur avant d'appeler cet outil.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    try:
        res = (
            _supabase.table("fichiers_uploades")
            .select("user_id")
            .eq("id", fichier_id)
            .maybe_single()
            .execute()
        )
    except Exception as e:
        logging.error(f"ERREUR outil supprimer_document_bibliotheque (lecture) : {e}")
        return "Erreur : impossible de supprimer ce document, réessaie."
    if not res or not res.data:
        return "Ce document est introuvable."
    if res.data["user_id"] != user_id:
        return "Ce document ne t'appartient pas."
    try:
        _supprimer_fichier(fichier_id)
    except Exception as e:
        logging.error(f"ERREUR outil supprimer_document_bibliotheque (suppression) : {e}")
        return "Erreur : impossible de supprimer ce document, réessaie."
    return "Document supprimé."


# Outils "clovis_classer_document_dans_programme" et
# "clovis_retirer_document_du_programme" retirés le 29/08/2026 (demande
# Bourama) : dépendaient de core/bibliotheque_programme.py, désormais
# isolé et désactivé -- voir
# _desactive_programme/LISEZ_MOI_NE_JAMAIS_REUTILISER.md.


# --- Dossiers de la bibliothèque personnelle (22/08, demande Bourama) --
# Organisation en dossiers/sous-dossiers, séparée du classement dans le
# programme ci-dessus. Un fichier peut être dans plusieurs dossiers à la
# fois. Voir core/dossiers_bibliotheque.py pour la logique complète et
# le comportement de suppression (un fichier plus rattaché à aucun autre
# dossier est supprimé avec le dossier, confirmé par Bourama).

@mcp_espace.tool(
    name="clovis_lister_dossiers_bibliotheque",
    title="Lister les dossiers de la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True),
)
def lister_dossiers_bibliotheque(ctx: Context) -> str:
    """
    Liste tous les dossiers de la bibliothèque personnelle de cet
    utilisateur, avec leur arborescence (dossier parent) et le nombre de
    fichiers directement rangés dans chacun. Pour voir le CONTENU d'un
    dossier précis (fichiers + sous-dossiers), utilise
    consulter_dossier_bibliotheque avec son id.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    try:
        dossiers = _lister_dossiers(user_id)
    except Exception as e:
        logging.error(f"ERREUR outil lister_dossiers_bibliotheque : {e}")
        return "Erreur : impossible de lister les dossiers, réessaie."
    if not dossiers:
        return "Aucun dossier pour l'instant."
    par_id = {d["id"]: d for d in dossiers}
    lignes = []
    for d in dossiers:
        parent = par_id.get(d["dossier_parent_id"])
        chemin = f"{parent['nom']} > {d['nom']}" if parent else d["nom"]
        nb_fichiers = len(_lister_fichiers_ids_dossier(d["id"], user_id))
        lignes.append(f"- {chemin} [id: {d['id']}] ({nb_fichiers} fichier(s) direct(s))")
    return "\n".join(lignes)


@mcp_espace.tool(
    name="clovis_consulter_dossier_bibliotheque",
    title="Consulter un dossier de la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True),
)
def consulter_dossier_bibliotheque(dossier_id: str, ctx: Context) -> str:
    """
    Liste le contenu direct d'un dossier précis de la bibliothèque
    personnelle : ses sous-dossiers et ses fichiers (description, type,
    id). Ne descend pas récursivement dans les sous-dossiers, rappelle
    cet outil avec l'id d'un sous-dossier pour y entrer.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    proprietaire = _proprietaire_dossier(dossier_id)
    if proprietaire is None or _dossier_recu_masque(dossier_id, user_id):
        return "Ce dossier est introuvable."
    if proprietaire != user_id:
        return "Ce dossier ne t'appartient pas."
    try:
        dossiers = _lister_dossiers(user_id)
        sous_dossiers = [d for d in dossiers if d["dossier_parent_id"] == dossier_id]
        fichier_ids = _lister_fichiers_ids_dossier(dossier_id, user_id)
    except Exception as e:
        logging.error(f"ERREUR outil consulter_dossier_bibliotheque : {e}")
        return "Erreur : impossible de consulter ce dossier, réessaie."

    lignes = []
    for sd in sous_dossiers:
        lignes.append(f"- [dossier] {sd['nom']} [id: {sd['id']}]")
    for f_id in fichier_ids:
        try:
            res = _supabase.table("fichiers_uploades").select("nom_fichier, description, type_mime").eq("id", f_id).maybe_single().execute()
        except Exception as e:
            logging.error(f"ERREUR outil consulter_dossier_bibliotheque (lecture fichier {f_id}) : {e}")
            continue
        if not res or not res.data:
            continue
        f = res.data
        lignes.append(f"- [fichier] {f.get('description') or f.get('nom_fichier')} ({f.get('type_mime', 'inconnu')}) [id: {f_id}]")
    if not lignes:
        return "Ce dossier est vide."
    return "\n".join(lignes)


@mcp_espace.tool(
    name="clovis_ajouter_dossier_bibliotheque",
    title="Créer un dossier dans la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=True),
)
def ajouter_dossier_bibliotheque(nom: str, dossier_parent_id: str = "", ctx: Context = None) -> str:
    """
    Crée un dossier dans la bibliothèque personnelle de cet utilisateur.
    `dossier_parent_id` (optionnel) : id d'un dossier existant pour créer
    un SOUS-dossier dedans ; laisse vide pour un dossier à la racine.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    nom = (nom or "").strip()
    if not nom:
        return "Erreur : nom de dossier manquant."
    parent_id = (dossier_parent_id or "").strip() or None
    if parent_id:
        proprietaire = _proprietaire_dossier(parent_id)
        if proprietaire is None:
            return "Erreur : le dossier parent indiqué est introuvable."
        if proprietaire != user_id:
            return "Erreur : ce dossier parent ne t'appartient pas."
    try:
        dossier = _creer_dossier(user_id, nom, parent_id)
    except Exception as e:
        logging.error(f"ERREUR outil ajouter_dossier_bibliotheque : {e}")
        return "Erreur : impossible de créer ce dossier, réessaie."
    return f"Dossier « {nom} » créé [id: {dossier['id']}]."


@mcp_espace.tool(
    name="clovis_renommer_dossier_bibliotheque",
    title="Renommer un dossier de la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=True),
)
def renommer_dossier_bibliotheque(dossier_id: str, nouveau_nom: str, ctx: Context) -> str:
    """Renomme un dossier de la bibliothèque personnelle de cet utilisateur."""
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    proprietaire = _proprietaire_dossier(dossier_id)
    if proprietaire is None:
        return "Ce dossier est introuvable."
    if proprietaire != user_id:
        return "Ce dossier ne t'appartient pas."
    nouveau_nom = (nouveau_nom or "").strip()
    if not nouveau_nom:
        return "Erreur : nouveau nom manquant."
    try:
        _renommer_dossier(dossier_id, nouveau_nom)
    except Exception as e:
        logging.error(f"ERREUR outil renommer_dossier_bibliotheque : {e}")
        return "Erreur : impossible de renommer ce dossier, réessaie."
    return f"Dossier renommé en « {nouveau_nom} »."


@mcp_espace.tool(
    name="clovis_ranger_fichier_dans_dossier",
    title="Ranger un fichier dans un dossier",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=True),
)
def ranger_fichier_dans_dossier(fichier_id: str, dossier_id: str, ctx: Context) -> str:
    """
    Range un fichier de la bibliothèque personnelle dans un dossier. Un
    fichier peut être rangé dans plusieurs dossiers à la fois : ranger
    un fichier déjà présent ailleurs l'ajoute simplement à ce dossier en
    plus, sans le retirer des autres.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    proprietaire = _proprietaire_dossier(dossier_id)
    if proprietaire is None:
        return "Ce dossier est introuvable."
    if proprietaire != user_id:
        return "Ce dossier ne t'appartient pas."
    try:
        res = _supabase.table("fichiers_uploades").select("user_id").eq("id", fichier_id).maybe_single().execute()
    except Exception as e:
        logging.error(f"ERREUR outil ranger_fichier_dans_dossier (lecture fichier) : {e}")
        return "Erreur : impossible de ranger ce fichier, réessaie."
    if not res or not res.data:
        return "Ce fichier est introuvable."
    if res.data["user_id"] != user_id:
        return "Ce fichier ne t'appartient pas."
    try:
        _ranger_fichier(fichier_id, dossier_id)
    except Exception as e:
        logging.error(f"ERREUR outil ranger_fichier_dans_dossier : {e}")
        return "Erreur : impossible de ranger ce fichier, réessaie."
    # CORRECTIF 07/09/2026 (bug remonte par Bourama) : meme trou que
    # core/outils_bibliotheque.py -- ce chemin (MCP) ne declenchait jamais
    # la propagation vers les receveurs d'un code partage.
    try:
        _propager_fichier_range_dossier(fichier_id, dossier_id, user_id)
    except Exception as e:
        logging.error(f"ERREUR propagation dossier partagé (MCP ranger_fichier_dans_dossier, fichier {fichier_id}, dossier {dossier_id}) : {e}")
    return "Fichier rangé dans le dossier."


@mcp_espace.tool(
    name="clovis_retirer_fichier_du_dossier",
    title="Retirer un fichier d'un dossier",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=True),
)
def retirer_fichier_du_dossier(fichier_id: str, dossier_id: str, ctx: Context) -> str:
    """
    Retire un fichier d'un dossier précis (le fichier reste dans la
    bibliothèque et dans ses autres dossiers éventuels : seul ce
    rattachement précis disparaît).
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    proprietaire = _proprietaire_dossier(dossier_id)
    if proprietaire is None:
        return "Ce dossier est introuvable."
    if proprietaire != user_id:
        return "Ce dossier ne t'appartient pas."
    try:
        _retirer_fichier(fichier_id, dossier_id)
    except Exception as e:
        logging.error(f"ERREUR outil retirer_fichier_du_dossier : {e}")
        return "Erreur : impossible de retirer ce fichier, réessaie."
    return "Fichier retiré du dossier."


@mcp_espace.tool(
    name="clovis_supprimer_dossier_bibliotheque",
    title="Supprimer un dossier de la bibliothèque",
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=True, open_world_hint=True),
)
def supprimer_dossier_bibliotheque(dossier_id: str, ctx: Context) -> str:
    """
    Supprime DÉFINITIVEMENT un dossier de la bibliothèque personnelle
    (et ses sous-dossiers). Un fichier encore rattaché à au moins un
    autre dossier est conservé (juste détaché de celui-ci) ; un fichier
    qui n'était rattaché à AUCUN autre dossier est supprimé en même
    temps que le dossier. SENSIBLE : le client doit confirmer avec
    l'utilisateur avant d'appeler cet outil.
    """
    user_id = _user_id_authentifie(ctx)
    if not user_id:
        return "Erreur : utilisateur non authentifié."
    proprietaire = _proprietaire_dossier(dossier_id)
    if proprietaire is None:
        return "Ce dossier est introuvable."
    if proprietaire != user_id:
        return "Ce dossier ne t'appartient pas."
    try:
        _supprimer_dossier(dossier_id)
    except Exception as e:
        logging.error(f"ERREUR outil supprimer_dossier_bibliotheque : {e}")
        return "Erreur : impossible de supprimer ce dossier, réessaie."
    return "Dossier supprimé."


# --- Dossiers du catalogue public (bibliothèque publique) -------------
# 09/09/2026, demande Bourama : mêmes outils que core/outils_dossiers_
# catalogue_public.py (chat), exposés ici pour un client MCP externe --
# distincts des dossiers PERSONNELS ci-dessus (visibles par tout le
# monde, statut contribution_libre/privee, voir core/dossiers_catalogue_
# public.py).



# --- Entrées du catalogue public (fichier/lien/note) -------------------
# 09/09/2026, demande Bourama : mêmes outils que core/outils_catalogue_
# public_publication.py (chat), exposés ici pour un client MCP externe.
# Toute la logique métier vit dans core/catalogue_public_publication.py
# (réutilisée des deux côtés).


# Catalogue public du PROGRAMME -- 22/09/2026, demande Bourama : même
# principe que le catalogue public de la bibliothèque ci-dessus,
# transposé au Programme (arborescence de notions par code de
# partage). Toute la logique métier vit dans
# core/programme_catalogue_public.py (réutilisée des deux côtés).
# Une action = un outil séparé ici, même convention que le reste de ce
# fichier (côté chat, gerer_programme_catalogue_public regroupe tout
# en un seul outil avec un paramètre `action`, convention différente
# mais volontaire des deux côtés, voir core/outils_programme_catalogue_public.py).


# Colonne `summary` de conversation_summaries (celle que lit/écrit
# core/main.py::_charger_resume_memoire, celle affichée par
# MaMemoire.tsx via /api/memoire). À NE PAS confondre avec la colonne
# `donnees` (JSON) utilisée par consulter_memoire_utilisateur /
# mettre_a_jour_memoire_utilisateur dans serveur_mcp_generation.py :
# deux mécanismes distincts sur la même table, celui-ci est le seul
# visible dans "Mon espace" côté utilisateur -- découverte faite en
# auditant le dépôt (16/08), signalée à Bourama.



# --- Mes comportements (agent_id fixe "clovis") ------------------------


# clovis_attacher_comportement_espace RETIRÉ le 29/08/2026 (demande
# Bourama) : sa seule vraie fonction (attacher un skill à un emplacement
# du programme) était déjà morte depuis la désactivation de "Programme"
# le même jour (TYPES_LIEN_COMPORTEMENT vidé, voir stub plus haut) -- ne
# JAMAIS réintroduire cet outil sans reconstruire "Programme" à neuf. La
# fonction _attacher_comportement (core/comportements_etudiants.py)
# n'est plus appelée nulle part dans ce fichier, mais reste utilisée
# ailleurs (à vérifier avant toute suppression côté core).


# --- Catalogue public des skills ("comportements_publics") ------------
# 09/09/2026, demande Bourama : mêmes outils que core/outils_
# comportements_publics.py (chat), exposés ici pour un client MCP
# externe. AGENT_ID_ESPACE fixe ("clovis") pour "activer", même
# principe que le reste de cette section -- "publier" utilise
# directement comportement_id d'un skill de "Mes comportements" (donc
# déjà scopé sur AGENT_ID_ESPACE lui aussi côté public).


# --- Historique (lecture seule, agent_id fixe "clovis") ----------------
# Clovis mono-agent : lister_conversations (multi-agent, tableau de bord
# djiguigne) n'a pas de sens ici -- seuls les fils de discussion avec
# l'unique agent Clovis sont exposés (voir SidebarChatLite.tsx côté
# frontend, qui consomme exactement ce même regroupement).



# --- Base de connaissances de l'agent (lecture seule) -------------------
# Ajouté le 18/08/2026 (demande Bourama) : mêmes outils que côté agent
# interne (core/serveur_mcp_generation.py), pour qu'un client MCP
# externe puisse aussi chercher dans le contenu préparé à l'avance par
# l'équipe Clovis (pas propre à un utilisateur -- agent_id fixe
# "clovis" comme partout ailleurs dans ce fichier).


# --- Contenu pédagogique débloqué (matière active) -----------------------
# Ajouté le 18/08/2026 (demande Bourama), même logique que côté agent
# interne (core/serveur_mcp_generation.py).


# --- Programme académique --------------------------------------------
# Section ENTIÈRE retirée le 29/08/2026 (demande Bourama) : les outils MCP
# lister_mes_programmes / consulter_programme / ajouter_programme /
# modifier_programme / supprimer_programme / ajouter_matiere / ... /
# consulter_matiere_programme / consulter_chapitre_programme /
# consulter_examens_programme dépendaient de core/programme_llm.py et
# core/programme_ecriture.py, désormais isolés et désactivés -- voir
# _desactive_programme/LISEZ_MOI_NE_JAMAIS_REUTILISER.md. NE JAMAIS
# réintroduire ces outils sans redemander la spécification à Bourama.

# --- Discuter avec Clovis ------------------------------------------------
# Ajouté le 17/08/2026 (demande Bourama) : jusqu'ici ce fichier ne gérait
# que les données annexes de Clovis (bibliothèque/mémoire/comportements/
# historique/programme) -- rien ne permettait à Claude d'envoyer un
# message dans une conversation et de voir la réponse réelle de Clovis,
# comme le ferait l'utilisateur depuis l'app. C'est ce que couvrent
# discuter_avec_clovis et confirmer_action_clovis ci-dessous, en
# réutilisant tel quel core.main.chat() (même fonction que api/chat.py,
# aucune logique dupliquée).
#
# Point d'attention traité ici (voir migrations/2026_08_17_confirmations_mcp_espace.sql
# et core/confirmations_mcp.py) : quand Clovis veut utiliser un outil
# sensible en répondant, chat() s'arrête et renvoie un evenement
# "confirmation_requise" contenant etat_reprise -- qui embarque
# table_routage, donc des secrets en clair (clé API Tavily, jetons
# Notion/GitHub). Cet état ne sort JAMAIS de ce fichier : il est stocké
# côté serveur (confirmations_mcp_espace), et seul un id + un résumé
# lisible sont renvoyés à Claude.
#
# LIMITE CONNUE (héritée de core/main.py, pas propre à ce fichier) : le
# chemin de reprise après confirmation ne persiste PAS l'échange dans
# historique_conversations/conversations (voir docstring de chat(),
# paramètre reprise) -- une conversation qui passe par une confirmation
# n'apparaîtra donc pas complètement dans lister_conversations_historique/
# lire_conversation_historique pour son dernier échange.


# Signalements pédagogiques (refonte du 10/09/2026) : outils
# clovis_lister_signalements_prof / clovis_enregistrer_note_signalement,
# déclarés dans un fichier séparé (core/outils_signalements_espace.py,
# ce fichier-ci dépasse déjà 1600 lignes, voir règle transversale du
# plan de travail sur la taille des fichiers) plutôt qu'ajoutés ici,
# import en toute fin de fichier pour que `mcp_espace` soit déjà défini
# au moment où ce module l'importe (même principe que les imports en
# bas de core/serveur_mcp_generation.py).
import core.outils_signalements_espace  # noqa: F401,E402

import core.outils_catalogue_public_espace  # noqa: F401,E402

import core.outils_comportements_memoire_espace  # noqa: F401,E402

import core.outils_historique_connaissance_espace  # noqa: F401,E402

import core.outils_pont_connecteurs_espace  # noqa: F401,E402

# Parties masquées (28/11/2026) : leurs outils sont retirés une fois tous les outils déclarés,
# y compris ceux du fichier importé juste au-dessus. Voir core/fonctions_desactivees.py.
retirer_du_serveur_mcp(mcp_espace)
