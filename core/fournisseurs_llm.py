"""
Fournisseurs LLM premium (Claude, GPT, Gemini, Grok, DeepSeek) -- gardes-fous
"abonnement" par agent, distincts de la cascade Groq/Gemini-vision de
main.py qui reste le comportement PAR DEFAUT (voir GROQ_PRIMARY).

Contexte (voir page Notion "Pricing", 01/08/2026) : on debloque un `distributeur` (fournisseur) et un
abonnement (le palier de la personne : free, pro, max, ultra). La hierarchie des distributeurs est
CUMULATIVE DESCENDANTE :

    claude > gpt > gemini > deepseek > grok > meta

debloquer "claude" donne aussi acces a gpt/gemini/deepseek/grok/meta.

Classement des modeles (16/12/2026, demande de Bourama) : un modele n'a plus de nom de palier. Il porte
seulement son groupe, de 1 a 5 (1 Elite, 2 Puissant, 3 Avance, 4 Standard, 5 Basique ; les noms affiches
viennent de Supabase, textes puissance_groupe_<n>). Chaque abonnement (table abonnements) ouvre tous les
groupes depuis le plus leger jusqu'au groupe le plus puissant qu'il donne : un abonnement qui ouvre le
groupe 2 ouvre aussi les groupes 3, 4 et 5.

IMPORTANT : ces identifiants de modele bougent vite (nouvelles versions
tous les 1-2 mois chez chaque fournisseur). Depuis le 15/10/2026 ils se
reglent dans Supabase (tables fournisseurs_llm, modeles_llm et
textes_modeles_llm), sans toucher au code ni redeployer : le backend relit
la configuration environ toutes les minutes. HIERARCHIE_MODELES ci-dessous
ne sert plus que de valeur de repli si Supabase ne repond pas.

LIMITE CONNUE (v1, 02/08/2026) : ces fournisseurs premium repondent en
TEXTE SEUL, sans les outils MCP (Wolfram, RAG, Notion, recherche web...).
Meme limitation que le chemin Gemini-vision existant dans main.py (voir
_construire_parts_gemini) -- brancher les outils sur les 3 nouveaux SDKs
(formats de tool-calling tous differents) est un chantier a part, pas
fait ici. A previlegier pour la v2 si Bourama le confirme.
"""

import json
import os
import time
import logging
import threading
from datetime import datetime, timezone

logging.basicConfig(level=logging.INFO)


def get_secret(key):
    return os.environ.get(key)


# Ordre = hierarchie cumulative descendante (voir docstring plus haut).
ORDRE_DISTRIBUTEURS = ["claude", "gpt", "gemini", "deepseek", "grok", "meta", "zai", "alibaba", "nvidia", "openrouter"]

# Groupes de modeles, du plus leger au plus puissant : 5 Basique, 4 Standard, 3 Avance, 2 Puissant, 1 Elite.
ORDRE_GROUPES = [5, 4, 3, 2, 1]

# Abonnements, du plus bas au plus haut, avec le groupe le plus puissant que chacun ouvre. Valeur de repli
# seulement : la vraie liste est la table abonnements de Supabase.
ABONNEMENTS_REPLI = [("free", 5), ("pro", 2), ("max", 1), ("ultra", 1)]

# Repli seulement, quand Supabase ne repond pas : la vraie configuration vient de la table modeles_llm.
# Chaque fournisseur range ses modeles par groupe. Identifiants alignes le 20/10/2026 sur ceux de Supabase.
HIERARCHIE_MODELES = {
    "claude": {
        1: {"id": "claude-fable-5-2", "label": "Claude Fable 5.2"},
        2: {"id": "claude-opus-5-5", "label": "Claude Opus 5.5"},
        3: {"id": "claude-sonnet-5-5", "label": "Claude Sonnet 5.5"},
        4: {"id": "claude-haiku-5-5", "label": "Claude Haiku 5.5"},
    },
    "gpt": {
        1: {"id": "gpt-6.3-astra", "label": "GPT-6.3 Astra"},
        2: {"id": "gpt-6.2-sol", "label": "GPT-6.2 Sol"},
        3: {"id": "gpt-6.1-terra", "label": "GPT-6.1 Terra"},
        4: {"id": "gpt-6-luna", "label": "GPT-6 Luna"},
    },
    "gemini": {
        # Gemini 3.5 Flash-Lite est masque dans Supabase (actif = false), il tenait le groupe 5.
        # 20/12/2026 : Gemini 4 Argon (groupe 3) est retire, Google ne le propose plus (masque dans Supabase aussi).
        1: {"id": "gemini-4-carbon", "label": "Gemini 4 Carbon"},
        2: {"id": "gemini-4-neon", "label": "Gemini 4 Neon"},
        4: {"id": "gemini-4-hydrogen", "label": "Gemini 4 Hydrogen"},
    },
    "grok": {
        # Seulement grok-4.3, grok-4.7 et grok-build-0.1 (modele de code). Pas grok-4.20-multi-agent
        # (recherche approfondie en beta).
        2: {"id": "grok-4.7", "label": "Grok 4.7"},
        3: {"id": "grok-4.3", "label": "Grok 4.3"},
        4: {"id": "grok-build-0.1", "label": "Grok Build 0.1"},
    },
    "deepseek": {
        # L'API DeepSeek n'expose que 2 modeles stables a la fois (deepseek-v4-flash et deepseek-v4-pro),
        # sans nom par version. L'identifiant deepseek-v4-flash ne change pas, il sert de cle (modele
        # prefere des eleves, cascade). Les slugs Baseten sont traduits depuis l'identifiant direct par
        # core/adaptateur_baseten.py quand l'interrupteur est ON.
        2: {"id": "deepseek-v4-pro", "label": "DeepSeek V4 Pro", "baseten": "deepseek-ai/DeepSeek-V4-Pro-0813"},
        4: {"id": "deepseek-v4-flash", "label": "DeepSeek V4.1 Flash", "baseten": "deepseek-ai/DeepSeek-V4-Flash-0731"},
    },
    "meta": {
        # Muse Spark Open passe seulement par Baseten (baseten_seul), Muse Glimmer 30B seulement par Vultr
        # (vultr_seul) : ouverts a tout le monde. Jamais les identifiants contributor : les donnees des
        # eleves ne doivent pas entrainer les modeles Meta.
        1: {"id": "muse-wonder-1.0", "label": "Muse Wonder"},
        3: {"id": "muse-spark-1.3", "label": "Muse Spark 1.3"},
        4: {"id": "muse-spark-open", "label": "Muse Spark Open", "baseten": "meta-models/muse-spark-open-1026", "baseten_seul": True},
        5: {"id": "muse-glimmer-30b", "label": "Muse Glimmer 30B", "vultr": "muse-glimmer-30b", "vultr_seul": True},
    },
    # Z.ai, Alibaba et NVIDIA : servis par Vultr Serverless Inference, une seule cle (VULTR_INFERENCE_API_KEY),
    # jamais en Bientot.
    "zai": {
        4: {"id": "glm-5.3", "label": "GLM 5.3", "vultr": "glm-5.3", "vultr_seul": True},
        5: {"id": "glm-5.3-flash", "label": "GLM 5.3 Flash", "vultr": "glm-5.3-flash", "vultr_seul": True},
    },
    "alibaba": {
        4: {"id": "qwen3.8-27b", "label": "Qwen 3.8 27B", "vultr": "qwen3.8-27b", "vultr_seul": True},
        5: {"id": "qwen3.8-flash-next", "label": "Qwen 3.8 Flash Next", "vultr": "qwen3.8-flash-next", "vultr_seul": True},
    },
    "nvidia": {
        5: {"id": "nemotron-nano-omni-30b-a3b-reasoning", "label": "Nemotron Nano Omni 30B", "vultr": "nemotron-3-nano-omni-30b-a3b-reasoning", "vultr_seul": True},
    },
    # OpenRouter : le routeur de modeles gratuits, dernier de la liste pour que tout agent debloque a un
    # fournisseur le recoive (hierarchie cumulative descendante).
    "openrouter": {
        5: {"id": "openrouter/free", "label": "Free Models Router"},
    },
}

# Gating pattern (voir principe etabli sur les autres fonctionnalites de
# la plateforme) : un fournisseur sans cle API configuree disparait
# silencieusement de la liste, jamais d'erreur visible pour l'usager.
VARIABLES_CLE_PAR_DISTRIBUTEUR = {
    "claude": "ANTHROPIC_API_KEY",
    "gpt": "OPENAI_API_KEY",
    "gemini": "GOOGLE_API_KEY",  # reprend la cle Gemini deja utilisee par main.py si presente
    "grok": "XAI_API_KEY",
    "deepseek": "DEEPSEEK_API_KEY",
    "meta": "MODEL_API_KEY",
    # Z.ai, Alibaba et NVIDIA passent tous par Vultr : une seule cle pour les trois.
    "zai": "VULTR_INFERENCE_API_KEY",
    "alibaba": "VULTR_INFERENCE_API_KEY",
    "nvidia": "VULTR_INFERENCE_API_KEY",
    # OpenRouter (11/12/2026) : routeur de modeles gratuits, sa propre cle.
    "openrouter": "OPENROUTER_API_KEY",
}

# Vultr Serverless Inference (04/11/2026, hackathon Vultr Agent Rush, demande Bourama) : API
# compatible OpenAI (Chat Completions), seule la base_url change. Vultr n'est PAS un fournisseur
# du selecteur : c'est une route possible pour DeepSeek, exactement comme Baseten (interrupteur
# vultr_actif dans Supabase, voir core/adaptateur_vultr_deepseek.py).
# Cle Serverless Inference, distincte de la cle de l'API Vultr qui sert a louer des serveurs.
VARIABLE_CLE_VULTR = "VULTR_INFERENCE_API_KEY"
# L'adresse se regle par la variable VULTR_INFERENCE_BASE_URL ; a defaut, celle donnee par la
# page du hackathon.
ADRESSE_VULTR_PAR_DEFAUT = "https://api.vultrinference.com/v1"
VARIABLE_ADRESSE_VULTR = "VULTR_INFERENCE_BASE_URL"


def adresse_vultr():
    """Adresse de l'API Vultr Serverless Inference (variable d'environnement, sinon valeur par defaut)."""
    return get_secret(VARIABLE_ADRESSE_VULTR) or ADRESSE_VULTR_PAR_DEFAUT


