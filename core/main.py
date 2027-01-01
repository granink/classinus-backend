import json
import logging
import base64
import concurrent.futures
from groq import Groq
from google import genai
from google.genai import types
from core import sources_conversation
from core.skills_catalogue import lister_catalogue_complet
from core.chrono_etapes import ChronoEtapes
from core.contexte_ajoute import bloc_contexte_ajoute, jetons_outils_contexte_ajoute
from core.fonctions_desactivees import est_desactivee
from core.lecture_media_conversation import media_joint_present
from core.lecture_document_conversation import document_joint_present
from core.lecture_zip_conversation import archive_jointe_presente
from core.ressources_ui import marquer_source, separer_ressources_ui, NOTE_POUR_LE_MODELE as NOTE_POUR_LE_MODELE_WIDGET
from core import consignes_affichage
from etat_connexions import bloc_prompt_pour_utilisateur as bloc_connexions_pour_utilisateur
from comportements_etudiants import (
    lister_comportements as lister_comportements_etudiant,
    choisir_comportements_pertinents,
    separer_comportements_par_niveau,
    retirer_elements_destinataires_seuls,
)
# Fonctionnalité "Programme" désactivée et isolée le 29/08/2026 (demande
# Bourama), voir _desactive_programme/LISEZ_MOI_NE_JAMAIS_REUTILISER.md.
# Anciens imports (ne jamais réactiver) :
#   from programme_llm import lister_mes_programmes_legers
#   from codes_partage import lister_programmes_recus_legers
from codes_partage import lister_comportements_recus
from core.mode_actif_conversation import rattachement_actif_pour_prompt
from core.configuration_etudiant import separer_regles_et_styles, separer_config_retenue, CATEGORIES_SELON_MESSAGE
from core.memoire_eleve import obtenir_sommaire as obtenir_sommaire_memoire
from core.persona_pedagogique_conversation import obtenir_persona_pedagogique
from core.mode_source_conversation import obtenir_mode_source
from core.guide_conversation import obtenir_guide_actif
from core.plafond_outils_tour import definir_plafond_tour, PLAFOND_OUTILS_GUIDE_VISUEL
from core.canal_agent_applicatif import obtenir_actions_disponibles
from core.ecran_pc_continu import bloc_etat_ecran_pc_anticipe, lancer_lecture_anticipee
from core.origine_appareil import lecture_ecran_pc_autorisee, normaliser_origine
from core.etat_canal_prompt import bloc_etat_canal
from core.zip_chat import iterer_statuts as _iterer_statuts_zip, obtenir_etat as _obtenir_etat_zip, construire_digest_zip as _construire_digest_zip
from avancement_notions_ia import notions_pertinentes_pour_eleve, resoudre_code_actif_eleve
from signalements import signalements_pertinents_pour_injection
from core.mcp_tools import lister_outils_autorises_pour_agent, filtrer_catalogue_par_outil_force, appeler_outil
from registre_outils import CATEGORIES_OUTILS
from fournisseurs_llm import generer_reponse_premium, creer_client_deepseek
from identite_modele import message_systeme, systeme_avec_identite
from core.comparaison_modeles import ajouter_question
from clients_outils_llm import client_avec_outils, modele_a_des_outils
import prompt_thonny
from core.demande_fichier import outils_pour_fichier_demande, consigne_fichier

# Outils de l'éditeur de code, donnés au chat dès que l'éditeur est monté, canal actif ou non.
GROUPES_OUTILS_EDITEUR = ["lire_editeur", "montrer_dans_editeur", "ecrire_dans_editeur"]

# 05/09/2026 (demande Bourama) : main.py decoupe en plusieurs fichiers pour
# ne plus avoir un seul fichier de presque 4000 lignes, voir
# constantes_agent.py, moderation_message.py, filtre_texte_streaming.py,
# lecture_urls_externes.py, profils_agents.py, routage_outils.py,
# construction_system_prompt.py, persistance_echanges.py, execution_outils.py
# et boucle_agent.py. Il ne reste ici que la fonction publique chat() et les
# imports qui la font tenir ensemble, aucun changement de comportement.
from constantes_agent import (
    AGENT_ID_PAR_DEFAUT, DEEPSEEK_PRIMARY, GOOGLE_MODEL, GROQ_FALLBACKS,
    GROQ_PRIMARY, MESSAGE_CONTENU_BLOQUE, MESSAGE_ERREUR,
    MODELES_AVEC_REASONING_EFFORT, MODELES_QUALITE_REDUITE,
    MODERATION_ENTREE_ACTIVE, get_secret, supabase,
    MAX_PASSAGES_CASCADE, ROUTEUR_OUTILS_AUTO_DESACTIVE,
)
from moderation_message import _verifier_message_utilisateur
from core.reglages_agent import lire_reglage_agent
from filtre_texte_streaming import _ressemble_a_du_json_casse  # réexporté pour core/proactivite.py (05/09/2026)
from lecture_urls_externes import _construire_parts_gemini, _telecharger_image
from ocr_pages_scannees import ocr_tesseract_image_fiable
from profils_agents import _nom_agent, _nom_lisible, _nom_lisible_appel, _action_appel, _champs_domaines_appel
from routage_outils import (
    _ecrire_outils_retenus, _lire_outils_retenus, _outil_garder_outils, _outil_commenter, _router_outils,
    _preparer_demander_outils, _catalogue_pour_demander_outils, _outils_memoire_toujours_disponibles, differer_outils_forces,
)
from prompt_voix_bambara import est_client_voix_bambara, OUTILS_TOUJOURS_VOIX_BAMBARA
from construction_system_prompt import _construire_system_prompt, _est_timeout, _repli_si_reponse_partielle, separer_partie_variable, MARQUEUR_PARTIE_VARIABLE
from persistance_echanges import _sauvegarder_echange, _finaliser_memoire_en_arriere_plan, _enregistrer_question_en_fond, _derniere_question_sans_reponse, _question_du_dernier_echange, _sauvegarder_suite_reponse, _marquer_coupee
from historique_outils import historique_texte_seul, journal_outils_historique, a_des_outils_allegers, champs_historique_outil
from historique_conversation import (
    alleger_historique_ancien,
    note_avancement_historique,
    a_des_messages_allegers,
    calculer_taille_historique,
    seuil_affichage_note,
    forcer_cloture_sujets_en_arriere_plan,
)
from historique_reponses_qcm import reponses_qcm_a_injecter
from execution_outils import _resultat_pour_affichage, cle_autorisation_appel, _champs_timeline
from core import captures_modele
from core.capacites_modeles import parties_images_directes
from autorisations_outils import enregistrer_autorisation
from recherche_imposee import DEBUT_RESULTATS, requete_de_recherche
from boucle_agent import _agent_groq, _capturer_reponse, _ajouter_segment_texte, retirer_consigne_de_fin, consigne_de_reprise
from erreur_tour import evenement_echec
from correction_liens import CorrecteurLiens, corriger_flux, liens_de_la_conversation
from constantes_agent import supabase as _base_liens

logging.basicConfig(level=logging.INFO)


# Extensions reconnues par les memes marqueurs deja utilises cote frontend
# pour une piece jointe UPLOADEE par l'etudiant (voir ChatIA.tsx/BulleMessage.tsx)
# reutilisees telles quelles ci-dessous pour un fichier GENERE, voir
# _bloc_fichiers_generes.
_EXTENSIONS_IMAGE_GENEREE = {"png", "jpg", "jpeg", "gif", "webp", "svg"}
_EXTENSIONS_AUDIO_GENEREE = {"mp3", "wav", "ogg", "m4a"}
_EXTENSIONS_VIDEO_GENEREE = {"mp4", "webm", "mov"}


def _correcteur_liens(user_id, conversation_id):
    return CorrecteurLiens(lambda: liens_de_la_conversation(_base_liens, user_id, conversation_id))


def _bloc_fichiers_generes(fichiers):
    """
    Construit, pour chaque fichier généré pendant ce tour (voir
    _capturer_reponse dans core/boucle_agent.py, paramètre
    fichiers_generes_accumules), un bloc texte au MÊME format que celui
    déjà utilisé pour une pièce jointe UPLOADÉE par l'étudiant (voir
    ChatIA.tsx : "[Image jointe : url]", ou "[Document joint : nom]" /
    "[Audio joint : nom]" / "[Vidéo jointe : nom]" suivi de
    "[Lien réel du fichier : url]") -- réutilise EXACTEMENT ces mêmes
    marqueurs pour bénéficier du même rendu en carte fichier
    (BulleMessage.tsx/FichierChip.tsx) SANS rien changer côté frontend,
    et pour que le modèle puisse reprendre ce lien plus tard exactement
    comme il le fait déjà pour un upload (même instruction, voir
    core/outils_bibliotheque.py, "réécris-le directement").

    Ajouté le 14/09/2026 (demande Bourama) : jusqu'ici, un fichier
    généré n'entrait JAMAIS dans le texte sauvegardé (seul l'événement
    SSE "fichiers_generes" existait, purement visuel -- voir docstring
    de _capturer_reponse) : garanti maintenant par le code,
    indépendamment de ce que le modèle écrit lui-même dans sa réponse.
    """
    blocs = []
    for fichier in fichiers:
        url = fichier.get("url", "")
        nom = fichier.get("nom", "") or url
        extension = nom.rsplit(".", 1)[-1].lower() if "." in nom else ""
        if extension in _EXTENSIONS_IMAGE_GENEREE:
            blocs.append(f"\n\n[Image jointe : {url}]")
        elif extension in _EXTENSIONS_AUDIO_GENEREE:
            blocs.append(f"\n\n[Audio joint : {nom}]\n[Lien réel du fichier : {url}]")
        elif extension in _EXTENSIONS_VIDEO_GENEREE:
            blocs.append(f"\n\n[Vidéo jointe : {nom}]\n[Lien réel du fichier : {url}]")
        else:
            blocs.append(f"\n\n[Document joint : {nom}]\n[Lien réel du fichier : {url}]")
    return "".join(blocs)

# (13/08) Commentaire ajoute pour forcer Railway a rebuild depuis ce commit,
# le deploiement precedent avait reutilise une image en cache identique a
# celle d'avant le fix du NameError resume_memoire dans
# _construire_system_prompt (voir commit d565000), donc le bug restait
# present en prod malgre le fix deja present sur main.


def _client_pour_reprise(modele):
    """
    Client LLM à utiliser pour REPRENDRE un tour arrêté (confirmation
    d'outil, limite d'outils, répétition), selon le modèle qui l'avait
    démarré. 24/09/2026 (bug remonté par Bourama : après un clic sur
    Confirmer, "erreur, souci technique"). Depuis le 07/09 DeepSeek est le
    modèle principal de la cascade, donc l'état de reprise garde
    "deepseek-v4-flash" ; la reprise créait toujours un client Groq, et Groq
    répondait 404 "model not found" (visible dans les logs Railway : "ERREUR
    GROQ (reprise apres confirmation) deepseek-v4-flash"). Modèle DeepSeek =
    client DeepSeek (même construction que dans chat(), plus bas) ; tout le
    reste = Groq, comme avant.
    """
    # Claude, GPT, Gemini et Grok (20/10/2026) : le client avec outils du fournisseur, le même
    # que celui qui a démarré le tour (voir core/clients_outils_llm.py).
    client_fournisseur = client_avec_outils(modele)
    if client_fournisseur:
        return client_fournisseur
    if modele and str(modele).startswith("deepseek"):
        # Baseten si l'interrupteur est ON (avec repli direct integre),
        # direct sinon, Groq si aucune cle (comme avant).
        client = creer_client_deepseek(modele)
        if client is not None:
            return client
    return Groq(api_key=get_secret("GROQ_API_KEY"), max_retries=0)


