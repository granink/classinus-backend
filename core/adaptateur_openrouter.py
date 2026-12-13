"""
Adaptateur OpenRouter pour le modele openrouter/free (11/12/2026, demande Bourama) : le routeur de
modeles gratuits d'OpenRouter.

openrouter/free choisit au hasard un modele gratuit du catalogue OpenRouter, apres avoir filtre ceux
qui savent faire ce que la requete demande (images, appels d'outils, sorties structurees). L'API est
compatible OpenAI (Chat Completions), seule l'adresse change. Meme appel que le SDK OpenAI
(client.chat.completions.create), comme les autres adaptateurs : la boucle d'agent (outils, memoire,
confirmations, bouton Arreter) n'y voit aucune difference.

Choix du modele (12/12/2026) : le routeur n'expose aucun effort et tire au hasard, y compris des modeles qui
ne redigent pas (Decider de Perplexity, Toolcall). On choisit donc nous-memes un modele gratuit de
conversation, adapte a l'effort demande s'il y en a un (core/modeles_gratuits_openrouter.py). Si ce
modele refuse l'appel (limite gratuite atteinte, par exemple), on passe au suivant, puis en dernier au
routeur openrouter/free.
"""

import logging

try:
    from adaptateur_commun import ClientCompatible, DELAI_APPEL_FOURNISSEUR_SECONDES
except ImportError:
    from core.adaptateur_commun import ClientCompatible, DELAI_APPEL_FOURNISSEUR_SECONDES
try:
    from usage_llm import ouvrir_flux_avec_usage
except ImportError:
    from core.usage_llm import ouvrir_flux_avec_usage
try:
    import modeles_gratuits_openrouter
except ImportError:
    from core import modeles_gratuits_openrouter

# Modeles essayes avant de revenir au routeur openrouter/free.
ESSAIS_MAXIMUM = 3


def _contient_une_image(messages):
    return any(
        isinstance(partie, dict) and partie.get("type") == "image_url"
        for message in messages or []
        if isinstance(message.get("content"), list)
        for partie in message["content"]
    )


class ClientOpenRouter(ClientCompatible):
    """
    Client du modele openrouter/free.

    client_openrouter : client OpenAI deja pointe sur OpenRouter (fournisseurs_llm.creer_client_openrouter).
    """

    def __init__(self, client_openrouter):
        super().__init__()
        self._client_openrouter = client_openrouter

    def create(self, **arguments):
        # Delai long et non setdefault : la boucle d'agent envoie toujours le delai court de la cascade
        # (10 s), et un modele gratuit choisi au hasard peut etre lent a repondre. Meme correction que
        # pour Baseten et Vultr.
        arguments_openrouter = {**arguments, "timeout": DELAI_APPEL_FOURNISSEUR_SECONDES}
        effort = arguments_openrouter.pop("reasoning_effort", None)
        # 12/12/2026, demande de Bourama : on choisit toujours nous-memes le modele gratuit, avec ou sans
        # effort, parce que le routeur openrouter/free tire au hasard y compris des modeles qui ne
        # redigent pas (Decider, Toolcall) et donne alors des reponses vides ou bizarres. Le routeur
        # ne sert plus que de dernier recours (catalogue illisible, ou tous les essais refuses).
        essais = modeles_gratuits_openrouter.candidats(
            str(self._client_openrouter.base_url),
            effort,
            outils=bool(arguments.get("tools")),
            images=_contient_une_image(arguments.get("messages")),
        )[:ESSAIS_MAXIMUM]
        for modele, envoye in essais:
            try:
                return self._appeler({**arguments_openrouter, "model": modele}, envoye)
            except Exception as erreur:
                logging.warning(f"[ROUTE OPENROUTER] {modele} indisponible : {erreur}")
        return self._appeler(arguments_openrouter, effort)

    def _appeler(self, arguments, effort):
        if effort:
            arguments = {**arguments, "extra_body": {"reasoning": {"effort": effort}}}
        reponse = ouvrir_flux_avec_usage(self._client_openrouter.chat.completions.create, arguments)
        logging.warning(f"[ROUTE OPENROUTER] {arguments.get('model')} a repondu (effort : {effort})")
        return reponse