def creer_client_vultr(cle=None):
    """
    Client OpenAI pointe sur Vultr. Meme appel que le SDK OpenAI (client.chat.completions.create).
    None si la cle est absente (l'appelant retombe alors sur son chemin habituel).
    """
    cle = cle or get_secret(VARIABLE_CLE_VULTR)
    if not cle:
        return None
    from openai import OpenAI
    return OpenAI(api_key=cle, base_url=adresse_vultr(), max_retries=1)


# OpenRouter (11/12/2026, demande de Bourama) : API compatible OpenAI (Chat Completions), seule la base_url
# change. Le seul modele du selecteur est le routeur openrouter/free (core/adaptateur_openrouter.py).
# La cle se pose dans le serveur (OPENROUTER_API_KEY), jamais dans le code.
ADRESSE_OPENROUTER_PAR_DEFAUT = "https://openrouter.ai/api/v1"
VARIABLE_ADRESSE_OPENROUTER = "OPENROUTER_BASE_URL"


def adresse_openrouter():
    """Adresse de l'API OpenRouter (variable d'environnement, sinon valeur par defaut)."""
    return get_secret(VARIABLE_ADRESSE_OPENROUTER) or ADRESSE_OPENROUTER_PAR_DEFAUT


def creer_client_openrouter(cle=None):
    """
    Client OpenAI pointe sur OpenRouter. Meme appel que le SDK OpenAI (client.chat.completions.create).
    None si la cle est absente (l'appelant retombe alors sur son chemin habituel).
    """
    cle = cle or cle_api_du_distributeur("openrouter")
    if not cle:
        return None
    from openai import OpenAI
    return OpenAI(api_key=cle, base_url=adresse_openrouter(), max_retries=1)


def creer_client_openrouter_avec_adaptateur():
    """Client avec l'appel du SDK OpenAI pour openrouter/free, ou None si la cle OpenRouter est absente."""
    client = creer_client_openrouter()
    if client is None:
        return None
    try:
        from adaptateur_openrouter import ClientOpenRouterGratuit
    except ImportError:
        from core.adaptateur_openrouter import ClientOpenRouterGratuit
    return ClientOpenRouterGratuit(client)


def cle_openrouter_disponible():
    """True si la cle OpenRouter est posee sur le serveur."""
    # Le nom de la variable se regle dans Supabase (fournisseurs_llm.variable_cle_api de "openrouter", 18/12/2026 : OPENROUTER_API_KEY_5).
    return bool(cle_api_du_distributeur("openrouter"))


def info_openrouter_seul(modele_id, config=None):
    """Slug OpenRouter d'un modele servi UNIQUEMENT par OpenRouter, None pour tout autre modele."""
    config = config or _config_modeles()
    for paliers in (config.get("modeles") or {}).values():
        for info in paliers.values():
            if info.get("id") == modele_id and info.get("openrouter_seul") and info.get("openrouter"):
                return info["openrouter"]
    return None


def correspondance_openrouter(config=None, seul=None):
    """{identifiant du selecteur: slug OpenRouter} des modeles qui ont un slug."""
    config = config or _config_modeles()
    correspondance = {}
    for paliers in (config.get("modeles") or {}).values():
        for info in paliers.values():
            if not info.get("openrouter"):
                continue
            if seul is not None and bool(info.get("openrouter_seul")) != seul:
                continue
            correspondance[info["id"]] = info["openrouter"]
    return correspondance


def preferences_openrouter(config=None):
    """{identifiant du selecteur: preferences de fournisseur OpenRouter}."""
    config = config or _config_modeles()
    preferences = {}
    for paliers in (config.get("modeles") or {}).values():
        for info in paliers.values():
            if info.get("openrouter_fournisseur"):
                preferences[info["id"]] = info["openrouter_fournisseur"]
    return preferences


def slug_openrouter_route(modele_id, config=None):
    """Slug OpenRouter d'un modele de route de remplacement, None sinon (route d'origine)."""
    config = config or _config_modeles()
    if not cle_openrouter_disponible():
        return None
    for distributeur, paliers in (config.get("modeles") or {}).items():
        if not (config.get("fournisseurs", {}).get(distributeur) or {}).get("openrouter_actif"):
            continue
        for info in paliers.values():
            if info.get("id") == modele_id and info.get("openrouter") and not info.get("openrouter_seul"):
                return info["openrouter"]
    return None


def _client_openrouter_generique(modele_id, client_origine=None, seul=False):
    client_openrouter = creer_client_openrouter()
    if client_openrouter is None:
        return None
    try:
        from adaptateur_openrouter import ClientOpenRouter
    except ImportError:
        from core.adaptateur_openrouter import ClientOpenRouter
    config = _config_modeles()
    if seul:
        correspondance = correspondance_openrouter(config, seul=True)
    else:
        slug = slug_openrouter_route(modele_id, config)
        correspondance = {modele_id: slug} if slug else {}
        if not correspondance:
            return None
    return ClientOpenRouter(correspondance, client_openrouter, client_repli=None if seul else client_origine, preferences_fournisseur=preferences_openrouter(config))


def creer_client_openrouter_seul(modele_id):
    """Client pour un modele servi uniquement par OpenRouter. None si non concerne ou sans cle."""
    if not info_openrouter_seul(modele_id):
        return None
    return _client_openrouter_generique(modele_id, seul=True)


def envelopper_route_openrouter(modele_id, client_origine):
    """Route de remplacement avec repli sur le client d'origine. Rend l'origine tel quel si non concerne."""
    client = _client_openrouter_generique(modele_id, client_origine=client_origine, seul=False)
    return client if client is not None else client_origine


def cle_api_du_distributeur(distributeur):
    """
    Clé API d'un fournisseur : le nom de la variable se règle dans Supabase (colonne
    variable_cle_api de fournisseurs_llm), avec VARIABLES_CLE_PAR_DISTRIBUTEUR comme repli.
    None si la variable n'est pas définie sur le serveur.
    """
    fournisseur = _config_modeles()["fournisseurs"].get(distributeur) or {}
    variable = fournisseur.get("variable_cle_api") or VARIABLES_CLE_PAR_DISTRIBUTEUR.get(distributeur)
    return get_secret(variable) if variable else None


# Nom de la variable d'environnement qui contient la cle Baseten (29/10/2026,
# demande Bourama : posee par Bourama dans Render, jamais dans le code).
VARIABLE_CLE_BASETEN = "BASETEN_API_KEY"


def correspondance_baseten(config=None):
    """
    {identifiant direct DeepSeek: slug Baseten} pour les modeles qui en ont
    un (colonne modele_id_baseten de Supabase, sinon repli du code).
    """
    config = config or _config_modeles()
    correspondance = {}
    for info in (config.get("modeles") or {}).get("deepseek", {}).values():
        if info.get("baseten"):
            correspondance[info["id"]] = info["baseten"]
    return correspondance


def correspondance_vultr(config=None):
    """
    {identifiant direct DeepSeek: identifiant chez Vultr} pour les modeles qui en ont un (colonne
    modele_id_vultr de Supabase). Pas de valeur de repli dans le code : sans Supabase, rien
    ne passe par Vultr et DeepSeek repart par sa route habituelle.
    """
    config = config or _config_modeles()
    correspondance = {}
    for info in (config.get("modeles") or {}).get("deepseek", {}).values():
        if info.get("vultr"):
            correspondance[info["id"]] = info["vultr"]
    return correspondance


def creer_client_deepseek(modele_id):
    """
    Client DeepSeek avec l'interrupteur OpenRouter (18/12/2026) : si l'interrupteur OpenRouter de DeepSeek
    est ON et que le modele a son slug OpenRouter, OpenRouter passe d'abord, et repart sur la route
    d'origine (Vultr, Baseten ou direct, voir _creer_client_deepseek_origine) si OpenRouter refuse.
    Sinon rend la route d'origine telle quelle, comme avant.
    """
    origine = _creer_client_deepseek_origine(modele_id)
    return envelopper_route_openrouter(modele_id, origine)


def _creer_client_deepseek_origine(modele_id):
    """
    Client DeepSeek. Trois routes, de la plus prioritaire a la moins prioritaire :
    Vultr quand l'interrupteur est ON (colonne vultr_actif, cle VULTR_INFERENCE_API_KEY presente,
    identifiant Vultr connu pour ce modele, Vultr pas mis a l'ecart) ; sinon Baseten quand son
    interrupteur est ON (colonne baseten_actif, cle BASETEN_API_KEY, slug connu) ; sinon en
    direct. Chaque route qui refuse pour une raison de credit, quota ou cle repart sur la
    suivante sans erreur pour l'eleve. None si aucune route n'a sa cle (l'appelant retombe
    alors sur son repli habituel, comme avant).
    Les replis sont geres dans les adaptateurs eux-memes (core/adaptateur_vultr_deepseek.py,
    core/adaptateur_baseten.py).
    """
    try:
        from adaptateur_baseten import ClientBaseten
        from adaptateur_vultr_deepseek import ClientVultrDeepseek
    except ImportError:
        from core.adaptateur_baseten import ClientBaseten
        from core.adaptateur_vultr_deepseek import ClientVultrDeepseek
    config = _config_modeles()
    fournisseur = config["fournisseurs"].get("deepseek") or {}
    interrupteur = bool(fournisseur.get("baseten_actif"))
    cle_baseten = get_secret(VARIABLE_CLE_BASETEN) if interrupteur else None
    variable_directe = fournisseur.get("variable_cle_api") or VARIABLES_CLE_PAR_DISTRIBUTEUR.get("deepseek")
    cle_directe = get_secret(variable_directe) if variable_directe else None
    correspondance = correspondance_baseten(config)
    if cle_directe is None and (cle_baseten is None or modele_id not in correspondance):
        client_habituel = None
    else:
        client_habituel = ClientBaseten(correspondance, cle_baseten=cle_baseten, cle_directe=cle_directe)

    correspondance_chez_vultr = correspondance_vultr(config)
    cle_vultr = get_secret(VARIABLE_CLE_VULTR) if fournisseur.get("vultr_actif") else None
    if cle_vultr is None or modele_id not in correspondance_chez_vultr:
        return client_habituel
    return ClientVultrDeepseek(
        correspondance_chez_vultr, creer_client_vultr(cle_vultr), client_habituel=client_habituel
    )