def _texte_a_enregistrer(message_utilisateur, message_enregistre):
    """Le texte de la question tel qu'il est range dans l'historique.

    Un client qui ajoute des consignes ou du contexte devant la question (le plugin Thonny) envoie
    la vraie question dans `message_enregistre` : c'est elle qui apparait dans l'historique et
    comme titre de la conversation, pas les consignes. Sans ce champ, rien ne change.
    """
    return message_enregistre if message_enregistre else message_utilisateur


INSTRUCTION_LANGUE_EN = (
    "LANGUAGE REQUIREMENT: Unless the user explicitly asks for another language, "
    "write all natural-language responses in clear, idiomatic English. This includes explanations, "
    "teaching, tool progress updates, summaries, follow-up questions, and user-facing labels in generated output. "
    "Preserve code, identifiers, quotations, source titles, and requested target languages where appropriate. "
    "Do not translate content written by the user or stored documents; answer in English."
)


def _messages_agent_avec_locale(messages_agent, langue_interface):
    """Apply the current UI language to a resumed turn without changing saved state."""
    messages = [dict(message) for message in messages_agent]
    for message in messages:
        if message.get("role") != "system" or not isinstance(message.get("content"), str):
            continue
        contenu = message["content"].replace("\n\n" + INSTRUCTION_LANGUE_EN, "")
        if langue_interface == "en" and INSTRUCTION_LANGUE_EN not in contenu:
            contenu = contenu.rstrip() + "\n\n" + INSTRUCTION_LANGUE_EN
        message["content"] = contenu
        return messages
    if langue_interface == "en":
        messages.insert(0, {"role": "system", "content": INSTRUCTION_LANGUE_EN})
    return messages


def _si_visible(fonction, user_id, valeur_masquee, lecture, *args):
    """
    Lance `lecture(*args)` seulement si cette partie de l'appli est visible pour cet utilisateur (voir
    core/fonctions_desactivees.py : masquée par défaut, rouverte par le mode pédagogique). Sinon renvoie
    `valeur_masquee`, la valeur que le chat utilise quand la lecture n'a pas lieu, sans toucher à la base.
    """
    if est_desactivee(fonction, user_id):
        return valeur_masquee
    return lecture(*args)


