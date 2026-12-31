> [English version](./RETRY_REFUSED_CALLS.md) · **Version française**

# Corriger un appel de création de fichier refusé

Quand un outil `generer_` refuse un long contenu, le message d'erreur propose `corriger_appel_refuse` par `appeler_outil`. Le modèle envoie seulement les passages à changer. Le serveur reconstruit l'appel complet à partir de celui gardé dans la conversation. Chaque passage doit exister exactement une fois, sinon rien n'est exécuté. Le serveur ne devine jamais une correction. Code : `core/reprise_appels.py`.