def info_vultr_seul(modele_id, config=None):
    """
    Identifiant Vultr d'un modele servi UNIQUEMENT par Vultr (colonne vultr_seul de modeles_llm :
    Z.ai, Alibaba, NVIDIA et Muse Glimmer), None pour tout autre modele. Un tel modele est ouvert a
    tout le monde (le Bientot de son fournisseur ne s'applique pas) et ne depend que de la cle
    VULTR_INFERENCE_API_KEY.
    """
    config = config or _config_modeles()
    for par_groupe in (config.get("modeles") or {}).values():
        for info in par_groupe.values():
            if info.get("id") == modele_id and info.get("vultr_seul") and info.get("vultr"):
                return info["vultr"]
    return None


def cle_vultr_disponible():
    """True si la cle Vultr Serverless Inference est posee sur le serveur."""
    return bool(get_secret(VARIABLE_CLE_VULTR))


def correspondance_vultr_seul(distributeur=None, config=None):
    """{identifiant du selecteur: identifiant Vultr} des modeles "Vultr seul" (d'un fournisseur ou de tous)."""
    config = config or _config_modeles()
    correspondance = {}
    for nom, par_groupe in (config.get("modeles") or {}).items():
        if distributeur and nom != distributeur:
            continue
        for info in par_groupe.values():
            if info.get("vultr_seul") and info.get("vultr"):
                correspondance[info["id"]] = info["vultr"]
    return correspondance


def creer_client_vultr_generique(distributeur, modele_id):
    """
    Client pour un modele servi uniquement par Vultr (Z.ai, Alibaba, NVIDIA, Muse Glimmer) : meme
    appel que le SDK OpenAI, l'identifiant du selecteur est traduit en identifiant Vultr (resolu
    contre le vrai catalogue). Pas de route de repli : un refus de Vultr remonte comme erreur.
    None si le modele n'est pas "Vultr seul" ou si la cle Vultr est absente (l'appelant retombe
    alors sur son chemin habituel).
    """
    if not info_vultr_seul(modele_id):
        return None
    client_vultr = creer_client_vultr()
    if client_vultr is None:
        return None
    try:
        from adaptateur_vultr import ClientVultr
    except ImportError:
        from core.adaptateur_vultr import ClientVultr
    return ClientVultr(correspondance_vultr_seul(distributeur), client_vultr)


def info_baseten_seul(modele_id, config=None):
    """
    Slug Baseten d'un modele servi UNIQUEMENT par Baseten (colonne baseten_seul de
    modeles_llm : aujourd'hui Muse Spark Open), None pour tout autre modele. Un tel
    modele est ouvert a tout le monde (le Bientot de son fournisseur ne s'applique pas) et
    ne depend que de la cle BASETEN_API_KEY, pas de la cle du fournisseur.
    """
    config = config or _config_modeles()
    for par_groupe in (config.get("modeles") or {}).values():
        for info in par_groupe.values():
            if info.get("id") == modele_id and info.get("baseten_seul") and info.get("baseten"):
                return info["baseten"]
    return None


def cle_baseten_disponible():
    """True si la cle Baseten est posee sur le serveur."""
    return bool(get_secret(VARIABLE_CLE_BASETEN))


def creer_client_baseten_seul(modele_id):
    """
    Client pour un modele servi uniquement par Baseten : meme appel que le SDK OpenAI,
    l'identifiant du modele est traduit en slug Baseten. Pas de repli direct (Meta ne sert
    pas ce modele par son API) : un refus de Baseten remonte comme erreur. None si le
    modele n'est pas "Baseten seul" ou si la cle Baseten est absente (l'appelant retombe
    alors sur son chemin habituel).
    """
    slug = info_baseten_seul(modele_id)
    cle = get_secret(VARIABLE_CLE_BASETEN)
    if not slug or not cle:
        return None
    try:
        from adaptateur_baseten import ClientBaseten
    except ImportError:
        from core.adaptateur_baseten import ClientBaseten
    return ClientBaseten({modele_id: slug}, cle_baseten=cle, cle_directe=None)


def _distributeur_disponible(distributeur, config=None):
    """
    Regle de cle API lue dans Supabase (table fournisseurs_llm) : si
    cle_api_requise vaut true, le fournisseur disparait quand sa cle est
    absente du serveur ; si elle vaut false, il reste visible sans verifier
    la cle.
    """
    config = config or _config_modeles()
    fournisseur = config["fournisseurs"].get(distributeur)
    if not fournisseur:
        return False
    if not fournisseur["cle_api_requise"]:
        return True
    variable = fournisseur["variable_cle_api"]
    return bool(variable and get_secret(variable))


# Valeur de repli (14/10/2026, demande de Bourama : DeepSeek est utilisable, les autres
# s'affichent grisés dans le sélecteur de modèle du chat mais ne se choisissent pas
# encore). Depuis le 15/10/2026 le statut réservé aux abonnés se règle dans Supabase, colonne
# reserve_abonnement de la table fournisseurs_llm (renommée le 07/12/2026, avant : bientot). Cette liste ne
# sert plus que si Supabase ne répond pas ou si les tables sont vides.
# Z.ai, Alibaba et NVIDIA (04/11/2026, demande de Bourama) ne sont volontairement PAS ici : jamais réservés.
DISTRIBUTEURS_RESERVE_ABONNEMENT = ["claude", "gpt", "gemini", "grok", "meta"]

# Aucun texte affiché ne vit dans le code (ordre de Bourama du 07/12/2026) : l'info-bulle du verrou
# (clé reserve_abonnement), le badge (badge_groupe_<n>) et les noms des niveaux d'effort (effort_<niveau>)
# viennent tous de la table textes_modeles_llm de Supabase, en français et en anglais. Si Supabase ne répond
# pas, ces textes sont simplement vides : le verrou s'affiche sans info-bulle, rien ne casse.

# Configuration des modèles (demande de Bourama du 15/10/2026 : tout doit se régler
# depuis Supabase, sans toucher au code). Trois tables : fournisseurs_llm (ordre de la
# hiérarchie, statut Bientôt, règle de clé API), modeles_llm (un modèle par ligne) et
# textes_modeles_llm (mot Bientôt par langue). Les constantes ci-dessus restent comme
# valeurs de repli. Un changement dans Supabase est vu en une minute environ.
DUREE_CACHE_CONFIG_MODELES_SECONDES = 60

_cache_config_modeles = {"valeur": None, "expire_a": 0}
# Verrou du rafraichissement (01/12/2026) : quand le cache expire, un seul appel relit Supabase, les
# autres attendent son resultat au lieu de refaire la meme serie de lectures chacun de leur cote.
_verrou_config_modeles = threading.Lock()
# Rafraichissement en arriere-plan (01/12/2026, ordre de Bourama : la reponse du chat n'attend jamais ce
# dont elle n'a pas besoin, voir CLAUDE.md). Une fois la configuration connue, un cache expire ne fait plus
# attendre personne : l'ancienne valeur est servie tout de suite et UNE relecture part de son cote.
_verrou_rafraichissement_config_modeles = threading.Lock()
_supabase_config_modeles = None


def _client_supabase_config_modeles():
    global _supabase_config_modeles
    if _supabase_config_modeles is None:
        from supabase import create_client, ClientOptions
        try:
            from core.client_http_supabase import nouveau_client_http_supabase
        except ImportError:
            from client_http_supabase import nouveau_client_http_supabase
        _supabase_config_modeles = create_client(
            get_secret("SUPABASE_URL"),
            get_secret("SUPABASE_SECRET"),
            options=ClientOptions(httpx_client=nouveau_client_http_supabase()),
        )
    return _supabase_config_modeles


def _abonnements_de_repli():
    """Abonnements du repli : {cle: {"ordre": n, "groupe_max": g}}, du plus bas au plus haut."""
    return {cle: {"ordre": rang, "groupe_max": groupe} for rang, (cle, groupe) in enumerate(ABONNEMENTS_REPLI, start=1)}


def _config_modeles_de_repli():
    fournisseurs = {}
    for distributeur in ORDRE_DISTRIBUTEURS:
        fournisseurs[distributeur] = {
            "reserve_abonnement": distributeur in DISTRIBUTEURS_RESERVE_ABONNEMENT,
            "cle_api_requise": True,
            "variable_cle_api": VARIABLES_CLE_PAR_DISTRIBUTEUR.get(distributeur),
            # None : core/identite_modele.py prend alors son nom de repli.
            "nom_affiche": None,
            # Interrupteur Baseten (29/10/2026, demande Bourama) : OFF par
            # defaut, le direct reste la route tant que Bourama ne l'allume pas.
            "baseten_actif": False,
            # Interrupteur Vultr (04/11/2026, demande Bourama) : OFF par defaut, le direct
            # (ou Baseten) reste la route tant que Bourama ne l'allume pas.
            "vultr_actif": False,
        }
    return {
        "distributeurs": list(ORDRE_DISTRIBUTEURS),
        "fournisseurs": fournisseurs,
        "groupes": list(ORDRE_GROUPES),
        "abonnements": _abonnements_de_repli(),
        "modeles": {
            distributeur: {groupe: {**info, "groupe": groupe} for groupe, info in par_groupe.items()}
            for distributeur, par_groupe in HIERARCHIE_MODELES.items()
        },
        "textes": {},
        "acces_anticipe": {},
        "deblocages_modeles": {"tous": set(), "emails": {}},
    }


def _normaliser_email(email):
    """Adresse comparée sans majuscules ni espaces ; None si vide ou absente."""
    if not isinstance(email, str):
        return None
    email = email.strip().lower()
    return email or None


def _lire_acces_anticipe(client):
    """
    Accès anticipé par fournisseur (29/10/2026, demande de Bourama) : table
    acces_anticipe_modeles (distributeur, email). Une adresse listée voit et peut
    utiliser un fournisseur encore marqué Bientôt pour tout le monde. Si la table
    n'existe pas encore ou ne répond pas, personne n'a d'accès anticipé : le
    comportement reste celui d'avant et le reste de la configuration n'est pas touché.
    """
    try:
        lignes = client.table("acces_anticipe_modeles").select("distributeur, email").execute().data or []
    except Exception as e:
        logging.warning(f"Lecture de acces_anticipe_modeles impossible, aucun accès anticipé : {e}")
        return {}
    acces = {}
    for ligne in lignes:
        email = _normaliser_email(ligne.get("email"))
        if email and ligne.get("distributeur"):
            acces.setdefault(ligne["distributeur"], set()).add(email)
    return acces