def chat(message_utilisateur=None, historique=None, user_id=None, reprise=None, agent_id=None, conversation_id=None, longueur_reponse="neutre", image_url=None, image_urls=None, localisation=None, fuseau_horaire=None, images_base64=None, recherche_forcee=False, outil_force=None, ignorer_suggestion_outils=False, modele_force=None, sans_enseignant=False, natif=False, canal_en_direct=False, message_automatique=False, parent_id=None, regenerer=False, zips_en_attente=None, etat_editeur=None, effort_reflexion=None, arret_tour=None, message_enregistre=None, client=None, libelles_client=None, origine=None, langue_interface="fr", contexte_video=None, erreurs_typees=False, utilisateur_autorisations=None, contexte_ajoute=None, version_de=None, suite_de=None, recherche_approfondie=False):
    """
    Générateur d'événements du chat : chaque élément produit est un dictionnaire {"type": ..., ...}.
    La liste complète des types d'événements et le sens de chaque paramètre sont décrits dans
    core/chat_evenements.py (même texte qu'avant, rangé à part pour garder ce fichier court).
    """
    # Sources numérotées sur toute la conversation (05/12/2026) : lecture lancée tout de suite en
    # arrière-plan, la boucle de l'agent l'utilise plus tard sans rien attendre en pratique.
    # Rien à lire pour un tout premier message : aucune source n'existe encore.
    if conversation_id and user_id and (historique or reprise or parent_id or regenerer):
        sources_conversation.precharger(user_id, conversation_id)
    # Atelier de montage vidéo : le routeur HTTP a déjà vérifié la propriété
    # du fichier dans l'espace de cette conversation. Le chemin reste relatif
    # et sera revalidé par la passerelle MCP avant chaque opération.
    if contexte_video:
        source_relative = str(contexte_video.get("source_path") or "").replace("\\", "/")
        segments_source = source_relative.split("/")
        if len(segments_source) != 2 or segments_source[0] != "uploads" or any(p in ("", ".", "..") for p in segments_source):
            yield {"type": "reponse", "texte": ("The video source is no longer available in this conversation. Import it again to continue." if langue_interface == "en" else "La source vidéo n'est plus disponible dans cette conversation. Réimporte-la pour continuer.")}
            return
        if not message_enregistre:
            message_enregistre = message_utilisateur
        details_video = [
            "[CONTEXTE ATELIER VIDÉO — SOURCE ET SÉLECTION VALIDÉES]",
            f"Fichier source (lecture seule) : {source_relative}",
            f"Nom : {contexte_video.get('nom_fichier') or 'vidéo'}",
            f"Durée : {float(contexte_video.get('duree_secondes') or 0):.3f} secondes",
        ]
        debut_video = contexte_video.get("debut")
        fin_video = contexte_video.get("fin")
        if debut_video is not None and fin_video is not None:
            details_video.append(f"Intervalle demandé : {float(debut_video):.3f}s à {float(fin_video):.3f}s.")
        zone_video = contexte_video.get("zone")
        if isinstance(zone_video, dict):
            details_video.append(
                "Zone demandée, coordonnées normalisées entre 0 et 1 "
                "(x, y, largeur, hauteur) : " + json.dumps(zone_video, ensure_ascii=False)
                + ". Lis la résolution de la vidéo avant de convertir cette zone en pixels."
            )
        details_video.extend([
            "Utilise video_lister_outils pour trouver les capacités pertinentes, puis video_executer_outil pour les exécuter.",
            "Le chemin source est en lecture seule : ne l'utilise jamais comme chemin de sortie. Écris chaque résultat dans outputs/ (ou un projet Remotion sous projects/) pour conserver l'original.",
            "Les outils publient les résultats accessibles et renvoient leurs liens de téléchargement. Donne à l'utilisateur le résultat réellement produit et signale toute dépendance ou étape impossible.",
        ])
        message_utilisateur = (message_utilisateur or "Modifie la vidéo selon ma sélection.") + "\n\n" + "\n".join(details_video)
        # Enregistré avec la question (colonne meta) pour que "Réessayer" retrouve
        # la même sélection, même après rechargement. Jamais de chemin de fichier.
        meta_contexte_video = {
            cle: contexte_video[cle]
            for cle in ("video_id", "nom_fichier", "duree_secondes", "debut", "fin", "zone")
            if contexte_video.get(cle) is not None
        }

    # Correctif 12/09/2026 (Bourama) : fusion de image_url (singulier,
    # historique) et image_urls (liste, ce que ChatIA.tsx envoie reellement
    # depuis le support multi-fichiers du 17/08) en une seule liste
    # normalisee, utilisee partout plus bas a la place de image_url seul.
    # Un doublon possible si jamais les deux etaient envoyes ensemble par
    # erreur est ecarte (dict.fromkeys prefere a set() pour garder l'ordre).
    toutes_les_urls_images = list(dict.fromkeys(([image_url] if image_url else []) + (image_urls or [])))

    if reprise is not None and reprise.get("type") == "continuer_agent":
        yield from _reprise_continuer_agent(
            reprise=reprise, langue_interface=langue_interface, user_id=user_id, agent_id=agent_id,
            conversation_id=conversation_id, parent_id=parent_id, suite_de=suite_de,
            utilisateur_autorisations=utilisateur_autorisations, arret_tour=arret_tour,
            erreurs_typees=erreurs_typees
        )
        return

    if reprise is not None:
        yield from _reprise_apres_confirmation(
            reprise=reprise, langue_interface=langue_interface, user_id=user_id, agent_id=agent_id,
            conversation_id=conversation_id, utilisateur_autorisations=utilisateur_autorisations,
            arret_tour=arret_tour, parent_id=parent_id, suite_de=suite_de, erreurs_typees=erreurs_typees
        )
        return

    # --- Chemin normal : nouvelle question --------------------------------
    if historique is None:
        historique = []

    # Temps par etape (02/12/2026, chantier "le chat ne doit rien attendre") : une seule ligne
    # TEMPS_ETAPES dans les journaux, ecrite juste avant l'appel au modele. Ne change aucun comportement.
    chrono = ChronoEtapes("chat")

    # Perf (10/08, demande Bourama : "dis-moi tout ce qui se passe") : la
    # modération d'entrée (juste en dessous) est elle-même un appel LLM
    # complet, un modèle DE RAISONNEMENT (gpt-oss-safeguard-20b), pas un
    # petit modèle instantané comme les routeurs, et jusqu'ici
    # BLOQUANTE avant absolument tout le reste (routeur d'outils, RAG,
    # prompt système...). Elle démarre maintenant en tâche de fond ICI,
    # en parallèle de tout ce qui suit, et son résultat n'est vérifié
    # qu'aux deux points où du contenu serait effectivement révélé
    # (marqués PERF plus bas), jamais avant. Aucun changement de
    # comportement de sécurité : un message toujours détecté comme non
    # sûr est toujours bloqué avant toute réponse, juste sans avoir
    # attendu son tour en premier.
    f_moderation = None
    if MODERATION_ENTREE_ACTIVE and message_utilisateur:
        f_moderation_executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        f_moderation = f_moderation_executor.submit(_verifier_message_utilisateur, message_utilisateur)

    # Modération d'entrée (25/07, remplacée Llama Guard -> gpt-oss-safeguard,
    # voir _verifier_message_utilisateur plus haut) : lancée en tâche de
    # fond juste au-dessus (perf 10/08), plus décrite ici comme un simple
    # bloc synchrone, son résultat est vérifié plus bas, aux deux points
    # marqués PERF, jamais avant qu'une réponse ne soit sur le point d'être
    # révélée. Demande Bourama (25/07) : uniquement l'entrée pour
    # l'instant, pas de vérification sur la sortie de l'agent (pour
    # limiter le surcoût en tokens, l'agent garde ses garde-fous via son
    # prompt système + le filet JSON cassé déjà en place).

    if agent_id is None:
        agent_id = get_secret("AGENT_ID") or AGENT_ID_PAR_DEFAUT

    # Comportements de l'étudiant + programmes (14/08) : calculés UNE
    # SEULE FOIS ici, jamais recalculés plus bas (voir _construire_system_prompt,
    # qui les reçoit désormais en paramètre), pas de second appel LLM
    # inutile au petit routeur choisir_comportements_pertinents.
    #
    # Corrige une désynchronisation : le mini-routeur "à la skill"
    # ci-dessous décide QUELS candidats annoncer au modèle, mais c'est un
    # mécanisme totalement séparé du routeur général d'outils plus bas
    # (_router_outils), qui lui décide, sans rien savoir de ces candidats,
    # si gerer_comportement/consulter_programme sont réellement
    # branchés à l'appel Groq. Avant ce fix, le premier pouvait annoncer un
    # candidat pertinent sans que le second n'ait jamais branché l'outil
    # correspondant, même contradiction que le bug du 12/08 (prompt qui
    # affirme une capacité non réellement présente). outils_forces_contexte
    # est donc fusionné à CHAQUE point plus bas où la liste finale d'outils
    # est décidée, indépendamment de ce que dit le routeur général.
    #
    # Pas de chemin image/vidéo (Gemini, aucun outil MCP dans cette
    # branche, voir plus bas), mes_programmes y
    # restent calculés (coût négligeable, mes_programmes est déjà quasi
    # gratuit) mais outils_forces_contexte n'y est jamais fusionné.
    # Système de codes de partage (14/08, voir core/codes_partage.py) :
    # ce que cet utilisateur a REÇU (comportement/programme) via un code
    # entré est fusionné avec ses propres comportements/programmes AVANT
    # le petit routeur "à la skill", même traitement, même pertinence
    # jugée par message, pas d'affichage systématique.
    # Routage en deux niveaux (22/08/2026, demande Bourama, corrige la
    # saturation du petit routeur causée par l'audit qui a créé un skill
    # par chapitre, cf. discussion) : niveau 1 (générique/programme/matière)
    # d'abord, tout comme avant l'audit. Niveau 2 (chapitres) SEULEMENT pour
    # les matières que le niveau 1 a retenues, jamais les ~70 skills de
    # chapitre d'un coup. Contrairement au niveau 1 (invisible), le niveau 2
    # est affiché comme un vrai résultat d'outil (voir
    # core/registre_outils.py::consulter_skills_chapitres_matiere) même si
    # c'est ce petit routeur qui décide de le déclencher, pas le grand LLM.
    # 25/10/2026 : catalogue des skills avec dossier et fichiers (vide pour un visiteur sans compte).
    skills_catalogue = {"skills": [], "total": 0, "officiels": [], "ne_plus_proposer": False}
    # 26/10/2026 (demande de Bourama) : état des connexions et des MCP personnels, pour que l'IA
    # distingue ce qui est connecté, actif ou à proposer. None pour un visiteur sans compte.
    bloc_connexions = None
    # 02/10/2026, demande Bourama : Règles et Styles activés (donnés d'office),
    # Procédures et Comportements retenus (donnés en entier), voir
    # core/configuration_etudiant.py.
    configuration_etudiant = None
    # Sommaire de la mémoire de l'élève, donné d'office au modèle à chaque
    # message (demande Bourama, 04/10/2026). None pour un visiteur sans compte.
    sommaire_memoire = None
    notions_programme_pertinentes = []
    signalements_pertinents = []
    code_id_actif = None
    # Valeur par defaut (20/09/2026) : guide_actif n'est calcule que dans le
    # bloc ci-dessous ; le bloc "demo" plus bas le lit dans tous les cas.
    guide_actif = {"actif": False, "sous_mode": "textuel"}
    # Valeur par defaut (23/09/2026, correctif Bourama : chat casse pour
    # tout visiteur sans compte) : mode_source n'etait calcule que dans le
    # bloc ci-dessous (reserve aux utilisateurs connectes), mais deja lu
    # sans garde plus bas (ligne "if mode_source in (...)") et transmis a
    # _construire_system_prompt dans tous les cas, pour un visiteur sans
    # compte, ce bloc etait saute et la variable n'existait jamais,
    # provoquant un plantage systematique. "Aucun" (mode_source=None) est
    # le comportement par defaut existant, voir core/mode_source_conversation.py.
    mode_source = None
    # Valeur par defaut (23/09/2026, meme correctif que mode_source
    # juste au-dessus, oubliee pour cette variable la premiere fois) :
    # persona_pedagogique n'etait calculee que dans le bloc ci-dessous
    # (reserve aux utilisateurs connectes), mais deja lue sans garde plus
    # bas (_construire_system_prompt), pour un visiteur sans compte, la
    # variable n'existait jamais, provoquant le meme plantage systematique
    # sur chat(). None est le comportement par defaut existant (aucun mode
    # pedagogique choisi), voir core/persona_pedagogique_conversation.py.
    persona_pedagogique = None
    # Valeur par defaut (23/09/2026, meme correctif, meme oubli initial
    # que mode_source et persona_pedagogique juste au-dessus) :
    # actions_ecran n'etait calculee que dans le bloc ci-dessous (canal
    # en direct + utilisateur connecte), mais deja lue sans garde plus
    # bas (_construire_system_prompt, les deux appels). Pour un visiteur
    # sans compte, la variable n'existait jamais, meme plantage
    # systematique sur chat(). None = aucune action d'ecran a injecter,
    # comportement par defaut existant (canal en direct desactive tant
    # que l'utilisateur n'est pas connecte), voir core/canal_agent_applicatif.py.
    actions_ecran = None
    if user_id and message_utilisateur:
        # Perf (11/09/2026, demande Bourama : "tout ce qui peut se faire en
        # parallele plutot qu'a la suite, allez go") : ces 4 petites
        # lectures en base tournaient jusqu'ici l'une apres l'autre alors
        # que rien ne les y oblige. Mode actif (08/09/2026) et
        # comportements personnels ne dependent d'aucun des deux :
        # lances ensemble. Notions du programme (09/09/2026) et
        # comportements recus par code, eux, ont besoin de
        # rattachement_id_actif (resultat de mode actif) : lances
        # ensemble juste apres, une fois mode actif connu, jamais avant,
        # sinon rattachement_id_actif ne serait pas encore disponible.
        # Memes donnees recuperees exactement qu'avant ce correctif, seul
        # l'ordre d'attente change (aucun changement de fraicheur des
        # donnees).
        with concurrent.futures.ThreadPoolExecutor() as executor:
            # 02/12/2026 : codes masques (core/fonctions_desactivees.py) = aucun code actif, aucun comportement
            # recu, aucune notion de programme. Le rattachement ne sert qu'a ces trois lectures, qui rendent
            # toutes vide sans lire la base quand "codes" est masque. Le lire quand meme coutait une lecture
            # Supabase (environ 0,2 s) que le message attendait pour rien.
            # 02/12/2026, mode pédagogique : "codes" et les modes du chat se rouvrent pour l'utilisateur qui a
            # activé son réglage. La vérification se fait DANS le lot parallèle (_si_visible) : la lecture du
            # réglage se fait pendant que les autres lectures tournent, elle ne retarde pas le message.
            f_rattachement_actif = executor.submit(_si_visible, "codes", user_id, None, rattachement_actif_pour_prompt, conversation_id, user_id) if conversation_id else None
            f_comportements_etudiant = executor.submit(lister_comportements_etudiant, agent_id, user_id)
            # Persona pédagogique (jonction items 1+8+9, 14/09/2026) : ne
            # dépend d'aucun des deux autres, lancé dans le même lot
            # parallèle, même principe que la lecture des comportements.
            f_persona_pedagogique = executor.submit(_si_visible, "modes_conversation", user_id, None, obtenir_persona_pedagogique, conversation_id, user_id) if conversation_id else None
            # Guide de decouverte (etape 3, 16/09/2026, demande Bourama) :
            # meme principe que persona_pedagogique juste au-dessus, ne
            # depend d'aucun des autres, lance dans le meme lot parallele.
            # guide_actif est desormais un dict {"actif", "sous_mode"}
            # (chantier "demo + guide visuel", 20/09/2026, voir
            # core/guide_conversation.py), le nom de variable ne change
            # pas pour limiter le remaniement, mais ce n'est plus un bool.
            f_guide_actif = executor.submit(_si_visible, "modes_conversation", user_id, {"actif": False, "sous_mode": "textuel"}, obtenir_guide_actif, conversation_id, user_id) if conversation_id else None
            # Mode source (chantier "mode source", 16/09/2026, demande
            # Bourama) : Aucun/Recherche/Sur pieces, ne depend d'aucun des
            # autres, lance dans le meme lot parallele que persona_pedagogique
            # et guide_actif juste au-dessus.
            f_mode_source = executor.submit(_si_visible, "modes_conversation", user_id, None, obtenir_mode_source, conversation_id, user_id) if conversation_id else None
            # Sommaire de la mémoire : indépendant des autres lectures, lancé dans le même lot
            # parallèle pour ne rien ajouter au temps d'attente.
            f_sommaire_memoire = executor.submit(obtenir_sommaire_memoire, user_id)
            # Catalogue des skills (25/10/2026) : lecture indépendante, lancée dans le même lot parallèle.
            f_skills_catalogue = executor.submit(lister_catalogue_complet, user_id)
            f_bloc_connexions = executor.submit(bloc_connexions_pour_utilisateur, user_id)
            rattachement_id_actif = f_rattachement_actif.result() if f_rattachement_actif else None
            comportements_etudiant_bruts = f_comportements_etudiant.result()
            persona_pedagogique = f_persona_pedagogique.result() if f_persona_pedagogique else None
            guide_actif = f_guide_actif.result() if f_guide_actif else {"actif": False, "sous_mode": "textuel"}
            mode_source = f_mode_source.result() if f_mode_source else None
            sommaire_memoire = f_sommaire_memoire.result()
            skills_catalogue = f_skills_catalogue.result()
            bloc_connexions = f_bloc_connexions.result()
            # Agent applicatif : la liste des elements de l'ecran n'est lue
            # (et donc injectee dans le prompt) que lorsque le canal en
            # direct est actif pour ce tour (decision Bourama, 30/09/2026 :
            # canal desactive, le modele ne voit pas l'ecran et le prompt ne
            # paie pas cette liste). Simple lecture en memoire, pas besoin du
            # lot parallele.
            actions_ecran = obtenir_actions_disponibles(user_id) if canal_en_direct else None
        chrono.marquer("vague1_contexte")

        # rattachement_id_actif (voir core/mode_actif_conversation.py) vaut :
        # - None si conversation_id est absent ou si aucun mode actif n'a
        #   encore été choisi, dans ce cas, un seul rattachement pour
        #   user_id est utilisé automatiquement (pas d'ambiguïté, voir
        #   codes_partage.py::lister_comportements_recus) ;
        # - MODE_DESACTIVE (11/09/2026) si l'utilisateur a explicitement
        #   choisi "Aucun mode" pour cette conversation, dans ce cas,
        #   jamais de repli automatique, même s'il n'y a qu'un rattachement ;
        # - l'identifiant du rattachement choisi sinon.
        with concurrent.futures.ThreadPoolExecutor() as executor:
            f_notions = executor.submit(notions_pertinentes_pour_eleve, user_id, message_utilisateur, rattachement_id_actif)
            f_comportements_recus = executor.submit(lister_comportements_recus, user_id, rattachement_id_actif)
            # Signalements pertinents (10/09/2026, refonte, demande Bourama) :
            # code_id actif de l'élève, même rattachement_id_actif, ne
            # dépend d'aucun des deux autres, ajouté au même lot parallèle
            # (11/09/2026, perf) plutôt qu'après-coup en séquentiel. Voir
            # signalements.py::signalements_pertinents_pour_injection, qui a
            # elle besoin du résultat de f_notions (notion_ids), donc
            # appelée après ce bloc, pas dans l'executor.
            f_code_actif = executor.submit(resoudre_code_actif_eleve, user_id, rattachement_id_actif)
            notions_programme_pertinentes = f_notions.result()
            comportements_recus = f_comportements_recus.result()
            code_actif = f_code_actif.result()
        chrono.marquer("vague2_notions_codes")

        code_id_actif = code_actif["id"] if code_actif and not isinstance(code_actif, list) else None
        if code_id_actif:
            notion_ids_pertinentes = [n["id"] for n in notions_programme_pertinentes if n.get("id")]
            signalements_pertinents = signalements_pertinents_pour_injection(
                agent_id, user_id, code_id_actif, notion_ids_pertinentes
            )

        # 04/10/2026, demande Bourama : un element lie a un code et marque
        # "destinataires seulement" ne s'applique pas a son proprietaire.
        tous_comportements = (
            retirer_elements_destinataires_seuls([c for c in comportements_etudiant_bruts if c.get("actif", True)])
            + comportements_recus
        )
        regles_actives, styles_actifs, tous_comportements = separer_regles_et_styles(tous_comportements)
        # 25/10/2026, demande Bourama : les skills ne passent plus par l'ancien système (liste de
        # candidats, outil de lecture). Ils sont lus uniquement par gerer_skill (catalogue du prompt).
        # Ne restent ici que les procédures et comportements de la configuration.
        tous_comportements = [c for c in tous_comportements if c.get("categorie") in CATEGORIES_SELON_MESSAGE]
        candidats_niveau1, _ = separer_comportements_par_niveau(tous_comportements)
        config_retenue, _ = separer_config_retenue(choisir_comportements_pertinents(message_utilisateur, candidats_niveau1))
        configuration_etudiant = {"regles": regles_actives, "styles": styles_actifs, "retenus": config_retenue}
        chrono.marquer("choix_comportements")

    # mes_programmes toujours vide désormais, fonctionnalité "Programme"
    # désactivée le 29/08/2026, voir
    # _desactive_programme/LISEZ_MOI_NE_JAMAIS_REUTILISER.md (anciennement :
    # lister_mes_programmes_legers(user_id) + lister_programmes_recus_legers(user_id)).
    mes_programmes = []
    reponses_qcm_recentes = reponses_qcm_a_injecter(historique, conversation_id)
    # 16/11/2026 (cache de prompt) : ce que l'utilisateur a choisi lui-meme avec le bouton Outils, lu ICI
    # car outil_force est fusionne avec les outils forces plus bas. Voir differer_outils_forces.
    outils_choisis_par_utilisateur = list(outil_force) if isinstance(outil_force, (list, tuple, set)) else ([outil_force] if isinstance(outil_force, str) and outil_force else [])
    outils_forces_contexte = []
    if contexte_video:
        outils_forces_contexte.extend(["video_lister_outils", "video_executer_outil"])
    if skills_catalogue["skills"] or skills_catalogue.get("officiels"):
        # Le prompt annonce des skills (les siens ou les officiels de Classinus) : l'outil pour les lire doit être réellement branché.
        outils_forces_contexte.append("gerer_skill")
    # Prompt ou ressource ajoutés avec le panneau « / » : les outils de leur connecteur sont donnés au modèle,
    # sinon il ne peut pas aller chercher le texte (12/12/2026). Jetons remplacés par les vrais noms dans
    # filtrer_catalogue_par_outil_force (core/mcp_tools.py).
    outils_forces_contexte.extend(jetons_outils_contexte_ajoute(contexte_ajoute))
    outils_forces_contexte.extend(outils_pour_fichier_demande(message_utilisateur))
    if media_joint_present(message_utilisateur, historique):
        # 26/10/2026, demande Bourama : une vidéo ou un audio joint n'est plus lu à
        # l'envoi, c'est le modèle qui décide. Le message ne contient que ses
        # informations ; l'outil pour le lire doit donc être réellement branché.
        outils_forces_contexte.append("lire_media_conversation")
    if document_joint_present(message_utilisateur, historique):
        # 27/10/2026, demande de Bourama : un document joint n'est plus lu à l'envoi, c'est
        # le modèle qui décide. Le message ne contient que ses informations ; l'outil pour
        # le lire doit donc être réellement branché.
        outils_forces_contexte.append("lire_document_conversation")
        # 21/11/2026, demande de Bourama : le modèle doit aussi pouvoir modifier ce document, ou travailler
        # sur ses PDF. Même raison : sans cette ligne, rien ne garantit que ces outils soient proposés ce tour-ci.
        outils_forces_contexte.extend(n for n in CATEGORIES_OUTILS["document_joint"] if n != "lire_document_conversation")
    if archive_jointe_presente(message_utilisateur, historique):
        # 30/11/2026, demande de Bourama : une archive zip jointe n'est plus dézippée à l'envoi, comme
        # un document. Le message ne contient que ses informations et son lien réel ; l'outil pour
        # l'ouvrir (et ceux que sa liste cite) doit donc être réellement branché, à chaque tour.
        outils_forces_contexte.extend(CATEGORIES_OUTILS["archive_jointe"])
    if code_id_actif:
        # 12/09/2026, demande explicite Bourama, obligation d'appel : si
        # l'outil n'est pas dans outils_forces_contexte, rien ne garantit
        # qu'il soit dans la liste envoyée à Groq ce tour-ci (le routeur
        # ne le suggère que s'il le juge pertinent), or le prompt
        # <outils_actifs>/MODE COURS lui dit d'appeler un outil qui, sans
        # cette ligne, pourrait tout simplement ne pas lui être proposé.
        outils_forces_contexte.append("verifier_consignes_code_actif")
        # 25/09/2026, demande Bourama : même raison que verifier_consignes_code_actif
        # juste au-dessus, si un skill du code actif donne une consigne
        # sur le mode, rien ne garantit que le routeur juge
        # changer_mode_conversation pertinent ce tour-ci sans cette ligne.
        outils_forces_contexte.append("changer_mode_conversation")
    # Gestion de l'historique (28/09/2026, demande Bourama) : aucun outil n'est
    # envoye au modele par defaut (voir filtrer_catalogue_par_outil_force), donc
    # ces outils doivent etre forces des qu'ils ont un usage ce tour-ci. Sans
    # cela, les rappels affiches dans l'historique renverraient vers un outil
    # absent de sa liste. Le calcul de l'historique allege est fait ici UNE
    # SEULE FOIS et reutilise plus bas pour construire messages_base.
    historique_allege = alleger_historique_ancien(historique, conversation_id)
    if a_des_messages_allegers(historique_allege):
        outils_forces_contexte.append("rappeler_echange_conversation")
    if a_des_outils_allegers(historique):
        outils_forces_contexte.append("rappeler_resultat_outil")
    if calculer_taille_historique(historique_allege) >= seuil_affichage_note():
        outils_forces_contexte.append("marquer_sujet_clos")
    # Outils toujours actifs pour Clovis (04/09/2026, demande Bourama) :
    # "sa source de connaissance dès qu'il connaît pas ou ne comprend
    # pas", doivent être disponibles au grand modèle à CHAQUE message,
    # sans dépendre de ce que suggère _router_outils ni d'une sélection
    # manuelle. Condition en dur sur agent_id (et non une colonne agent
    # générique comme routeur_outils_auto) : décision explicite de
    # Bourama, clovis-frontend fixe AGENT_ID="clovis" en dur partout
    # (simplification du 14/08, plus de vrai système multi-agents côté
    # produit malgré le code partagé avec djiguigne-backend).
    if agent_id == "clovis":
        # Base de connaissance de Classinus donnée à CHAQUE message (20/10/2026,
        # demande Bourama : "on va juste toujours lui donner l'outil, c'est plus
        # simple"). Remplace l'idée d'injecter automatiquement les passages par
        # similarité dans le prompt (abandonnée). Avant, l'IA devait d'abord
        # demander l'outil via demander_outils et pouvait ne pas y penser. Ne
        # dépend pas de user_id : un visiteur sans compte la reçoit aussi (le
        # serveur "generation" n'exige pas d'utilisateur, voir
        # lister_outils_autorises_pour_agent). Coût : la description de l'outil
        # (environ 2 700 caractères) part à chaque message.
        outils_forces_contexte.append("gerer_base_connaissance")
        # DÉSACTIVÉ TEMPORAIREMENT (05/09/2026, demande Bourama) : pour
        # libérer du budget tokens pendant les tests d'explorer_dossier/
        # gerer_dossier_telephone. Description de gerer_document_bibliotheque
        # = ~8500 caractères à elle seule, à réactiver dès les tests
        # terminés (voir conversation du 05/09/2026 pour le contexte).
        # outils_forces_contexte.append("gerer_document_bibliotheque")
        #
        # Chantier "mode source" (16/09/2026, demande Bourama) : force
        # gerer_document_bibliotheque UNIQUEMENT quand un mode source est
        # actif (Recherche ou Sur pieces). Sans ca, rien ne garantit que
        # le petit routeur le suggere ce tour-ci, or le bloc de prompt
        # MODE SOURCE plus bas (_construire_system_prompt) dit au modele
        # d'appeler systematiquement une de ses actions
        # (trouver_catalogue_public en Recherche, chercher en Sur pieces).
        # Portee volontairement etroite (pas pour tout le monde comme la
        # ligne desactivee juste au-dessus) pour ne pas rouvrir le
        # probleme de budget tokens qui a fait desactiver cette ligne le
        # 05/09/2026.
        if mode_source in ("recherche", "sur_pieces"):
            outils_forces_contexte.append("gerer_document_bibliotheque")
        if natif:
            # Paire indissociable (voir règle "monde téléphone" dans
            # _router_outils) : explorer_dossier a besoin des noms
            # listés par gerer_dossier_telephone pour fonctionner.
            outils_forces_contexte += ["gerer_dossier_telephone", "explorer_dossier"]

    # Canal en direct (19/09/2026, decision Bourama : "dès que le canal
    # est actif ces outils sont automatiquement envoyés au LLM, c'est le
    # coeur du canal") : tant que canal_en_direct est vrai (envoyé par
    # clovis-frontend sur CHAQUE message, pas seulement ceux du canal
    # lui-même, voir api/chat.py), les outils de clic (catégorie
    # agent_applicatif : lister_actions_disponibles,
    # executer_action_application, executer_clic_generique,
    # montrer_element_application) et dire_a_l_etudiant (bulle) sont
    # forcés directement, sans dépendre de demander_outils ni du petit
    # routeur (désactivé de toute façon, voir ROUTEUR_OUTILS_AUTO_DESACTIVE).
    # Condition indépendante de agent_id == "clovis" ci-dessus : le canal
    # en direct n'existe que sur Clovis en pratique, mais rien ici ne
    # doit le supposer en dur.
    if canal_en_direct:
        outils_forces_contexte += CATEGORIES_OUTILS.get("agent_applicatif", []) + ["dire_a_l_etudiant"]
    elif isinstance(etat_editeur, dict) and not prompt_thonny.est_client_thonny(client):
        # Editeur de code connecte au chat meme canal inactif (02/12/2026, demande de
        # Bourama : le bouton du canal est masque, l'editeur ne repondait plus au chat).
        # L'editeur est monte a l'ecran (etat_editeur envoye avec ce message) : ses trois
        # outils sont donnes, sans les autres outils du canal.
        outils_forces_contexte += GROUPES_OUTILS_EDITEUR + ["dire_a_l_etudiant"]

    # Lecture de l'ecran PC lancee en parallele de la preparation du tour (04/10/2026) :
    # voir core/ecran_pc_continu.py. Remplie par _tache_prompt_optimiste, reprise plus bas.
    lecture_ecran_anticipee = []

    # Origine de l'appareil annoncée par l'application (20/10/2026, demande de Bourama) : voir
    # core/origine_appareil.py. None (absente ou inconnue) : comportement d'avant.
    origine = normaliser_origine(origine)

    # Activation par Clovis (02/10/2026, demande Bourama : "il faut que Classinus,
    # dans le chat, puisse activer le canal en direct") : tant que le canal est
    # inactif, l'outil qui l'active est propose. La demo garde son propre outil
    # (ouvrir_canal_en_direct, plus bas) et sa suite automatique. La
    # desactivation est dans la categorie agent_applicatif, donc proposee des
    # que le canal est actif.
    if (
        agent_id == "clovis"
        and not canal_en_direct
        and not (isinstance(guide_actif, dict) and guide_actif.get("actif") and guide_actif.get("sous_mode") == "demo")
    ):
        outils_forces_contexte.append("activer_canal_en_direct")

    # Demo (20/09/2026, decision Bourama : la demo tourne dans le chat
    # normal et n'ouvre le canal qu'au moment de le demontrer) : tant que
    # le canal n'est pas ouvert, la demo a besoin de l'outil qui l'ouvre.
    # Une fois le canal ouvert (canal_en_direct vrai), il n'est plus
    # propose : les outils de clic sont deja la.
    if (
        isinstance(guide_actif, dict)
        and guide_actif.get("actif")
        and guide_actif.get("sous_mode") == "demo"
        and not canal_en_direct
    ):
        outils_forces_contexte.append("ouvrir_canal_en_direct")

    # Guide visuel, option "Tout d'un coup" (20/09/2026, demande Bourama) :
    # le parcours complet depasse largement le plafond normal d'appels
    # d'outils par tour, on le releve pour ce seul cas (voir
    # core/plafond_outils_tour.py). Retire a la fin du flux, api/chat.py.
    if (
        user_id
        and canal_en_direct
        and isinstance(guide_actif, dict)
        and guide_actif.get("actif")
        and guide_actif.get("sous_mode") == "visuel"
    ):
        definir_plafond_tour(user_id, PLAFOND_OUTILS_GUIDE_VISUEL)

    # Outils gardés par le grand modèle au tour précédent (2026-09-04,
    # demande Bourama) : voir _outil_garder_outils/_lire_outils_retenus.
    # VOLONTAIREMENT séparé de outils_forces_contexte, ne doit jamais
    # entrer dans le calcul de outils_suggeres (ligne plus bas) sous
    # peine de redéclencher le bouton de confirmation "outils_suggeres"
    # côté frontend pour un outil déjà consenti tacitement par le modèle
    # lui-même. Fusionné uniquement aux deux points où le catalogue final
    # est réellement construit (sans passer par ce bouton) : le prompt
    # optimiste et la branche outil_force directe, plus bas.
    outils_retenus_precedents = _lire_outils_retenus(conversation_id)
    # Canal en direct désactivé (30/09/2026, demande Bourama : c'est fini) :
    # les outils d'action sur l'application, de lecture de page, d'éditeur et
    # de bulle ne restent jamais proposés, même retenus d'un tour précédent
    # où le canal était actif.
    if not canal_en_direct:
        outils_agent_applicatif = set(CATEGORIES_OUTILS.get("agent_applicatif", [])) | {"dire_a_l_etudiant"}
        if isinstance(etat_editeur, dict):
            outils_agent_applicatif -= set(GROUPES_OUTILS_EDITEUR) | {"dire_a_l_etudiant"}
        outils_retenus_precedents = [o for o in (outils_retenus_precedents or []) if o not in outils_agent_applicatif]

    def _fusionner_outils(liste_base, extra):
        """Union ordonnée sans doublons, jamais liste vide (None si rien)."""
        fusion = list(dict.fromkeys((liste_base or []) + (extra or [])))
        return fusion or None

    # Routeur d'outils (2026-07-28, demande Bourama) : voir _router_outils
    # plus haut pour la doc complète. Ne se déclenche QUE si rien n'est
    # déjà forcé (ni sélection manuelle via BarreDeSaisie.tsx, ni clic sur
    # une suggestion précédente qui a renvoyé outil_force lui-même),
    # sinon on tournerait en boucle. Pas de chemin image/vidéo (Gemini,
    # aucun outil MCP dans cette branche de toute façon, voir plus bas) ni
    # de reprise (déjà retournée avant ce point).
    #
    # ignorer_suggestion_outils (31/07, demande Bourama) : bouton "Aucun"
    # à côté des suggestions, le routeur se trompe souvent (suggère un
    # outil sans rapport avec la question), l'utilisateur doit pouvoir
    # relancer sa question SANS repasser par le routeur (sinon, comme
    # outil_force serait vide/falsy, la condition ci-dessous re-déclencherait
    # le routeur et redonnerait potentiellement la même suggestion à côté,
    # boucle silencieuse pour l'utilisateur). Distinct de outil_force=None
    # normal : ici on VEUT explicitement zéro outil, pas "laisse le routeur
    # décider".
    # Perf (10/08, demande Bourama : "avant c'était quasi instantané") :
    # le routeur d'outils est un appel LLM séparé et complet (voir
    # _router_outils), payé en SÉQUENCE avant même de commencer à
    # construire le prompt de la vraie réponse, gros ajout de latence
    # sur quasi tous les messages texte normaux. Dans l'écrasante
    # majorité des cas, le routeur ne suggère RIEN (voir ses instructions :
    # "liste vide si rien n'est pertinent", conçu pour rester silencieux
    # sauf besoin réel), auquel cas le prompt qu'on aurait construit sans
    # lui est de toute façon exactement le bon. On lance donc le routeur
    # ET la construction "optimiste" du prompt (comme si aucun outil
    # n'était suggéré, cas normal AVANT ce correctif) EN PARALLÈLE :
    # - routeur muet (cas normal) -> on utilise directement ce qui a déjà
    #   été calculé en parallèle, latence du routeur totalement absorbée.
    # - routeur_outils_auto=false (comportement bouton) -> retour
    #   immédiat avec l'événement outils_suggeres comme avant, le travail
    #   optimiste est simplement jeté (rien de cassé, coût négligeable).
    # - routeur_outils_auto=true ET des outils sont suggérés (seul cas où
    #   outil_force change réellement) -> le prompt optimiste ne convient
    #   plus, on le recalcule avec le bon outil_force, exactement comme
    #   avant ce correctif (donc jamais plus lent que l'ancien
    #   comportement dans ce cas rare, seulement dans les cas fréquents
    #   où ça ne change rien).
    outils_suggeres = []
    routeur_auto = False
    if not contexte_video and not ROUTEUR_OUTILS_AUTO_DESACTIVE and not outil_force and not ignorer_suggestion_outils and message_utilisateur and not toutes_les_urls_images and not images_base64:
        def _tache_routeur():
            outils_disponibles_agent, _ = lister_outils_autorises_pour_agent(get_secret, user_id, agent_id, conversation_id, origine=origine, contexte_video=bool(contexte_video), client=client, recherche_approfondie=bool(recherche_approfondie))
            # Notion + GitHub exclus du CATALOGUE envoyé au routeur automatique
            # (14/08, demande Bourama : "enlève le catalogue que ce ne soit
            # plus suggéré, comme s'il ne fonctionne plus"). Ces deux serveurs
            # à eux seuls totalisent ~31 outils sur 62 disponibles pour Clovis,
            # chacun avec sa description complète, ce qui fait dépasser à
            # coup sûr la limite TPM (6000) du petit modèle routeur
            # (MODELE_ROUTEUR_OUTILS), d'où le 413 Payload Too Large observé
            # à CHAQUE appel et donc AUCUNE suggestion automatique possible,
            # quelle que soit la question. Filtre appliqué uniquement ici (le
            # catalogue proposé au routeur) : la sélection MANUELLE (bouton
            # Outils, outil_force) n'est pas touchée, Notion et GitHub restent
            # entièrement utilisables ainsi, voir lister_tous_les_outils
            # plus bas, non modifié.
            outils_disponibles_agent = [
                o for o in outils_disponibles_agent
                if not o["function"]["name"].startswith("notion-")
                and "depot_github" not in o["function"]["name"]
                # MCP personnalisés exclus aussi : jusqu'à 500 outils par compte, avec des
                # descriptions de 4000 caractères, feraient dépasser la limite du routeur.
                # Ils restent utilisables via le bouton Outils.
                and not o["function"]["name"].startswith("custommcp_")
            ]
            # 18/08 : filtre "onglet == generer" retire. La vraie cause de
            # l'echec du routeur etait le budget de SORTIE
            # (max_completion_tokens + reasoning_effort implicite, voir
            # _router_outils plus haut), pas la taille du catalogue
            # d'ENTREE, retirer les outils de generation ne corrigeait
            # donc rien sur ce point precis. Les outils de generation
            # restent dans le catalogue automatique.
            return _router_outils(message_utilisateur, outils_disponibles_agent, historique)

        def _tache_prompt_optimiste():
            # Catalogue brut recupere UNE SEULE FOIS ici (11/09/2026) et
            # renvoye avec le reste, reutilise plus bas pour
            # demander_outils au lieu d'etre redemande.
            outil_force_contexte_seul = _fusionner_outils(None, outils_forces_contexte + outils_retenus_precedents)
            catalogue_complet, table_routage_complet = lister_outils_autorises_pour_agent(get_secret, user_id, agent_id, conversation_id, origine=origine, contexte_video=bool(contexte_video), client=client, recherche_approfondie=bool(recherche_approfondie))
            if canal_en_direct and user_id and lecture_ecran_pc_autorisee(origine):
                lecture_ecran_anticipee.append(lancer_lecture_anticipee(user_id, conversation_id, table_routage_complet))
            outils_mcp, table_routage = filtrer_catalogue_par_outil_force(catalogue_complet, table_routage_complet, outil_force_contexte_seul)
            outil_force_verifie_optimiste = [o["function"]["name"] for o in outils_mcp] if outil_force_contexte_seul else None
            system_final = _construire_system_prompt(message_utilisateur, agent_id, user_id, longueur_reponse, fuseau_horaire, recherche_forcee, outil_force_verifie_optimiste, sans_enseignant, mes_programmes, notions_programme_pertinentes, signalements_pertinents, code_id_actif is not None, persona_pedagogique, guide_actif, mode_source, actions_ecran, reponses_qcm_recentes, etat_editeur, configuration_etudiant, sommaire_memoire, client=client, libelles_client=libelles_client, origine=origine, langue_interface=langue_interface, skills_catalogue=skills_catalogue, bloc_connexions=bloc_connexions, recherche_approfondie=recherche_approfondie)
            return outils_mcp, table_routage, system_final, catalogue_complet, table_routage_complet

        with concurrent.futures.ThreadPoolExecutor() as executor:
            f_routeur = executor.submit(_tache_routeur)
            f_optimiste = executor.submit(_tache_prompt_optimiste)
        # CORRECTIF PERF (04/09/2026, bug remonté par Bourama : "clovis
        # répond trop lentement") : la décision d'entrer dans le bloc
        # coûteux ci-dessous (if outils_suggeres:) doit se baser
        # UNIQUEMENT sur ce que le ROUTEUR a réellement trouvé de
        # nouveau, jamais sur outils_forces_contexte, ces outils
        # toujours forcés (ex: gerer_document_bibliotheque pour clovis,
        # voir plus haut) sont de toute façon déjà inclus dans
        # outil_force_contexte_seul et donc dans le prompt "optimiste"
        # calculé en parallèle juste au-dessus (_tache_prompt_optimiste).
        # Avant ce correctif, fusionner outils_forces_contexte ici
        # rendait outils_suggeres non-vide à CHAQUE message pour clovis
        # (gerer_document_bibliotheque toujours présent), qui entrait
        # donc systématiquement dans le bloc `if outils_suggeres:` plus
        # bas, lequel jette le prompt optimiste déjà calculé et le
        # recalcule intégralement en séquentiel (routeur_outils_auto=true
        # pour clovis, confirmé en base) : coût payé sur 100% des
        # messages au lieu des seuls cas où le petit routeur suggère
        # vraiment quelque chose de nouveau, comme prévu à l'origine
        # (voir commentaire PERF 10/08 juste au-dessus).
        outils_suggeres_routeur = f_routeur.result()
        outils_suggeres = _fusionner_outils(outils_suggeres_routeur, outils_forces_contexte) or []
        outils_mcp, table_routage, system_final, catalogue_complet, table_routage_complet = f_optimiste.result()
        outil_force_verifie = None

        # PERF (10/08) : premier point où quelque chose serait révélé à
        # l'utilisateur (l'événement outils_suggeres juste en dessous),
        # c'est ici, et seulement ici, qu'on attend enfin la modération
        # lancée en tâche de fond plus haut (déjà terminée ou presque,
        # vu qu'elle a tourné en parallèle du routeur d'outils + de la
        # construction du prompt pendant tout ce temps).
        if f_moderation is not None:
            est_sur, categorie = f_moderation.result()
            f_moderation_executor.shutdown(wait=False)
            if not est_sur:
                logging.warning(f"Message bloqué par la modération d'entrée (gpt-oss-safeguard, {categorie}).")
                yield {"type": "reponse", "texte": MESSAGE_CONTENU_BLOQUE}
                return

        if outils_suggeres_routeur:
            # routeur_outils_auto (03/08, demande Bourama, agent par agent) :
            # colonne sur `agents`, false par defaut. Si true pour CET agent,
            # on saute l'etape bouton cliquable (evenement "outils_suggeres")
            # et on envoie directement la suggestion du routeur au modele,
            # comme si l'utilisateur avait force ces outils lui-meme,
            # aucune confirmation cliquee. Les autres agents gardent le
            # comportement bouton normal (return ci-dessous inchange).
            # 02/12/2026, regle "le chat n'attend rien" (CLAUDE.md) : reglage garde en memoire
            # du serveur (core/reglages_agent.py), jamais relu en bloquant le message.
            routeur_auto = bool(lire_reglage_agent(agent_id, "routeur_outils_auto", defaut=False))

            if routeur_auto:
                # Prompt optimiste invalide (calculé avec outil_force=None) :
                # DOIT être explicitement jeté, sinon le bloc plus bas
                # (`if system_final is None`) le laisserait passer tel
                # quel malgré outil_force mis à jour juste en dessous,
                # seul cas où on repaie le coût séquentiel, exactement
                # comme avant ce correctif.
                outil_force = _fusionner_outils(outils_suggeres, outils_retenus_precedents)
                outils_mcp = table_routage = system_final = None
                # Catalogue optimiste invalide lui aussi (calculé avec le
                # mauvais outil_force) : jeté pour forcer sa reconstruction
                # ci-dessous avec le bon filtre.
                catalogue_complet = table_routage_complet = None
            else:
                yield {"type": "outils_suggeres", "outils": [n for n in outils_suggeres if not str(n).startswith("__contexte_serveur__:")]}
                return
    else:
        outils_mcp = table_routage = system_final = None  # recalculés ci-dessous dans tous les autres cas
        catalogue_complet = table_routage_complet = None
        # Routeur général court-circuité ici (outil déjà forcé manuellement,
        # bouton "Aucun" cliqué, message avec image ou vidéo jointe, ou pas de
        # message) : les outils de contexte (comportement, programme, historique)
        # doivent quand même être fusionnés, ils ne dépendent pas du routeur
        # général. 25/10/2026, demande Bourama : un message avec pièce jointe
        # reçoit les mêmes outils qu'un message sans pièce jointe.
        outil_force = _fusionner_outils(outil_force, outils_forces_contexte + outils_retenus_precedents)

    # CORRECTION (29/07, Bourama) : la liste réelle d'outils (celle qui
    # part dans tools=... vers Groq, filtrée par autorisation agent en
    # base) doit être calculée AVANT le system prompt, et c'est ELLE qui
    # doit servir à annoncer "OUTIL(S) ACTIF(S)", jamais outil_force brut
    # (sélection frontend non vérifiée). Avant ce fix : si un outil
    # sélectionné (ex: generer_code) n'était pas autorisé en base pour cet
    # agent, il disparaissait silencieusement de outils_mcp mais le system
    # prompt continuait d'affirmer au modèle qu'il était "disponible et
    # prêt à être appelé", contradiction qui pouvait pousser le modèle à
    # halluciner un faux appel (bloc TOOL_CODE) plutôt que d'utiliser un
    # vrai outil absent de son schéma technique réel.
    if system_final is None:
        if catalogue_complet is not None:
            # Catalogue deja recupere plus haut (chemin routeur, prompt
            # optimiste toujours valide), reutilise tel quel, aucun
            # nouvel appel a lister_outils_autorises_pour_agent.
            outils_mcp, table_routage = filtrer_catalogue_par_outil_force(catalogue_complet, table_routage_complet, outil_force)
            outil_force_verifie = [o["function"]["name"] for o in outils_mcp] if outil_force else outil_force
        else:
            # Catalogue pas encore recupere ce tour-ci (chemin normal,
            # routeur desactive ou court-circuite) : recupere UNE SEULE
            # FOIS ici, reutilise plus bas pour demander_outils au lieu
            # d'etre redemande (11/09/2026, meme correctif que la branche
            # routeur juste au-dessus).
            catalogue_complet, table_routage_complet = lister_outils_autorises_pour_agent(get_secret, user_id, agent_id, conversation_id, origine=origine, contexte_video=bool(contexte_video), client=client, recherche_approfondie=bool(recherche_approfondie))
            outils_mcp, table_routage = filtrer_catalogue_par_outil_force(catalogue_complet, table_routage_complet, outil_force)
            outil_force_verifie = [o["function"]["name"] for o in outils_mcp] if outil_force else outil_force
        chrono.marquer("decouverte_outils")
        system_final = _construire_system_prompt(message_utilisateur, agent_id, user_id, longueur_reponse, fuseau_horaire, recherche_forcee, outil_force_verifie, sans_enseignant, mes_programmes, notions_programme_pertinentes, signalements_pertinents, code_id_actif is not None, persona_pedagogique, guide_actif, mode_source, actions_ecran, reponses_qcm_recentes, etat_editeur, configuration_etudiant, sommaire_memoire, client=client, libelles_client=libelles_client, origine=origine, langue_interface=langue_interface, skills_catalogue=skills_catalogue, bloc_connexions=bloc_connexions, recherche_approfondie=recherche_approfondie)
        chrono.marquer("construction_consigne")

        # PERF (10/08) : second (et dernier) point de vérification,
        # couvre tous les chemins qui ne passent PAS par le premier
        # (outil déjà forcé côté frontend, bouton "Aucun" cliqué, ou
        # message avec image/vidéo jointe). f_moderation.result() est
        # sans coût s'il a déjà terminé (cas normal, il tourne depuis le
        # tout début de la fonction), appeler .result() deux fois sur
        # le même Future ne relance rien, renvoie juste la même valeur.
        if f_moderation is not None:
            est_sur, categorie = f_moderation.result()
            f_moderation_executor.shutdown(wait=False)
            if not est_sur:
                logging.warning(f"Message bloqué par la modération d'entrée (gpt-oss-safeguard, {categorie}).")
                yield {"type": "reponse", "texte": MESSAGE_CONTENU_BLOQUE}
                return

    # Outil interne garder_outils (2026-09-04, demande Bourama) : ajouté
    # UNE SEULE FOIS ici, une fois outils_mcp définitivement établi (tous
    # les chemins ci-dessus convergent à ce point), voir
    # _outil_garder_outils. Rien à garder si aucun outil n'est proposé ce
    # tour-ci de toute façon. Le tour est aussi réinitialisé à liste vide
    # ici (jamais dans _agent_groq lui-même, qui peut être rappelé
    # plusieurs fois pour CE MÊME tour, cascade de secours, rattrapage
    # TOOL_CODE) : garder_outils, s'il est appelé plus loin, réécrira la
    # bonne valeur par-dessus avant la fin du tour.
    # 16/11/2026, demande Bourama (cache de prompt) : les outils forces par le contexte sortent de la
    # liste d'outils (qui part en tete de requete) et arrivent comme un outil trouve par
    # demander_outils : fiche a la fin du prompt, appel par appeler_outil. Ils restent dans
    # table_routage, donc executes. garder_outils garde sa condition d'avant (liste non vide AVANT
    # le retrait) pour que le modele puisse toujours garder les outils trouves.
    avait_des_outils = bool(outils_mcp)
    noms_outils_differes = set()
    if catalogue_complet is not None and outils_mcp:
        noms_avant_retrait = {o["function"]["name"] for o in outils_mcp}
        outils_mcp, fiches_outils_forces = differer_outils_forces(outils_mcp, outils_forces_contexte, outils_choisis_par_utilisateur)
        noms_outils_differes = noms_avant_retrait - {o["function"]["name"] for o in outils_mcp}
        if fiches_outils_forces and system_final:
            system_final += fiches_outils_forces + consigne_fichier(noms_outils_differes)
    if avait_des_outils:
        outils_mcp = outils_mcp + [_outil_garder_outils()]
        _ecrire_outils_retenus(conversation_id, [])

    # Outil interne demander_outils (etape 3, chantier "demander_outils",
    # 06/09/2026, demande Bourama ; toujours propose depuis le 10/09/2026,
    # meme si aucun autre outil n'est deja present) : ajoute juste apres
    # garder_outils, au meme point de convergence, voir
    # _preparer_demander_outils pour le catalogue complet + sa table de
    # routage necessaires au branchement reel dans _agent_groq
    # (core/boucle_agent.py). 25/10/2026, demande Bourama : un message avec image
    # ou video jointe recoit aussi le catalogue complet, donc demander_outils.
    # Gemini ne fait plus que decrire la piece jointe, c'est le grand modele qui
    # repond avec ses outils. Avant ce correctif, le prompt lui disait d'appeler
    # demander_outils alors qu'il ne lui etait pas fourni : il ecrivait l'appel
    # en texte brut dans sa reponse.
    if catalogue_complet is not None:
        outils_mcp = _preparer_demander_outils(outils_mcp, catalogue_complet, table_routage_complet, user_id=user_id)
        # Memoire eleve (27/09/2026) : seulement pour un utilisateur connecte,
        # un visiteur sans compte n'a pas de memoire a lire ni a ecrire.
        if user_id:
            outils_mcp, table_routage = _outils_memoire_toujours_disponibles(
                outils_mcp, table_routage, catalogue_complet, table_routage_complet
            )
        # Mode vocal bambara (14/11/2026, demande Bourama) : recherche web, recherche d'image,
        # recherche de video et lecture de video donnees a CHAQUE message de ce client, sans passer
        # par demander_outils. Aucun autre client n'est concerne.
        if est_client_voix_bambara(client):
            outils_mcp, table_routage = _outils_memoire_toujours_disponibles(
                outils_mcp, table_routage, catalogue_complet, table_routage_complet,
                noms=OUTILS_TOUJOURS_VOIX_BAMBARA,
            )

    # Outil interne commenter (25/11/2026, demande Bourama) : une courte note a l'utilisateur entre
    # deux appels d'outils, montree comme une ligne a point dans la timeline. Ajoute APRES
    # demander_outils pour que le tout premier tour (ou seul demander_outils est propose) puisse
    # deja commenter. Seulement quand des outils sont proposes (sinon rien a commenter), jamais au
    # client vocal bambara (aucune timeline a l'ecran). Definition fixe : le cache de prompt n'est pas casse.
    if outils_mcp and not est_client_voix_bambara(client):
        outils_mcp = outils_mcp + [_outil_commenter()]

    # Etat du canal dit au modele a chaque message (16/10/2026, demande Bourama) : active ou
    # non, et pour le canal actif la regle des cartes de videos et d'images (leur lien doit etre
    # ecrit, elles ne s'affichent pas d'elles-memes). Voir core/etat_canal_prompt.py.
    if system_final:
        system_final += bloc_etat_canal(bool(canal_en_direct), agent_id == "clovis")

    # Canal en direct sur PC (03/10/2026, demande Bourama) : etat de l'ecran
    # a jour lu avant le tour, voir core/ecran_pc_continu.py.
    if canal_en_direct and user_id and system_final:
        system_final += bloc_etat_ecran_pc_anticipe(
            lecture_ecran_anticipee[0] if lecture_ecran_anticipee else None, user_id, conversation_id, table_routage
        )

    if localisation and localisation.get("latitude") is not None and localisation.get("longitude") is not None:
        # Contexte "système/environnement" (2026-07-20) : position GPS
        # transmise explicitement par l'utilisateur (bouton dédié côté
        # frontend, jamais automatique/silencieux, voir BarreDeSaisie.tsx
        # et la permission navigateur navigator.geolocation). Ajoutée en
        # fin de prompt système, jamais comme un fait affirmé par
        # l'utilisateur lui-même.
        system_final += (
            "\n\nContexte de localisation (fourni par le navigateur de "
            "l'utilisateur, à utiliser seulement si pertinent pour la "
            f"question) : latitude {localisation['latitude']}, "
            f"longitude {localisation['longitude']}."
        )

    # Panneau "/" (05/12/2026) : éléments choisis pour ce message, ajoutés à la fin du prompt système
    # comme la localisation. Aucune lecture : le modèle les consulte avec ses outils (voir
    # core/contexte_ajoute.py). Une erreur ne bloque jamais le message.
    if contexte_ajoute and system_final:
        try:
            system_final += bloc_contexte_ajoute(contexte_ajoute, langue_interface)
        except Exception:
            logging.warning("Contexte ajouté ignoré (bloc illisible).")

    chrono.marquer("fin_construction_et_moderation")
    # Un lien collé n'est plus jamais récupéré à l'envoi (05/12/2026, demande Bourama) : le
    # message part tel quel, et c'est le modèle qui lit le lien avec ses outils s'il en a besoin.
    message_pour_modele = message_utilisateur

    # Chantier 15/09/2026 (demande Bourama) : reinjecte les resultats
    # d'outils des tours precedents (lecture de bibliotheque, skill,
    # recherche web, code recu...) dans ce qui part au modele, avant, un
    # outil deja execute etait "oublie" par le modele des le message
    # suivant, meme si son resultat restait affiche a l'ecran cote
    # utilisateur. Voir core/historique_outils.py pour le format choisi et
    # le mecanisme de resume au-dela de SEUIL_CARACTERES_OUTILS_HISTORIQUE.
    # 27/09/2026 : allege D'ABORD le texte brut des vieux messages (voir
    # core/historique_conversation.py, desormais pilote par le modele
    # lui-meme via marquer_sujet_clos, position fixe en filet de securite
    # seulement), PUIS enrichit/allege separement leurs resultats d'outils
    # deux mecanismes independants, meme principe (rappel gratuit +
    # recuperation a la demande). Le suivi de taille est ajoute au prompt
    # systeme pour que le modele sache s'il doit clore un sujet.
    # La version allegee de l'historique n'est utilisee que si l'outil de
    # rappel correspondant est reellement propose ce tour-ci (jamais de rappel
    # qui renvoie vers un outil absent, ex. chemin image sans outils).
    # modele_force (Claude/GPT/Gemini/Grok/DeepSeek choisi dans le sélecteur, voir plus bas) reçoit
    # les outils MCP et les 3 outils de gestion d'historique comme la cascade : DeepSeek depuis le
    # 15/10/2026, Claude, GPT, Gemini et Grok depuis le 20/10/2026. Seul un modèle resté en texte
    # seul (clé API absente) n'a aucun outil, ce que modele_a_des_outils indique.
    # Les outils forces sortis de la liste (voir differer_outils_forces) restent proposes ce tour-ci : leur
    # fiche est a la fin du prompt. Sans les compter ici, l'allegement de l'historique, la note
    # d'avancement et le journal des outils croiraient les trois outils d'historique absents.
    noms_outils_tour = set() if (modele_force and not modele_a_des_outils(modele_force)) else ({o["function"]["name"] for o in (outils_mcp or [])} | noms_outils_differes)
    if a_des_messages_allegers(historique_allege) and "rappeler_echange_conversation" not in noms_outils_tour:
        historique_pour_modele = historique
    else:
        historique_pour_modele = historique_allege
    note_historique = note_avancement_historique(historique_pour_modele) if "marquer_sujet_clos" in noms_outils_tour else ""
    # 06/11/2026 : les resultats d'outils des tours precedents ne sont plus ecrits dans les
    # messages assistant (des modeles comme GLM recopiaient ce format dans leur reponse). Ils
    # forment un journal ajoute au message systeme, et les messages assistant restent du texte
    # seul. system_modele est ce que le modele recoit comme consigne systeme sur tous les
    # chemins ; system_final reste inchange pour les appels qui n'ont pas besoin du journal.
    journal_outils = journal_outils_historique(historique_pour_modele, "rappeler_resultat_outil" in noms_outils_tour)
    # Cache de prompt (07/11/2026, demande Bourama) : le premier message systeme ne garde que la partie
    # STABLE du prompt. Ce qui change a chaque message (voir MARQUEUR_PARTIE_VARIABLE, dans
    # core/construction_system_prompt.py), le journal des outils et la note d'avancement forment un
    # second message systeme place APRES l'historique : l'historique, lui, reste identique d'un tour
    # a l'autre et les fournisseurs le relisent depuis leur cache au lieu de le refacturer. Memes
    # textes, memes ordres ; seul l'endroit change. Sans marqueur, comportement d'avant.
    # system_modele : le meme prompt en UN seul texte (marqueur retire), pour les chemins qui n'ont qu'un
    # champ systeme unique (modeles premium, Google), inchange par rapport a avant.
    system_modele = system_final.replace(MARQUEUR_PARTIE_VARIABLE, "\n\n") + (("\n\n" + journal_outils) if journal_outils else "")
    tete_systeme, queue_systeme = separer_partie_variable(system_final)
    queue_systeme = "\n\n".join(partie for partie in (queue_systeme.strip(), journal_outils, note_historique) if partie)
    messages_base = [{"role": "system", "content": tete_systeme}]
    messages_base += historique_texte_seul(historique_pour_modele)
    if queue_systeme:
        messages_base.append({"role": "system", "content": queue_systeme})
    ajouter_question(messages_base, message_pour_modele, system_modele, arret_tour)

    # ETAPE 5 (11/09/2026) : meta_utilisateur (piece jointe pour affichage
    # frontend + desormais la description elle-meme, voir plus bas) doit
    # pouvoir atteindre TOUS les points de sauvegarde de la cascade plus
    # bas (DeepSeek/Groq/fallbacks/Gemini), pas seulement l'ancien retour
    # anticipe du chemin image, d'ou la definition ici, avant la
    # branche image, a None par defaut pour un message texte classique.
    meta_utilisateur = None
    # Minuteurs du chat (20/09/2026) : message envoye par l'appli et non
    # par l'etudiant, a ne jamais afficher comme une bulle de l'etudiant
    # (voir api/chat.py, champ message_automatique). Aucun chemin
    # "message automatique" n'a de piece jointe : la branche image plus
    # bas, qui remplace meta_utilisateur, ne le concerne donc jamais.
    if message_automatique:
        meta_utilisateur = {"automatique": True}
    if contexte_video:
        meta_utilisateur = {**(meta_utilisateur or {}), "contexte_video": meta_contexte_video}

    # Question gardee des son arrivee (15/11/2026, bug remonte par Bourama : derniers messages
    # et certains messages perdus). Avant, elle n'etait ecrite qu'a la fin du tour avec la
    # reponse, et rien n'etait garde si la reponse etait vide, en erreur, en pause ou coupee
    # par un redemarrage. La reponse viendra se rattacher a cette ligne (question_id). Pas
    # pour un reessai (la question existe deja) ni pour un message automatique (minuteur).
    question_id = None
    if user_id and not regenerer and not message_automatique:
        # En arriere-plan (01/12/2026) : rend un Future, lu a la fin du tour par _sauvegarder_echange.
        question_id = _enregistrer_question_en_fond(
            user_id, agent_id, _texte_a_enregistrer(message_utilisateur, message_enregistre),
            conversation_id, parent_id, meta_utilisateur, version_de,
        )
        if getattr(arret_tour, "comparaison", None) is not None:
            arret_tour.comparaison.question = question_id

    parties_images = None  # images envoyees telles quelles au modele choisi, voir plus bas
    if toutes_les_urls_images or images_base64:
        # Chemin dédié image(s) : voir docstring ci-dessus. Pas de cascade
        # multi-modeles ici, Gemini est le seul maillon capable de traiter
        # de la vision, s'il echoue, il n'y a pas de second recours
        # multimodal. `images_base64` (2026-07-20) : frames extraites d'une
        # vidéo par _extraire_frames_video, voir la branche vidéo dédiée
        # dans api/uploads.py:uploader_video_chat, même mécanique que
        # l'image simple, juste plusieurs inline_data au lieu d'un seul.
        images = []
        # Correctif 12/09/2026 (Bourama) : plusieurs images possibles
        # maintenant (toutes_les_urls_images). Chaque URL est telechargee
        # independamment, si l'une echoue, on continue avec les autres
        # (log de l'echec) plutot que d'abandonner tout le message ; on ne
        # renvoie une erreur bloquante que si AUCUNE image (URL ou base64)
        # n'a pu etre recuperee au final.
        urls_en_echec = []
        for une_url in toutes_les_urls_images:
            try:
                images.append(_telecharger_image(une_url))
            except Exception as e:
                logging.error(f"ERREUR TELECHARGEMENT IMAGE ({une_url}): {e}")
                urls_en_echec.append(une_url)
        if images_base64:
            for image_b64 in images_base64:
                images.append((base64.b64decode(image_b64), "image/jpeg"))

        if not images:
            # Aucune image recuperable au final (toutes les URLs ont
            # echoue, et pas de frames video en secours), meme message
            # d'erreur bloquant qu'avant le correctif, une seule image en
            # echec.
            logging.error(f"ERREUR TELECHARGEMENT IMAGE(S) -- aucune image recuperee sur {len(toutes_les_urls_images)} URL(s) : {urls_en_echec}")
            yield {"type": "reponse", "texte": "Désolé, je n'ai pas pu récupérer l'image envoyée. Réessaie."}
            return

        gemini_messages = [
            {"role": "user" if m["role"] != "assistant" else "model", "parts": [{"text": m["content"]}]}
            for m in messages_base[:-1] if m["role"] != "system"
        ]
        gemini_messages.append({
            "role": "user",
            "parts": _construire_parts_gemini(message_pour_modele, images),
        })

        # ETAPES 1 a 5 (11/09/2026, chantier "image -> grand modele",
        # demande Bourama) : Gemini ne repond plus a l'etudiant sur ce
        # chemin, il decrit/transcrit fidelement l'image ou la video en
        # texte (etape 1). Cette description est ensuite injectee dans
        # message_pour_modele/messages_base, qui alimentent la cascade
        # normale plus bas, le grand modele est desormais consulte pour
        # ce message, avec tous ses outils (etape 2). Si la description
        # echoue, le grand modele en est prevenu explicitement (etape 3).
        # La description (ou son echec) est aussi ecrite durablement dans
        # meta_utilisateur, jamais perdue (etape 4), et cette variable est
        # desormais transmise a tous les points de sauvegarde de la
        # cascade plus bas (etape 5). Reste a traiter : cout/latence
        # (etape 6), toujours sur cette meme branche.
        instruction_description_gemini = (
            "Tu es un outil de vision qui vient en appui d'un assistant "
            "pedagogique, tu ne t'adresses jamais directement a l'eleve. "
            "Decris ou transcris fidelement, en francais, tout ce que "
            "contient l'image ou la video ci-jointe : texte imprime ou "
            "manuscrit transcrit mot pour mot (enonce d'exercice, "
            "consigne...), schemas, graphiques, tableaux, formules. Reste "
            "factuel et complet, ne reponds a aucune question qui pourrait "
            "apparaitre dans l'image et n'ajoute aucune interpretation ou "
            "resolution de ta part. Cette description sera transmise telle "
            "quelle a un autre assistant qui repondra reellement a l'eleve."
        )

        description_accumulee = []
        description_generee = ""
        description_echec = False
        meta_utilisateur = {"pieces_jointes": []}
        # Correctif 12/09/2026 : une entree par image reellement recuperee
        # (celles en echec de telechargement ne sont pas presentees comme
        # une piece jointe valide a l'eleve), plus l'ordre d'origine des
        # URLs est garde tel quel.
        for une_url in toutes_les_urls_images:
            if une_url in urls_en_echec:
                continue
            meta_utilisateur["pieces_jointes"].append({
                "nom": une_url.split("/")[-1].split("?")[0] or "image",
                "type": "image",
                "previewUrl": une_url,
            })
        if images_base64:
            # Pas d'URL persistante disponible ici (frames extraites a la
            # volee, voir api/uploads.py:uploader_video_chat), la video
            # originale est bien stockee cote bibliotheque mais son URL
            # n'est aujourd'hui pas transmise jusqu'a chat(). Best-effort :
            # on note au moins qu'une video etait jointe, plutot que de
            # perdre totalement la trace.
            meta_utilisateur["pieces_jointes"].append({
                "nom": "vidéo",
                "type": "video",
                "erreur": "aperçu non conservé après rechargement",
            })
        # Capacites des modeles (16/12/2026) : un modele choisi et verifie capable de voir recoit
        # l'image lui-meme (meme boucle avec outils), sans passer par Gemini. Les images extraites
        # d'une video, et tout ce qui ne remplit pas les conditions, restent lus par Gemini.
        if (modele_force and not images_base64 and not str(modele_force).startswith("deepseek")
                and client_avec_outils(modele_force)):
            parties_images = parties_images_directes(modele_force, images)

        if parties_images is None:
            try:
                # 27/09/2026 (demande Bourama, suite à l'audit du chantier OCR
                # scan PDF) : étape 6 déjà notée plus haut comme "reste à
                # traiter" (coût/latence), avant d'appeler Gemini, on tente
                # Tesseract (gratuit, local) sur chaque image. Si TOUTES les
                # images donnent un texte suffisant, on saute l'appel Gemini
                # entièrement (pas de coût, pas de dépendance au quota) ; dès
                # qu'UNE SEULE image est insuffisante (photo, schéma, écriture
                # manuscrite...), on revient au comportement Gemini existant
                # pour tout le lot, inchangé, pas de mélange partiel qui
                # complexifierait la suite. Ne s'applique qu'aux images
                # (`images`, bytes déjà en main) : les frames vidéo passent
                # aussi par `images`, donc couvertes pareil.
                textes_tesseract = [ocr_tesseract_image_fiable(contenu_image) for contenu_image, _ in images]
                tesseract_suffisant = all(textes_tesseract)

                yield {"type": "statut", "texte": "Lecture de l'image..."}

                if tesseract_suffisant:
                    description_generee = "\n\n".join(textes_tesseract)
                    logging.info(f"Description TESSERACT (image) générée : {len(description_generee)} caractères (Gemini non appelé)")
                    yield {"type": "statut_termine", "texte": "Lecture de l'image effectuée"}
                else:
                    # ETAPE 6 (11/09/2026, demande Bourama) : visuel pour l'eleve
                    # pendant la latence ajoutee par ce chantier, meme mecanisme
                    # SSE statut/statut_termine deja utilise pour les outils
                    # (StatutOutil.tsx cote frontend, rien de nouveau a creer),
                    # meme style de libelle ("... " / "effectuee" / "a echoue").
                    # Les etapes suivantes ("reflechit" puis le texte de reponse)
                    # sont deja couvertes par l'existant (IndicateurReflexion,
                    # streaming normal) une fois cette bulle disparue.
                    client_google = genai.Client(
                    api_key=get_secret("GOOGLE_API_KEY"),
                    http_options=types.HttpOptions(api_version="v1beta"),
                )
                    response = client_google.models.generate_content_stream(
                        model=GOOGLE_MODEL,
                        contents=gemini_messages,
                        config=types.GenerateContentConfig(
                            system_instruction=instruction_description_gemini
                        )
                    )
                    for chunk in response:
                        if chunk.text:
                            description_accumulee.append(chunk.text)
                    description_generee = "".join(description_accumulee)
                    logging.info(f"Description GEMINI (image) générée : {len(description_generee)} caractères")
                    yield {"type": "statut_termine", "texte": "Lecture de l'image effectuée"}
            except Exception as e:
                # ETAPE 3 (11/09/2026, demande Bourama) : la description echoue
                # on continue quand meme vers le grand modele (pas d'arret
                # complet), mais il doit savoir qu'une image/video etait jointe
                # et que sa description a echoue, plutot que de traiter le
                # message comme s'il n'y avait jamais eu de piece jointe. Voir
                # bloc juste en dessous.
                description_echec = True
                logging.error(f"ERREUR GEMINI (image): {e}")
                yield {"type": "statut_termine", "texte": "Lecture de l'image a échoué"}

        # ETAPE 2 (11/09/2026) : la description remplace/complete
        # message_pour_modele (en gardant la question d'origine de
        # l'eleve), et c'est cette variable qui alimente messages_base
        # utilise par toute la cascade normale plus bas, exactement
        # comme s'il n'y avait jamais eu d'image. Plus de `return` ici :
        # le code continue son chemin normal vers le grand modele.
        if description_generee:
            message_pour_modele = (
                f"{message_pour_modele}\n\n"
                "[Contenu de l'image ou de la vidéo jointe par l'utilisateur, "
                "décrit/transcrit par un outil de vision]\n"
                f"{description_generee}"
            )
            messages_base[-1]["content"] = message_pour_modele
            # ETAPE 4 (11/09/2026, demande Bourama : "on garde comme une
            # piece jointe, on ne la perd jamais") : la description est
            # ecrite sur chaque piece jointe de meta_utilisateur, colonne
            # jsonb non purgee de historique_conversations (voir
            # persistance_echanges.py), persiste donc durablement, pas
            # seulement injectee dans ce tour-ci, et reste disponible si
            # l'eleve reparle de cette image plus tard dans la conversation.
            for piece_jointe in meta_utilisateur["pieces_jointes"]:
                piece_jointe["description"] = description_generee
        elif description_echec:
            # ETAPE 3 : le grand modele doit savoir qu'une piece jointe
            # existait et n'a pas pu etre lue, pas la traiter en silence
            # comme un message texte ordinaire.
            message_pour_modele = (
                f"{message_pour_modele}\n\n"
                "[L'utilisateur a joint une image ou une vidéo à ce message, mais "
                "la lecture automatique de son contenu a échoué : tu n'as "
                "donc pas accès à ce qu'elle contient. Si c'est nécessaire "
                "pour répondre, dis-le à l'utilisateur et demande-lui de "
                "redécrire ce que montre l'image/la vidéo, ou de la "
                "renvoyer.]"
            )
            messages_base[-1]["content"] = message_pour_modele
            # ETAPE 4 : meme piece jointe conservee, mais avec l'echec note
            # au lieu d'une description, jamais perdue silencieusement.
            for piece_jointe in meta_utilisateur["pieces_jointes"]:
                piece_jointe["description_echec"] = True

        # Detourage SAM (31/10/2026, demande Bourama) : le modele ne voit
        # sinon que la description de l'image, jamais son adresse. On lui
        # donne les liens reels des images jointes a ce message, comme
        # pour les medias joints (lire_media_conversation), pour qu'il
        # puisse les passer tels quels a detourer_objet_image.
        if toutes_les_urls_images:
            liens = ", ".join(toutes_les_urls_images)
            message_pour_modele = (
                f"{message_pour_modele}\n\n"
                f"[Lien reel de l'image jointe a ce message : {liens}. "
                "Si l'eleve demande de detourer ou d'isoler un objet de "
                "cette image, utilise l'outil detourer_objet_image avec "
                "exactement ce lien comme image_url (jamais invente) et "
                "le nom de l'objet comme consigne. Pour la revoir : gerer_execution_code, voir_image, url_fichier=ce lien.]"
            )
            messages_base[-1]["content"] = message_pour_modele

    # --- Zip joint (26/09/2026, chantier "zip en conversation", plan
    # valide par Bourama) : le dezipage a deja demarre en tache de fond
    # DES l'upload (voir api/uploads.py:demarrer_zip_chat), avant meme
    # l'envoi de ce message. On reprend ici la ou le thread de fond en
    # est et on termine le travail restant, en streamant un evenement
    # statut PAR FICHIER de l'archive (voir core/zip_chat.py:
    # iterer_statuts) plutot qu'un seul global comme pour l'image
    # ci-dessus, ces evenements portent nom_outil/nom_lisible pour
    # beneficier de la fusion "xN" deja existante cote frontend
    # (OutilResultatBulle.tsx:cleFusion), exactement comme un outil
    # appele plusieurs fois de suite. Contrairement a un document seul
    # (uploader_document_chat, injection immediate du texte extrait),
    # ici seul un SOMMAIRE est injecte, au modele de choisir lui-meme
    # quel(s) fichier(s) lire via gerer_fichier_conversation (action
    # "lire"), demande explicite de Bourama.
    if zips_en_attente:
        # meta_utilisateur vaut None par defaut pour un message texte
        # classique (voir plus haut), jamais initialise ici si aucune
        # image n'accompagnait le zip, contrairement au chemin image qui
        # le fait lui-meme plus haut.
        if meta_utilisateur is None:
            meta_utilisateur = {"pieces_jointes": []}
        elif "pieces_jointes" not in meta_utilisateur:
            meta_utilisateur["pieces_jointes"] = []
        for job_id in zips_en_attente:
            for evenement in _iterer_statuts_zip(job_id):
                yield evenement
            etat_job = _obtenir_etat_zip(job_id)
            if etat_job is None:
                continue
            digest = _construire_digest_zip(job_id)
            if digest:
                message_pour_modele = f"{message_pour_modele}\n\n{digest}"
                messages_base[-1]["content"] = message_pour_modele
            meta_utilisateur["pieces_jointes"].append({
                "nom": etat_job["nom_zip"],
                "type": "zip",
                "job_id": job_id,
            })

    chrono.marquer("preparation_historique")
    chrono.ecrire()

    # Bouton « Forcer une recherche web » (07/12/2026) : la boucle d'agent cherche avant de répondre.
    recherche_imposee = (
        requete_de_recherche(_texte_a_enregistrer(message_utilisateur, message_enregistre), historique)
        if recherche_forcee else None
    )

    if modele_force:
        yield from _modele_force(
            modele_force=modele_force, messages_base=messages_base, parties_images=parties_images,
            longueur_reponse=longueur_reponse, recherche_imposee=recherche_imposee, user_id=user_id,
            agent_id=agent_id, message_utilisateur=message_utilisateur,
            message_enregistre=message_enregistre, conversation_id=conversation_id,
            meta_utilisateur=meta_utilisateur, parent_id=parent_id, question_id=question_id,
            regenerer=regenerer, arret_tour=arret_tour, historique=historique,
            langue_interface=langue_interface, erreurs_typees=erreurs_typees,
            effort_reflexion=effort_reflexion, system_modele=system_modele, outils_mcp=outils_mcp,
            table_routage=table_routage, catalogue_complet=catalogue_complet,
            table_routage_complet=table_routage_complet, system_final=system_final
        )
        return

    yield from _cascade_modeles(
        agent_id=agent_id, messages_base=messages_base, longueur_reponse=longueur_reponse,
        effort_reflexion=effort_reflexion, recherche_imposee=recherche_imposee, user_id=user_id,
        conversation_id=conversation_id, message_utilisateur=message_utilisateur,
        message_enregistre=message_enregistre, meta_utilisateur=meta_utilisateur, parent_id=parent_id,
        question_id=question_id, regenerer=regenerer, arret_tour=arret_tour, historique=historique,
        system_modele=system_modele, erreurs_typees=erreurs_typees, langue_interface=langue_interface,
        outils_mcp=outils_mcp, table_routage=table_routage, catalogue_complet=catalogue_complet,
        table_routage_complet=table_routage_complet, system_final=system_final
    )


if "." in __name__:  # chargé comme core.main ; sinon core/ est sur le chemin Python
    from core.main_cascade import _cascade_modeles  # noqa: F401,E402
else:
    from main_cascade import _cascade_modeles  # noqa: F401,E402


if "." in __name__:  # chargé comme core.main ; sinon core/ est sur le chemin Python
    from core.main_modele_force import _modele_force  # noqa: F401,E402
else:
    from main_modele_force import _modele_force  # noqa: F401,E402


if "." in __name__:  # chargé comme core.main ; sinon core/ est sur le chemin Python
    from core.main_reprise_confirmation import _reprise_apres_confirmation  # noqa: F401,E402
else:
    from main_reprise_confirmation import _reprise_apres_confirmation  # noqa: F401,E402


if "." in __name__:  # chargé comme core.main ; sinon core/ est sur le chemin Python
    from core.main_reprise_continuer import _reprise_continuer_agent  # noqa: F401,E402
else:
    from main_reprise_continuer import _reprise_continuer_agent  # noqa: F401,E402
