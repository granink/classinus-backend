"""
Adaptateur OpenRouter pour le modele openrouter/free (11/12/2026, demande Bourama) : le routeur de
modeles gratuits d'OpenRouter.

openrouter/free choisit au hasard un modele gratuit du catalogue OpenRouter, apres avoir filtre ceux
qui savent faire ce que la requete demande (images, appels d'outils, sorties structurees). L'API est
compatible OpenAI (Chat Completions), seule l'adresse change. Meme appel que le SDK OpenAI
(client.chat.completions.create), comme les autres adaptateurs : la boucle d'agent (outils, memoire,
confirmations, bouton Arreter) n'y voit aucune difference.

Aucun effort de reflexion n'est envoye : la documentation OpenRouter (page Reasoning tokens,
consultee le 11/12/2026) dit que les modeles routeurs dynamiques (openrouter/auto, openrouter/free)
n'exposent pas de reglage d'effort, le modele choisi au hasard n'etant pas connu d'avance. La liste
des efforts du modele est donc vide (core/efforts_modeles.py).

Pas de route de repli : un refus d'OpenRouter (limite des modeles gratuits atteinte, par exemple)
remonte tel quel, comme pour les autres fournisseurs sans repli.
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
        # Un effort de reflexion eventuel n'est jamais transmis : le routeur n'en accepte pas.
        arguments_openrouter.pop("reasoning_effort", None)
        reponse = ouvrir_flux_avec_usage(self._client_openrouter.chat.completions.create, arguments_openrouter)
        logging.warning(f"[ROUTE OPENROUTER] OpenRouter a repondu ({arguments.get('model')})")
        return reponse