def _a_acces_anticipe(config, distributeur, email):
    email = _normaliser_email(email)
    return bool(email) and email in config.get("acces_anticipe", {}).get(distributeur, set())


def _lire_deblocages_modeles(client):
    """
    Modeles debloques a la main (26/11/2026, demande de Bourama) : table deblocages_modeles. Un modele
    debloque pour tout le monde (email vide) ou pour une adresse devient choisissable malgre le palier et
    le Bientot (la cle API reste exigee, voir modeles_disponibles_pour_agent). Seuls les deblocages actifs
    (non revoques, non expires) comptent. Si la table n'existe pas encore ou ne repond pas, rien n'est
    debloque : le comportement reste celui d'avant et le reste de la configuration n'est pas touche.
    Forme : {"tous": {modele_id}, "emails": {email: {modele_id}}}.
    """
    vide = {"tous": set(), "emails": {}}
    try:
        lignes = (
            client.table("deblocages_modeles")
            .select("modele_id, email, expire_le")
            .is_("revoque_le", "null")
            .execute()
            .data
            or []
        )
    except Exception as e:
        logging.warning(f"Lecture de deblocages_modeles impossible, aucun modele debloque a la main : {e}")
        return vide
    maintenant = datetime.now(timezone.utc)
    debloques = {"tous": set(), "emails": {}}
    for ligne in lignes:
        modele_id = ligne.get("modele_id")
        if not modele_id:
            continue
        fin = ligne.get("expire_le")
        if fin:
            try:
                fin_date = datetime.fromisoformat(str(fin).replace("Z", "+00:00"))
                if fin_date.tzinfo is None:
                    fin_date = fin_date.replace(tzinfo=timezone.utc)
                if fin_date <= maintenant:
                    continue
            except ValueError:
                continue
        email = _normaliser_email(ligne.get("email"))
        if ligne.get("email") is None:
            debloques["tous"].add(modele_id)
        elif email:
            debloques["emails"].setdefault(email, set()).add(modele_id)
    return debloques


def _modeles_debloques_a_la_main(config, email):
    """Ids des modeles debloques a la main pour cette personne : ceux de tout le monde et ceux de son adresse."""
    debloques = config.get("deblocages_modeles") or {}
    ids = set(debloques.get("tous", set()))
    adresse = _normaliser_email(email)
    if adresse:
        ids |= debloques.get("emails", {}).get(adresse, set())
    return ids


def ids_des_modeles():
    """Ids (modele_id) de tous les modeles de la configuration, pour valider un deblocage de modele."""
    return {
        info["id"]
        for par_groupe in _config_modeles()["modeles"].values()
        for info in par_groupe.values()
    }


def _groupe_en_entier(valeur):
    """Groupe d'un modele en entier, ou None s'il est absent ou illisible (migration pas encore appliquee)."""
    if not valeur:
        return None
    try:
        return int(valeur)
    except (TypeError, ValueError):
        logging.warning(f"Groupe de modele illisible dans modeles_llm, ignore : {valeur!r}")
        return None


def _preferences_fournisseur_openrouter(valeur):
    if isinstance(valeur, str):
        try:
            valeur = json.loads(valeur)
        except ValueError:
            return {}
    return valeur if isinstance(valeur, dict) else {}


def _specialites_en_liste(valeur):
    """Specialites d'un modele (colonne specialites de modeles_llm, 07/12/2026) en liste d'identifiants texte ;
    liste vide si la colonne est absente (migration pas encore appliquee), vide ou illisible."""
    if not isinstance(valeur, (list, tuple)):
        return []
    return [identifiant.strip() for identifiant in valeur if isinstance(identifiant, str) and identifiant.strip()]


def _lire_abonnements(client):
    """
    Abonnements de la table abonnements, du plus bas au plus haut : {cle: {"ordre": n, "groupe_max": g}}.
    groupe_max est le groupe le plus puissant que l'abonnement ouvre (1 Elite ... 5 Basique). Table absente,
    vide ou illisible : le repli du code, sans jamais casser la lecture de la configuration des modeles.
    """
    try:
        lignes = client.table("abonnements").select("*").order("ordre").execute().data or []
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (lecture des abonnements, repli du code utilise) : {e}")
        return _abonnements_de_repli()
    abonnements = {}
    for ligne in lignes:
        groupe_max = _groupe_en_entier(ligne.get("groupe_max"))
        if not ligne.get("cle") or not groupe_max or not ligne.get("actif", True):
            continue
        abonnements[ligne["cle"]] = {"ordre": ligne.get("ordre"), "groupe_max": groupe_max}
    return abonnements or _abonnements_de_repli()


def _rangs_en_dict(valeur):
    """Rang du modele dans chaque specialite (colonne rangs_specialites, 1 = le plus fort) ; vide si absent ou illisible."""
    if not isinstance(valeur, dict):
        return {}
    return {cle: rang for cle, rang in valeur.items() if isinstance(rang, int)}


def _lire_config_modeles_supabase():
    """
    Lit les trois tables de configuration. Renvoie None si Supabase n'est pas
    configuré sur ce serveur ou si les tables sont vides (le repli prend alors le
    relais) ; laisse remonter l'exception si la lecture échoue.
    """
    if not (get_secret("SUPABASE_URL") and get_secret("SUPABASE_SECRET")):
        return None
    client = _client_supabase_config_modeles()
    # Une seule lecture par table (01/12/2026). Avant, la configuration se lisait en 13 requetes l'une
    # apres l'autre (environ 200 ms chacune, soit presque 3 secondes a chaque rafraichissement du
    # cache), parce que chaque colonne ajoutee par une migration avait sa propre lecture. Avec select("*"),
    # une colonne que la migration n'a pas encore creee manque simplement dans la ligne : on la lit avec
    # .get(), donc rien ne casse (interrupteurs eteints, route directe), comme avant.
    lignes_fournisseurs = client.table("fournisseurs_llm").select("*").order("ordre").execute().data or []
    lignes_modeles = client.table("modeles_llm").select("*").execute().data or []
    lignes_textes = client.table("textes_modeles_llm").select("cle, langue, texte").execute().data or []
    if not lignes_fournisseurs or not lignes_modeles:
        logging.warning("Tables fournisseurs_llm ou modeles_llm vides : valeurs de repli du code utilisees.")
        return None

    fournisseurs = {}
    for ligne in lignes_fournisseurs:
        fournisseurs[ligne["distributeur"]] = {
            "reserve_abonnement": bool(ligne.get("reserve_abonnement", ligne.get("bientot"))),
            "cle_api_requise": bool(ligne.get("cle_api_requise", True)),
            "variable_cle_api": ligne.get("variable_cle_api"),
            "nom_affiche": ligne.get("nom_affiche"),
            # Interrupteurs Baseten (29/10/2026) et Vultr (04/11/2026) : eteints si la colonne est absente.
            "baseten_actif": bool(ligne.get("baseten_actif")),
            "vultr_actif": bool(ligne.get("vultr_actif")),
            "openrouter_actif": bool(ligne.get("openrouter_actif")),
        }
    modeles = {}
    groupes_presents = set()
    for ligne in lignes_modeles:
        if not ligne.get("actif", True) or ligne["distributeur"] not in fournisseurs:
            continue
        # Groupe de chaque modele, de 1 a 5 (17/11/2026, demande de Bourama) : 1 Elite (badge Max), 2 Puissant,
        # 3 Avance, 4 Standard, 5 Basique. C'est la seule classification d'un modele (16/12/2026) : un modele
        # sans groupe ne peut pas etre range, il est ignore et signale dans les journaux.
        groupe = _groupe_en_entier(ligne.get("groupe"))
        if not groupe:
            logging.error(f"Modele sans groupe ignore : {ligne.get('modele_id')} ({ligne['distributeur']})")
            continue
        entree_modele = {
            "id": ligne["modele_id"],
            "label": ligne["label"],
        }
        # Slug Baseten (29/10/2026) et identifiant Vultr (04/11/2026) : absents si la colonne manque.
        slug_baseten = ligne.get("modele_id_baseten")
        if slug_baseten:
            entree_modele["baseten"] = slug_baseten
        identifiant_vultr = ligne.get("modele_id_vultr")
        if identifiant_vultr:
            entree_modele["vultr"] = identifiant_vultr
        # Modeles servis UNIQUEMENT par Baseten (30/10/2026, Muse Spark Open) ou par Vultr (04/11/2026).
        if ligne.get("baseten_seul") and slug_baseten:
            entree_modele["baseten_seul"] = True
        if ligne.get("vultr_seul") and identifiant_vultr:
            entree_modele["vultr_seul"] = True
        slug_openrouter = ligne.get("modele_id_openrouter")
        if slug_openrouter:
            entree_modele["openrouter"] = slug_openrouter
        if ligne.get("openrouter_seul") and slug_openrouter:
            entree_modele["openrouter_seul"] = True
        preferences_or = _preferences_fournisseur_openrouter(ligne.get("openrouter_fournisseur"))
        if preferences_or:
            entree_modele["openrouter_fournisseur"] = preferences_or
        # Modeles Bientot un par un (04/11/2026, demande de Bourama) : DeepSeek Pro et Muse Spark Open
        # restent Bientot meme si leur fournisseur est ouvert.
        if ligne.get("reserve_abonnement", ligne.get("bientot")):
            entree_modele["reserve_abonnement"] = True
        entree_modele["groupe"] = groupe
        # Abonnement minimum d'un modele (17/12/2026, demande de Bourama) : en plus de son groupe, un modele peut
        # exiger un abonnement precis (Claude Fable 5.2 : ultra). Colonne absente ou vide : le groupe seul decide.
        abonnement_min = ligne.get("abonnement_min")
        if abonnement_min:
            entree_modele["abonnement_min"] = str(abonnement_min)
        # Specialites du modele (07/12/2026, demande de Bourama) : plusieurs possibles, vides tant que le
        # classement n'est pas fait. Elles alimentent les onglets du panneau des modeles (filtres_modeles).
        specialites = _specialites_en_liste(ligne.get("specialites"))
        if specialites:
            entree_modele["specialites"] = specialites
        # Capacites verifiees (14/12/2026, demande de Bourama) : voit_images, voit_videos, entend_audio,
        # appelle_outils. Une colonne absente ou vide (NULL) veut dire pas encore verifie, jamais supposee.
        capacites = {
            nom: bool(ligne[nom])
            for nom in ("voit_images", "voit_videos", "entend_audio", "appelle_outils")
            if ligne.get(nom) is not None
        }
        if capacites:
            entree_modele["capacites"] = capacites
        rangs = _rangs_en_dict(ligne.get("rangs_specialites"))
        if rangs:
            entree_modele["rangs_specialites"] = rangs
        modeles.setdefault(ligne["distributeur"], {})[groupe] = entree_modele
        groupes_presents.add(groupe)
    textes = {}
    for ligne in lignes_textes:
        textes.setdefault(ligne["cle"], {})[ligne["langue"]] = ligne["texte"]
    return {
        "distributeurs": [ligne["distributeur"] for ligne in lignes_fournisseurs],
        "fournisseurs": fournisseurs,
        # Du plus leger (5) au plus puissant (1).
        "groupes": sorted(groupes_presents, reverse=True),
        "abonnements": _lire_abonnements(client),
        "modeles": modeles,
        "textes": textes,
        "acces_anticipe": _lire_acces_anticipe(client),
        "deblocages_modeles": _lire_deblocages_modeles(client),
    }


