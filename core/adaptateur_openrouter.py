"""
Adaptateur OpenRouter pour le modele openrouter/free (11/12/2026, demande Bourama) : le routeur de
modeles gratuits d'OpenRouter.

openrouter/free choisit au hasard un modele gratuit du catalogue OpenRouter, apres avoir filtre ceux
qui savent faire ce que la requete demande (images, appels d'outils, sorties structurees). L'API est
compatible OpenAI (Chat Completions), seule l'adresse change. Meme appel que le SDK OpenAI
(client.chat.completions.create), comme les autres adaptateurs : la boucle d'agent (outils, memoire,
confirmations, bouton Arreter) n'y voit aucune difference.

Effort de reflexion (12/12/2026) : le routeur n'en expose aucun, on choisit donc nous-memes un modele
gratuit adapte a l'effort demande (core/modeles_gratuits_openrouter.py). Si ce modele refuse l'appel
(limite gratuite atteinte, par exemple), on passe au suivant, puis en dernier au routeur openrouter/free.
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
try:
    import rotation_cles_openrouter
except ImportError:
    from core import rotation_cles_openrouter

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

    Deux facons de le construire :
      - client_openrouter : un client OpenAI deja pointe sur OpenRouter, avec une cle fixe, sans rotation.
      - fabrique_client + variable_cle (12/12/2026) : plusieurs cles en rotation (core/rotation_cles_openrouter.py).
        fabrique_client(cle) donne le client OpenAI de cette cle, variable_cle est le nom de la variable
        sans numero (OPENROUTER_API_KEY), lire_secret la fonction qui la lit, adresse l'adresse de l'API.
    Quand toutes les cles sont ecartees, ToutesLesClesEpuisees remonte telle quelle a l'appelant.
    """

    def __init__(self, client_openrouter=None, *, fabrique_client=None, variable_cle=None, lire_secret=None, adresse=None):
        super().__init__()
        self._client_openrouter = client_openrouter
        self._fabrique_client = fabrique_client
        self._variable_cle = variable_cle
        self._lire_secret = lire_secret
        self._adresse = adresse
        self._clients_par_cle = {}

    def _adresse_du_catalogue(self):
        return self._adresse or str(self._client_openrouter.base_url)

    def _client_courant(self):
        """(client, cle, rang) a utiliser maintenant. cle et rang valent None avec un client fixe."""
        if self._client_openrouter is not None:
            return self._client_openrouter, None, None
        choix = rotation_cles_openrouter.prochaine_cle(self._variable_cle, self._lire_secret)
        if choix is None:
            raise rotation_cles_openrouter.ToutesLesClesEpuisees("aucune cle OpenRouter posee dans le serveur")
        cle, rang = choix
        if cle not in self._clients_par_cle:
            self._clients_par_cle[cle] = self._fabrique_client(cle)
        return self._clients_par_cle[cle], cle, rang

    def create(self, **arguments):
        # Delai long et non setdefault : la boucle d'agent envoie toujours le delai court de la cascade
        # (10 s), et un modele gratuit choisi au hasard peut etre lent a repondre. Meme correction que
        # pour Baseten et Vultr.
        arguments_openrouter = {**arguments, "timeout": DELAI_APPEL_FOURNISSEUR_SECONDES}
        effort = arguments_openrouter.pop("reasoning_effort", None)
        essais = []
        if effort:
            essais = modeles_gratuits_openrouter.candidats(
                self._adresse_du_catalogue(),
                effort,
                outils=bool(arguments.get("tools")),
                images=_contient_une_image(arguments.get("messages")),
            )[:ESSAIS_MAXIMUM]
        for modele, envoye in essais:
            try:
                return self._appeler({**arguments_openrouter, "model": modele}, envoye)
            except rotation_cles_openrouter.ToutesLesClesEpuisees:
                # Plus aucune cle : essayer un autre modele gratuit ne servirait a rien.
                raise
            except Exception as erreur:
                logging.warning(f"[ROUTE OPENROUTER] {modele} indisponible : {erreur}")
        return self._appeler(arguments_openrouter, effort)

    def _appeler(self, arguments, effort):
        if effort:
            arguments = {**arguments, "extra_body": {"reasoning": {"effort": effort}}}
        # Une cle refusee par OpenRouter est ecartee et on rejoue le meme appel avec la suivante. La boucle
        # finit toujours : chaque tour ecarte une cle, et sans cle restante _client_courant leve l'erreur.
        while True:
            client, cle, rang = self._client_courant()
            try:
                reponse = ouvrir_flux_avec_usage(client.chat.completions.create, arguments)
            except Exception as erreur:
                if cle is not None and rotation_cles_openrouter.ecarter_si_refus(cle, erreur, rang):
                    continue
                raise
            logging.warning(f"[ROUTE OPENROUTER] {arguments.get('model')} a repondu (effort : {effort})")
            return reponse