def _lire_et_garder_config_modeles():
    """Relit la configuration (Supabase, sinon derniere connue, sinon repli) et la garde en cache."""
    try:
        config = _lire_config_modeles_supabase() or _config_modeles_de_repli()
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (lecture configuration des modèles) : {e}")
        config = _cache_config_modeles["valeur"] or _config_modeles_de_repli()
    _cache_config_modeles["valeur"] = config
    _cache_config_modeles["expire_a"] = time.time() + DUREE_CACHE_CONFIG_MODELES_SECONDES
    return config


def _rafraichir_config_modeles_en_arriere_plan():
    """Lance UNE relecture dans un fil a part ; sans effet si une relecture est deja en cours."""
    if not _verrou_rafraichissement_config_modeles.acquire(blocking=False):
        return

    def _tache():
        try:
            _lire_et_garder_config_modeles()
        finally:
            _verrou_rafraichissement_config_modeles.release()

    try:
        threading.Thread(target=_tache, daemon=True, name="rafraichissement-config-modeles").start()
    except Exception as e:
        _verrou_rafraichissement_config_modeles.release()
        logging.error(f"ERREUR (lancement du rafraichissement de la configuration des modèles) : {e}")


def _config_modeles():
    """
    Configuration des modèles en vigueur : Supabase (cache d'une minute), sinon la
    dernière configuration connue si la lecture échoue, sinon les valeurs de repli.

    Une fois la configuration connue, ce appel ne bloque jamais : quand le cache a expiré, l'ancienne
    valeur est rendue tout de suite et la relecture se fait en arriere-plan. Seul le tout premier appel
    (ou celui qui suit reinitialiser_cache_config_modeles) attend la lecture, faute de valeur a rendre.
    """
    valeur = _cache_config_modeles["valeur"]
    if valeur is not None:
        if _cache_config_modeles["expire_a"] <= time.time():
            _rafraichir_config_modeles_en_arriere_plan()
        return valeur
    with _verrou_config_modeles:
        # Un autre appel a pu lire la configuration pendant qu'on attendait le verrou : on reprend
        # alors son resultat, sans relire Supabase une seconde fois.
        valeur = _cache_config_modeles["valeur"]
        if valeur is not None:
            return valeur
        return _lire_et_garder_config_modeles()


def _cles_abonnements_ordonnees(config):
    """Cles des abonnements du plus bas au plus haut, selon la colonne ordre (a egalite, l'ordre de lecture)."""
    abonnements = config["abonnements"]
    return sorted(abonnements, key=lambda cle: (abonnements[cle].get("ordre") is None, abonnements[cle].get("ordre") or 0))


def _abonnement_atteint(config, palier, requis):
    """Vrai si l'abonnement `palier` est au moins aussi haut que `requis` (une cle de la table abonnements).
    Sans abonnement requis, rien ne bloque. Un abonnement requis inconnu ou inactif bloque : on ne donne jamais
    plus que ce qu'on sait."""
    if not requis:
        return True
    cles = _cles_abonnements_ordonnees(config)
    if requis not in cles or palier not in cles:
        return False
    return cles.index(palier) >= cles.index(requis)


def ordre_des_paliers():
    """Cles des abonnements (le palier d'une personne : free, pro, max, ultra) dans l'ordre croissant, du moins
    fort au plus fort, telles que la table abonnements de Supabase les donne. Sert a valider un deblocage
    de palier (core/deblocage_paliers.py)."""
    return _cles_abonnements_ordonnees(_config_modeles())


def reinitialiser_cache_config_modeles():
    """Force la relecture immédiate de la configuration (utile aux tests)."""
    _cache_config_modeles["valeur"] = None
    _cache_config_modeles["expire_a"] = 0


def libelles_reserve_abonnement():
    """Mot affiché sur les modèles Bientôt, par langue (table textes_modeles_llm)."""
    return dict(_config_modeles()["textes"].get("reserve_abonnement") or {})


def libelles_palier(palier):
    """Nom d'un palier d'abonnement, par langue (textes palier_nom_<palier> de textes_modeles_llm).
    Sans palier (None), c'est le plus bas, celui de quelqu'un qui n'a rien débloqué (Free).
    Dictionnaire vide si le texte n'existe pas encore dans Supabase."""
    paliers = ordre_des_paliers()
    if palier is None:
        palier = paliers[0] if paliers else None
    if palier is None:
        return {}
    return dict(_config_modeles()["textes"].get(f"palier_nom_{palier}") or {})


def libelles_efforts(efforts):
    """Nom de chaque niveau d'effort de reflexion, par langue (textes effort_<niveau> de textes_modeles_llm).
    Seuls les niveaux du modele sont renvoyes ; un niveau sans texte dans Supabase est simplement absent."""
    textes = _config_modeles()["textes"]
    resultat = {}
    for niveau in efforts or []:
        libelles = textes.get(f"effort_{niveau}")
        if libelles:
            resultat[niveau] = dict(libelles)
    return resultat


def libelles_badge(groupe):
    """Badge affiche a la place du verrou d'un modele de ce groupe, par langue (textes badge_groupe_<n>) ; vide sans badge."""
    if not groupe:
        return {}
    return dict(_config_modeles()["textes"].get(f"badge_groupe_{groupe}") or {})


def libelles_badge_modele(groupe, abonnement_min=None):
    """Badge d'un modele (17/12/2026) : celui de l'abonnement qu'il exige (textes badge_abonnement_<cle>, par exemple
    Ultra pour Claude Fable 5.2), sinon celui de son groupe (libelles_badge, Max pour les modeles Elite)."""
    if abonnement_min:
        texte = _config_modeles()["textes"].get(f"badge_abonnement_{abonnement_min}")
        if texte:
            return dict(texte)
    return libelles_badge(groupe)


def _premier_texte_par_langue(libelles):
    """Texte d'un ensemble de libelles par langue : le francais, sinon l'anglais, sinon le premier ; vide sans texte."""
    if not libelles:
        return ""
    return libelles.get("fr") or libelles.get("en") or next(iter(libelles.values()), "") or ""


def filtres_modeles():
    """
    Catalogue des filtres du panneau des modeles (07/12/2026, demande de Bourama), lu dans textes_modeles_llm
    (donc modifiable dans Supabase, sans toucher au code, avec le cache d'une minute de _config_modeles) :
    - specialites : onglets de la premiere ligne, dans l'ordre de la cle specialites_ordre (identifiants
      separes par une barre verticale), chacun avec son nom par langue (cle specialite_<id>). Un identifiant
      sans nom n'est pas montre.
    - puissances : onglets de la deuxieme ligne, un par groupe present chez les modeles et qui a un nom
      (cle puissance_groupe_<n>), du plus puissant (groupe 1) au plus leger. Le meme nom s'affiche a droite de
      chaque modele de ce groupe.
    - textes : les mots des onglets (Tous, Disponible, message sans resultat, noms accessibles), par langue.
    Sans aucun texte dans Supabase, les deux listes sont vides et le frontend n'affiche aucun filtre.
    Lecture du cache seulement : ne fait jamais attendre un message du chat.
    """
    config = _config_modeles()
    textes = config["textes"]
    ordre = [i.strip() for i in _premier_texte_par_langue(textes.get("specialites_ordre")).split("|") if i.strip()]
    specialites = []
    for identifiant in ordre:
        libelles = textes.get(f"specialite_{identifiant}")
        if libelles:
            specialites.append({"id": identifiant, "libelles": dict(libelles)})
    groupes = sorted({
        info["groupe"]
        for par_groupe in config["modeles"].values()
        for info in par_groupe.values()
        if info.get("groupe")
    })
    puissances = []
    for groupe in groupes:
        libelles = textes.get(f"puissance_groupe_{groupe}")
        if libelles:
            puissances.append({"groupe": groupe, "libelles": dict(libelles)})
    mots = {}
    for cle in ("tous", "aucun_resultat", "aria_specialites", "aria_puissances", "aria_fournisseurs", "bouton"):
        libelles = textes.get(f"filtre_{cle}")
        if libelles:
            mots[cle] = dict(libelles)
    return {"specialites": specialites, "puissances": puissances, "textes": mots}


def efforts_pour_modele(modele_id, distributeur):
    try:
        from efforts_modeles import efforts_pour_modele as _efforts
    except ImportError:
        from core.efforts_modeles import efforts_pour_modele as _efforts
    return _efforts(modele_id, distributeur)


def effort_defaut(efforts):
    try:
        from efforts_modeles import effort_defaut as _defaut
    except ImportError:
        from core.efforts_modeles import effort_defaut as _defaut
    return _defaut(efforts)


def effort_a_envoyer(modele_id, effort, distributeur=None):
    """
    Effort a envoyer a l'API pour ce modele (22/11/2026) : celui demande s'il existe pour ce modele,
    sinon son niveau par defaut, sinon None (modele sans reglage, rien n'est envoye). Meme regle que
    la boucle d'agent (core/boucle_agent.py:_effort_reflexion), pour que le chemin texte seul
    ci-dessous ne laisse jamais tomber l'effort choisi.
    """
    try:
        from efforts_modeles import effort_valide_pour_modele as _valide
    except ImportError:
        from core.efforts_modeles import effort_valide_pour_modele as _valide
    return _valide(modele_id, effort, distributeur)


def modeles_disponibles_pour_agent(distributeur_debloque, palier_debloque, email=None):
    """
    Calcule la liste des modeles reellement choisissables pour un agent,
    a partir de son distributeur/palier debloques (colonnes `agents`,
    voir api/agents.py). Renvoie [] si distributeur_debloque est None/
    "aucun" : dans ce cas le frontend n'affiche AUCUN selecteur, l'agent
    tourne sur la cascade Groq habituelle comme avant cette feature.

    Chaque element : {"modele_id", "label", "distributeur", "nom_distributeur", "groupe", ...}.
    nom_distributeur est le nom du fournisseur affiche dans le selecteur (colonne nom_affiche de
    fournisseurs_llm, 15/11/2026, demande de Bourama) : None quand Supabase ne le donne pas, le
    frontend garde alors son nom de repli.
    Cumulatif sur les deux axes (voir docstring du module) ET filtre par
    la regle de cle API (cle absente et cle_api_requise vrai : fournisseur
    invisible). Les fournisseurs marques Bientôt dans Supabase sont toujours
    exclus, cle API presente ou non, sauf pour une adresse e-mail listee dans la table
    acces_anticipe_modeles pour ce fournisseur (la cle API reste exigee). Tout vient de la configuration Supabase
    (voir _config_modeles), avec le code comme valeur de repli.

    Modeles debloques a la main (26/11/2026, demande de Bourama, table deblocages_modeles) : un modele
    debloque pour tout le monde ou pour l'adresse de la personne est choisissable malgre le palier et le
    Bientot (modele ou fournisseur). La cle API reste exigee, et le fournisseur doit etre parmi ceux que
    distributeur_debloque ouvre : rien d'autre n'est contourne.
    """
    if not distributeur_debloque or distributeur_debloque == "aucun":
        return []
    config = _config_modeles()
    ordre_distributeurs = config["distributeurs"]
    ordre_groupes = config["groupes"]
    abonnements = config["abonnements"]
    if distributeur_debloque not in ordre_distributeurs:
        logging.error(f"distributeur_debloque inconnu : {distributeur_debloque}")
        return []
    if not ordre_groupes or not abonnements:
        return []
    # palier_debloque est l'abonnement de la personne (free, pro, max, ultra). Un abonnement inconnu ou absent
    # donne le plus bas : on ne donne jamais plus que ce qu'on sait.
    if palier_debloque not in abonnements:
        palier_debloque = _cles_abonnements_ordonnees(config)[0]
    groupe_max = abonnements[palier_debloque]["groupe_max"]

    # Hierarchie cumulative descendante : le premier de la liste debloque tout
    # ce qui le suit, donc la tranche va de l'index du distributeur debloque
    # jusqu'a la fin de la liste.
    distributeurs_autorises = ordre_distributeurs[ordre_distributeurs.index(distributeur_debloque):]
    # Cumulatif : l'abonnement ouvre son groupe le plus puissant et tous les groupes plus legers
    # (un groupe plus leger a un numero plus grand).
    groupes_autorises = [g for g in ordre_groupes if g >= groupe_max]

    resultats = []
    ids_deja_vus = set()
    modeles_a_la_main = _modeles_debloques_a_la_main(config, email)
    for distributeur in distributeurs_autorises:
        # Fournisseur utilisable : pas Bientot (sauf acces anticipe) et cle API presente.
        fournisseur_ouvert = not (
            config["fournisseurs"][distributeur]["reserve_abonnement"] and not _a_acces_anticipe(config, distributeur, email)
        ) and _distributeur_disponible(distributeur, config)
        # Un modele debloque a la main passe aussi un fournisseur Bientot, mais pas une cle API absente.
        cle_disponible = _distributeur_disponible(distributeur, config)
        modeles_du_distributeur = []
        # Groupes plus puissants que ceux de l'abonnement de la personne : on ne les parcourt que si un
        # modele est debloque a la main, et seul ce modele y est retenu (voir debloque_a_la_main plus bas).
        groupes_de_base = set(groupes_autorises)
        groupes_du_distributeur = list(groupes_autorises)
        if modeles_a_la_main:
            groupes_du_distributeur += [g for g in ordre_groupes if g not in groupes_de_base]
        for groupe in groupes_du_distributeur:
            info = config["modeles"].get(distributeur, {}).get(groupe)
            if not info:
                continue
            debloque_a_la_main = info["id"] in modeles_a_la_main
            # Groupe plus puissant que l'abonnement de la personne : seul un deblocage a la main l'ouvre.
            if groupe not in groupes_de_base and not debloque_a_la_main:
                continue
            # Abonnement minimum du modele (17/12/2026) : un abonnement plus bas ne l'ouvre pas, meme si son groupe
            # est ouvert. Seul un deblocage a la main le contourne. Il reste visible grise avec le verrou
            # (_modeles_verrouilles_par_palier) et le serveur le refuse (modele_id_est_autorise).
            if not debloque_a_la_main and not _abonnement_atteint(config, palier_debloque, info.get("abonnement_min")):
                continue
            # Modele Bientot un par un (04/11/2026) : ferme a tout le monde, sauf aux adresses de
            # la table acces_anticipe_modeles pour ce fournisseur (ceux qui voient tout) et aux
            # modeles debloques a la main.
            if info.get("reserve_abonnement") and not _a_acces_anticipe(config, distributeur, email) and not debloque_a_la_main:
                continue
            if info.get("baseten_seul"):
                # Modele servi seulement par Baseten (Muse Spark Open, 30/10/2026) : ouvert a
                # tout le monde malgre le Bientot de Meta, mais seulement si la cle Baseten existe.
                if not cle_baseten_disponible():
                    continue
            elif info.get("vultr_seul"):
                # Modele servi seulement par Vultr (Z.ai, Alibaba, NVIDIA, Muse Glimmer, 04/11/2026) :
                # ouvert a tout le monde malgre un Bientot eventuel, mais seulement si la cle Vultr existe.
                if not cle_vultr_disponible():
                    continue
            elif info.get("openrouter_seul"):
                if not cle_openrouter_disponible():
                    continue
            elif not (fournisseur_ouvert or (debloque_a_la_main and cle_disponible)):
                continue
            # Dedoublonnage par modele_id (cas DeepSeek, ou deux groupes
            # partagent le meme modele) : sans cela le meme modele apparaitrait
            # deux fois d'affilee dans la liste.
            if info["id"] in ids_deja_vus:
                continue
            ids_deja_vus.add(info["id"])
            # Efforts de réflexion possibles pour ce modèle (20/10/2026, voir
            # core/efforts_modeles.py) : le frontend n'affiche que ceux-là, et aucun réglage
            # d'effort si la liste est vide.
            efforts = efforts_pour_modele(info["id"], distributeur)
            modeles_du_distributeur.append({
                "modele_id": info["id"],
                "label": info["label"],
                "distributeur": distributeur,
                "nom_distributeur": config["fournisseurs"][distributeur].get("nom_affiche"),
                "groupe": groupe,
                "libelles_badge": libelles_badge_modele(groupe, info.get("abonnement_min")),
                "specialites": list(info.get("specialites") or []),
                "rangs_specialites": dict(info.get("rangs_specialites") or {}),
                "efforts": efforts,
                "libelles_efforts": libelles_efforts(efforts),
                # Titre de la ligne d'efforts du panneau (texte effort_titre), par langue.
                "libelle_effort_titre": dict(_config_modeles()["textes"].get("effort_titre") or {}),
                "effort_defaut": effort_defaut(efforts),
            })
        # Dans chaque fournisseur, du plus puissant au moins puissant (21/10/2026, demande
        # Bourama). Le déblocage reste cumulatif du plus faible au plus fort ci-dessus : seul
        # l'ordre d'affichage est inversé, après le dédoublonnage.
        resultats.extend(reversed(modeles_du_distributeur))
    return resultats


def modeles_reserve_abonnement_pour_agent(distributeur_debloque, palier_debloque, email=None, avec_verrous_palier=False):
    """
    Modèles affichés grisés avec un verrou (plus de mot "Bientôt" depuis le 17/11/2026) : tous les niveaux de
    chaque fournisseur marqué Bientôt dans Supabase (table fournisseurs_llm),
    dans l'ordre de la hiérarchie puis des niveaux. Même forme d'élément que
    modeles_disponibles_pour_agent, plus la clé libelles_reserve_abonnement (le mot
    Bientôt par langue, réglé dans la table textes_modeles_llm).

    Vide quand l'agent n'a aucun modèle choisissable : le frontend n'affiche
    alors aucun sélecteur, comme avant. Un modèle déjà choisissable est exclu,
    pour qu'il ne figure jamais deux fois dans la liste.

    Ces modèles ne sont JAMAIS acceptés par modele_id_est_autorise (qui ne lit
    que modeles_disponibles_pour_agent) : le frontend ne peut pas les imposer.

    avec_verrous_palier (25/11/2026, demande de Bourama) : tout le monde voit tous les modèles, et ceux
    que l'abonnement de la personne n'ouvre pas sont grisés avec le verrou, comme les modèles Bientôt. Ils
    ont la même forme et sont ajoutés à la liste. Faux par défaut : seuls les appels qui passent le palier
    de la PERSONNE (api/agents.py, obtenir_agent_public) le demandent.
    """
    disponibles = modeles_disponibles_pour_agent(distributeur_debloque, palier_debloque, email)
    if not disponibles:
        return []

    config = _config_modeles()
    libelles = libelles_reserve_abonnement()
    ids_a_exclure = {m["modele_id"] for m in disponibles}
    resultats = []
    for distributeur in config["distributeurs"]:
        fournisseur_reserve_abonnement = config["fournisseurs"][distributeur]["reserve_abonnement"]
        modeles_du_distributeur = []
        for groupe in config["groupes"]:
            info = config["modeles"].get(distributeur, {}).get(groupe)
            if not info or info["id"] in ids_a_exclure:
                continue
            # Bientot : un modele marque Bientot lui-meme (04/11/2026), ou tout modele d'un
            # fournisseur Bientot sauf ceux servis seulement par Baseten ou Vultr (ouverts a tous).
            if not (info.get("reserve_abonnement") or (fournisseur_reserve_abonnement and not info.get("baseten_seul") and not info.get("vultr_seul") and not info.get("openrouter_seul"))):
                continue
            ids_a_exclure.add(info["id"])
            modeles_du_distributeur.append({
                "modele_id": info["id"],
                "label": info["label"],
                "distributeur": distributeur,
                "nom_distributeur": config["fournisseurs"][distributeur].get("nom_affiche"),
                "groupe": groupe,
                "libelles_badge": libelles_badge_modele(groupe, info.get("abonnement_min")),
                "specialites": list(info.get("specialites") or []),
                "rangs_specialites": dict(info.get("rangs_specialites") or {}),
                "libelles_reserve_abonnement": dict(libelles),
                # Ancien nom du champ, gardé pour les applications installees avant le 07/12/2026 (Android, iPhone,
                # Windows) qui ne se mettent a jour qu'avec leur propre version. A retirer quand elles ont disparu.
                "libelles_bientot": dict(libelles),
            })
        # Même ordre que les modèles disponibles : du plus puissant au moins puissant.
        resultats.extend(reversed(modeles_du_distributeur))
    if avec_verrous_palier:
        resultats.extend(_modeles_verrouilles_par_palier(distributeur_debloque, email, ids_a_exclure, libelles))
        # Regroupe par fournisseur dans l'ordre de la hiérarchie, sans changer l'ordre à l'intérieur.
        rang = {d: i for i, d in enumerate(config["distributeurs"])}
        resultats.sort(key=lambda m: rang.get(m["distributeur"], len(rang)))
    return resultats


def _modeles_verrouilles_par_palier(distributeur_debloque, email, ids_deja_listes, libelles):
    """
    Modèles que l'abonnement le plus haut débloquerait mais pas celui de la personne : ils s'affichent
    grisés avec le verrou. On réutilise modeles_disponibles_pour_agent avec l'abonnement le plus haut, donc
    les mêmes règles s'appliquent (clé API, fournisseur Bientôt, accès anticipé).
    """
    abonnements = ordre_des_paliers()
    if not abonnements:
        return []
    verrouilles = []
    for m in modeles_disponibles_pour_agent(distributeur_debloque, abonnements[-1], email):
        if m["modele_id"] in ids_deja_listes:
            continue
        verrouilles.append({
            "modele_id": m["modele_id"],
            "label": m["label"],
            "distributeur": m["distributeur"],
            "nom_distributeur": m["nom_distributeur"],
            "groupe": m["groupe"],
            "libelles_badge": m["libelles_badge"],
            "specialites": list(m.get("specialites") or []),
            "rangs_specialites": dict(m.get("rangs_specialites") or {}),
            "libelles_reserve_abonnement": dict(libelles),
            # Ancien nom du champ, voir plus haut.
            "libelles_bientot": dict(libelles),
        })
    return verrouilles


def modele_id_est_autorise(modele_id, distributeur_debloque, palier_debloque, email=None):
    """
    Verification cote backend AVANT d'honorer un choix de modele envoye
    par le frontend (jamais fait confiance a un id de modele venu du
    client sans le revalider contre ce que l'agent a reellement
    debloque) : voir api/chat.py et api/agents.py.
    """
    disponibles = modeles_disponibles_pour_agent(distributeur_debloque, palier_debloque, email)
    return any(m["modele_id"] == modele_id for m in disponibles)


def distributeur_pour_modele_id(modele_id):
    """Retrouve le nom du distributeur a partir d'un modele_id, pour
    savoir quel SDK appeler dans generer_reponse_premium ci-dessous."""
    for distributeur, par_groupe in _config_modeles()["modeles"].items():
        for info in par_groupe.values():
            if info["id"] == modele_id:
                return distributeur
    return None


def _stream_claude(modele_id, system_prompt, messages, effort=None):
    from anthropic import Anthropic
    client = Anthropic(api_key=get_secret("ANTHROPIC_API_KEY"))
    arguments = {
        "model": modele_id,
        "max_tokens": 4096,
        "system": system_prompt or "",
        "messages": messages,
    }
    # Effort choisi (22/11/2026) : meme champ que core/adaptateur_claude.py (output_config.effort,
    # par extra_body pour fonctionner quelle que soit la version du SDK installee).
    effort_envoye = effort_a_envoyer(modele_id, effort, "claude")
    if effort_envoye:
        arguments["extra_body"] = {"output_config": {"effort": effort_envoye}}
    with client.messages.stream(**arguments) as stream:
        for texte in stream.text_stream:
            yield texte


def _stream_gpt(modele_id, system_prompt, messages, effort=None):
    from openai import OpenAI
    client = OpenAI(api_key=get_secret("OPENAI_API_KEY"))
    messages_openai = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + messages
    # Effort choisi (22/11/2026) : reasoning_effort de Chat Completions, jamais laisse tomber.
    effort_envoye = effort_a_envoyer(modele_id, effort, "gpt")
    flux = client.chat.completions.create(
        model=modele_id,
        messages=messages_openai,
        stream=True,
        **({"reasoning_effort": effort_envoye} if effort_envoye else {}),
    )
    for morceau in flux:
        delta = morceau.choices[0].delta.content if morceau.choices else None
        if delta:
            yield delta


# Effort de reflexion de DeepSeek (04/10/2026, demande Bourama : le rendre
# rapide). Valeurs de l'API DeepSeek V4 : "none" (reflexion desactivee, donc
# plus rien a afficher), "low" (le minimum qui reflechit encore), "high"
# (defaut de l'API quand rien n'est envoye), "max". Source :
# api-docs.deepseek.com/api/create-chat-completion. Un seul endroit a
# modifier pour tout DeepSeek (chemin premium ET cascade, voir
# core/boucle_agent.py:_effort_reflexion).
DEEPSEEK_REASONING_EFFORT = "low"

# Valeurs que la personne peut choisir dans le reglage "Effort" (04/10/2026,
# demande Bourama). Toute autre valeur recue du frontend est ignoree et
# remplacee par DEEPSEEK_REASONING_EFFORT (jamais fait confiance au client).
EFFORTS_REFLEXION_DEEPSEEK = ("none", "low", "high", "max")


def normaliser_effort_reflexion(effort):
    """Effort valide pour DeepSeek, ou None si absent/invalide (l'appelant
    retombe alors sur DEEPSEEK_REASONING_EFFORT)."""
    return effort if effort in EFFORTS_REFLEXION_DEEPSEEK else None


# Consigne propre a DeepSeek (04/10/2026, demande Bourama) : sa reflexion
# est maintenant affichee a l'ecran, elle doit donc etre dans la langue de
# la personne. Pas de langue en dur : on lui dit de suivre la langue du
# dernier message de l'utilisateur. Ajoutee UNIQUEMENT pour DeepSeek (jamais
# au prompt commun, qui sert aussi a Groq/Claude/GPT/Gemini).
CONSIGNE_LANGUE_REFLEXION = (
    "Ton raisonnement interne (la reflexion avant ta reponse) doit etre ecrit "
    "dans la meme langue que le dernier message de l'utilisateur, "
    "pas dans une autre langue par defaut."
)


def ajouter_consigne_langue_reflexion(system_prompt):
    """Texte du prompt systeme + la consigne de langue de reflexion."""
    base = system_prompt or ""
    return (base + "\n\n" + CONSIGNE_LANGUE_REFLEXION) if base else CONSIGNE_LANGUE_REFLEXION


def _stream_deepseek(modele_id, system_prompt, messages, effort=None):
    # DeepSeek : API compatible OpenAI, seule la base_url change (voir
    # docstring du module -- deepseek-v4-flash / deepseek-v4-pro).
    from openai import OpenAI
    # Route Baseten si l'interrupteur est ON, direct sinon. Le `or` garde
    # l'erreur d'origine quand aucune cle n'existe (meme levee qu'avant).
    client = creer_client_deepseek(modele_id) or OpenAI(api_key=get_secret("DEEPSEEK_API_KEY"), base_url="https://api.deepseek.com")
    system_deepseek = ajouter_consigne_langue_reflexion(system_prompt)
    messages_openai = [{"role": "system", "content": system_deepseek}] + messages
    flux = client.chat.completions.create(
        model=modele_id,
        messages=messages_openai,
        stream=True,
        reasoning_effort=normaliser_effort_reflexion(effort) or DEEPSEEK_REASONING_EFFORT,
    )
    for morceau in flux:
        if not morceau.choices:
            continue
        delta = morceau.choices[0].delta
        # DeepSeek envoie sa reflexion dans delta.reasoning_content (champ
        # separe de delta.content, reflexion d'abord, voir
        # api-docs.deepseek.com/api/create-chat-completion). On la remonte
        # sous forme d'evenement (dict) pour que main.py l'affiche, au lieu
        # de la jeter : sans ca l'utilisateur ne voit rien pendant toute
        # la reflexion.
        reflexion = getattr(delta, "reasoning_content", None)
        if reflexion:
            yield {"type": "raisonnement", "texte": reflexion}
        if delta.content:
            yield delta.content


def _stream_grok(modele_id, system_prompt, messages, effort=None):
    # Grok (xAI) : API compatible OpenAI, seule la base_url change
    # (https://api.x.ai/v1, docs.x.ai/developers/pricing). Texte seul, comme
    # Claude, GPT et Gemini : pas d'outils sur ce chemin. L'effort choisi part
    # (22/11/2026, niveaux de core/efforts_modeles.py) ; ce commentaire disait avant que
    # la page xAI ne le documentait pas, ce qui n'est plus vrai depuis le 20/10/2026.
    from openai import OpenAI
    client = OpenAI(api_key=get_secret("XAI_API_KEY"), base_url="https://api.x.ai/v1")
    messages_openai = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + messages
    effort_envoye = effort_a_envoyer(modele_id, effort, "grok")
    flux = client.chat.completions.create(
        model=modele_id,
        messages=messages_openai,
        stream=True,
        **({"reasoning_effort": effort_envoye} if effort_envoye else {}),
    )
    for morceau in flux:
        delta = morceau.choices[0].delta.content if morceau.choices else None
        if delta:
            yield delta


def _stream_meta(modele_id, system_prompt, messages, effort=None):
    # Meta : API compatible OpenAI, seule la base_url change
    # (https://api.meta.ai/v1, clé MODEL_API_KEY). Texte seul, comme les
    # autres : pas d'outils sur ce chemin (la boucle avec outils passe par
    # ClientResponses, voir core/adaptateur_responses.py). Sans cette
    # fonction, un modèle Meta sans clé ferait planter le repli texte seul
    # (generer_reponse_premium ne trouverait pas son distributeur).
    # Identifiants standards seulement, jamais "-contributor" : les échanges
    # des élèves ne doivent pas entraîner les modèles Meta.
    from openai import OpenAI
    client = OpenAI(api_key=get_secret("MODEL_API_KEY"), base_url="https://api.meta.ai/v1")
    messages_openai = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + messages
    # Effort choisi (22/11/2026), niveaux de core/efforts_modeles.py : jamais laisse tomber.
    effort_envoye = effort_a_envoyer(modele_id, effort, "meta")
    flux = client.chat.completions.create(
        model=modele_id,
        messages=messages_openai,
        stream=True,
        **({"reasoning_effort": effort_envoye} if effort_envoye else {}),
    )
    for morceau in flux:
        delta = morceau.choices[0].delta.content if morceau.choices else None
        if delta:
            yield delta


def _stream_baseten_seul(modele_id, system_prompt, messages, effort=None):
    # Modele servi uniquement par Baseten (Muse Spark Open, 30/10/2026) : chemin texte seul,
    # meme principe que DeepSeek (API compatible OpenAI). La reflexion du modele, si Baseten
    # l'envoie, est remontee comme evenement et jamais ajoutee a la reponse.
    client = creer_client_baseten_seul(modele_id)
    if client is None:
        raise RuntimeError(f"{modele_id} : cle Baseten absente ou modele sans slug Baseten")
    messages_openai = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + messages
    # Effort choisi (22/11/2026) : sans lui, Baseten reflechit au niveau le plus profond par defaut.
    effort_envoye = effort_a_envoyer(modele_id, effort)
    flux = client.chat.completions.create(
        model=modele_id,
        messages=messages_openai,
        stream=True,
        **({"reasoning_effort": effort_envoye} if effort_envoye else {}),
    )
    for morceau in flux:
        if not morceau.choices:
            continue
        delta = morceau.choices[0].delta
        reflexion = getattr(delta, "reasoning_content", None) or getattr(delta, "reasoning", None)
        if reflexion:
            yield {"type": "raisonnement", "texte": reflexion}
        if delta.content:
            yield delta.content


def _stream_vultr(modele_id, system_prompt, messages, distributeur=None, effort=None):
    # Modele servi uniquement par Vultr Serverless Inference (Z.ai, Alibaba, NVIDIA, Muse Glimmer,
    # 04/11/2026) : chemin texte seul, API compatible OpenAI. La reflexion du modele, si Vultr
    # l'envoie, est remontee comme evenement et jamais ajoutee a la reponse.
    client = creer_client_vultr_generique(distributeur or distributeur_pour_modele_id(modele_id), modele_id)
    if client is None:
        raise RuntimeError(f"{modele_id} : cle Vultr absente ou modele non servi par Vultr")
    messages_openai = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + messages
    # Effort choisi (22/11/2026) : GLM 5.3 reflechit sinon au niveau maximal par defaut.
    effort_envoye = effort_a_envoyer(modele_id, effort, distributeur)
    flux = client.chat.completions.create(
        model=modele_id,
        messages=messages_openai,
        stream=True,
        **({"reasoning_effort": effort_envoye} if effort_envoye else {}),
    )
    for morceau in flux:
        if not morceau.choices:
            continue
        delta = morceau.choices[0].delta
        reflexion = getattr(delta, "reasoning_content", None) or getattr(delta, "reasoning", None)
        if reflexion:
            yield {"type": "raisonnement", "texte": reflexion}
        if delta.content:
            yield delta.content


def _stream_openrouter(modele_id, system_prompt, messages, distributeur=None, effort=None, repli=None):
    # Routeur gratuit conserve de staging ; modele "openrouter seul" et routes de remplacement
    # utilisent le client generique. Repli texte seul uniquement si l'ouverture refuse.
    if info_openrouter_seul(modele_id):
        client = creer_client_openrouter_seul(modele_id)
    elif distributeur == "openrouter" or modele_id == "openrouter/free":
        client = creer_client_openrouter_avec_adaptateur()
    else:
        client = envelopper_route_openrouter(modele_id, None)
    if client is None:
        raise RuntimeError(f"{modele_id} : cle OpenRouter absente")
    messages_openai = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + messages
    effort_envoye = effort_a_envoyer(modele_id, effort, distributeur or "openrouter")
    try:
        flux = client.chat.completions.create(
            model=modele_id,
            messages=messages_openai,
            stream=True,
            **({"reasoning_effort": effort_envoye} if effort_envoye else {}),
        )
    except Exception as erreur:
        if repli is None:
            raise
        try:
            from adaptateur_openrouter import est_erreur_repli_openrouter, noter_ecart_openrouter
        except ImportError:
            from core.adaptateur_openrouter import est_erreur_repli_openrouter, noter_ecart_openrouter
        if not est_erreur_repli_openrouter(erreur):
            raise
        noter_ecart_openrouter(correspondance_openrouter().get(modele_id, modele_id), erreur)
        logging.warning(f"OpenRouter refuse {modele_id} (texte seul), repli sur la route d'origine : {erreur}")
        yield from repli()
        return
    modele_reel_signale = False
    for morceau in flux:
        # Le routeur nomme le modele gratuit qu'il a choisi (12/12/2026) : signale une seule fois, pour
        # que l'ecran l'affiche sous la reponse a la place du nom du routeur (voir core/modele_reel_openrouter.py).
        reel = getattr(morceau, "model", None)
        if not modele_reel_signale and isinstance(reel, str) and reel and reel != modele_id:
            modele_reel_signale = True
            yield {"type": "modele_reel", "modele": reel}
        if not morceau.choices:
            continue
        delta = morceau.choices[0].delta
        reflexion = getattr(delta, "reasoning_content", None) or getattr(delta, "reasoning", None)
        if reflexion:
            yield {"type": "raisonnement", "texte": reflexion}
        if delta.content:
            yield delta.content


def _stream_gemini(modele_id, system_prompt, messages, effort=None):
    # Reutilise le client google-genai deja initialise ailleurs dans le
    # projet (voir core/main.py) -- instancie ici localement pour garder
    # ce module independant, cout negligeable (pas d'appel reseau a la
    # construction du client).
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=get_secret("GOOGLE_API_KEY"))
    contenu = []
    for m in messages:
        role = "model" if m["role"] == "assistant" else "user"
        contenu.append({"role": role, "parts": [{"text": m["content"]}]})
    # Effort choisi (22/11/2026) : thinking_level, meme correspondance que core/adaptateur_gemini.py
    # (low, medium, high ; Gemini 3 et 4 reflechissent toujours, pas de "aucun").
    niveaux = {"low": types.ThinkingLevel.LOW, "medium": types.ThinkingLevel.MEDIUM, "high": types.ThinkingLevel.HIGH}
    niveau = niveaux.get(effort_a_envoyer(modele_id, effort, "gemini"))
    configuration = None
    if system_prompt or niveau:
        configuration = types.GenerateContentConfig(
            system_instruction=system_prompt or None,
            thinking_config=types.ThinkingConfig(thinking_level=niveau) if niveau else None,
        )
    flux = client.models.generate_content_stream(
        model=modele_id,
        contents=contenu,
        config=configuration,
    )
    for morceau in flux:
        if morceau.text:
            yield morceau.text


_STREAMERS_PAR_DISTRIBUTEUR = {
    "claude": _stream_claude,
    "gpt": _stream_gpt,
    "deepseek": _stream_deepseek,
    "grok": _stream_grok,
    "meta": _stream_meta,
    "gemini": _stream_gemini,
    # Z.ai, Alibaba et NVIDIA (04/11/2026) : le meme flux Vultr pour les trois.
    "zai": _stream_vultr,
    "alibaba": _stream_vultr,
    "nvidia": _stream_vultr,
    # OpenRouter (11/12/2026) : routeur de modeles gratuits.
    "openrouter": _stream_openrouter,
}


def generer_reponse_premium(modele_id, system_prompt, messages, effort=None):
    """
    Generateur de morceaux de reponse (str) pour un modele premium deja
    valide par modele_id_est_autorise(). `messages` : liste de
    {"role": "user"|"assistant", "content": "..."}, format deja utilise
    cote main.py pour l'historique. Leve l'exception du SDK sous-jacent
    telle quelle si l'appel echoue -- a l'appelant (main.py) de decider
    du repli (ex: retomber sur la cascade Groq).

    Depuis le correctif de la reflexion DeepSeek : un morceau peut aussi
    etre un dict {"type": "raisonnement", "texte": "..."} (reflexion du
    modele, pas la reponse). Aujourd'hui seul DeepSeek en emet. L'appelant
    doit le transmettre tel quel a l'ecran et NE PAS l'ajouter a la
    reponse sauvegardee. Pas d'autres evenements structures (voir LIMITE
    CONNUE en tete de fichier : pas d'outils).
    """
    distributeur = distributeur_pour_modele_id(modele_id)
    if distributeur is None:
        raise ValueError(f"modele_id inconnu : {modele_id}")
    # Modeles servis par Baseten ou Vultr seulement : si l'interrupteur OpenRouter du fournisseur est allume
    # (18/12/2026), OpenRouter passe d'abord, avec repli sur Baseten ou Vultr si OpenRouter refuse.
    if info_baseten_seul(modele_id) or info_vultr_seul(modele_id):
        if info_baseten_seul(modele_id):
            def _origine_seule():
                return _stream_baseten_seul(modele_id, system_prompt, messages, effort=effort)
        else:
            def _origine_seule():
                return _stream_vultr(modele_id, system_prompt, messages, distributeur=distributeur, effort=effort)
        if slug_openrouter_route(modele_id):
            yield from _stream_openrouter(modele_id, system_prompt, messages, distributeur=distributeur, effort=effort, repli=_origine_seule)
            return
        yield from _origine_seule()
        return
    if info_openrouter_seul(modele_id):
        yield from _stream_openrouter(modele_id, system_prompt, messages, distributeur=distributeur, effort=effort)
        return
    streamer = _STREAMERS_PAR_DISTRIBUTEUR[distributeur]
    if slug_openrouter_route(modele_id):
        yield from _stream_openrouter(modele_id, system_prompt, messages, distributeur=distributeur, effort=effort, repli=lambda: streamer(modele_id, system_prompt, messages, effort=effort))
        return
    # Chaque fournisseur recoit l'effort choisi (22/11/2026, regle "tout modele a son effort",
    # voir CLAUDE.md) : avant, seul DeepSeek le recevait sur ce chemin texte seul.
    yield from streamer(modele_id, system_prompt, messages, effort=effort)
