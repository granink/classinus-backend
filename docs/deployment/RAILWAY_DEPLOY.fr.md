> [English version](./RAILWAY_DEPLOY.md) · **Version française**

# Instantané de configuration du déploiement Railway

> [English version](./RAILWAY_DEPLOY.md) · **Version française**

> **Instantané historique, pas état live de l'infrastructure.** Cette checklist conserve une ancienne inspection du service Railway `web` (projet `adequate-joy`, domaine `web-production-16d21.up.railway.app`) et du code source à cette époque. La date exacte de consultation du tableau de bord n'est pas notée ici. Ce document ne prouve pas que Railway héberge encore la production ni que ces variables sont toujours configurées. Vérifier chaque point dans le tableau de bord actuel avant de l'utiliser.

Au moment de l'inspection initiale, Streamlit avait été retiré et le projet Railway inspecté utilisait un service FastAPI (`api/main.py`) construit avec Railpack (`railpack.json`, sans `nixpacks.toml`). Il s'agit d'une observation datée, pas d'une preuve de la topologie actuelle de production.

## Variables relevées dans l'instantané historique Railway

Le tableau ci-dessous reprend ce que l'ancien audit avait observé. Ce n'est pas une consultation en direct et son contenu peut ne plus correspondre au tableau de bord Railway.

| Variable | Utilisée par |
|---|---|
| `SUPABASE_URL` | tout le projet (13 fichiers) |
| `SUPABASE_SECRET` | tout le projet (13 fichiers) |
| `GROQ_API_KEY` | core/main.py, core/proactivite.py, core/generation_audio.py, api/uploads.py |
| `GOOGLE_API_KEY` | core/main.py (secours Gemini), core/embeddings.py |
| `NOTION_TOKEN` | indexers/index_notion.py, core/diagnostic.py, core/configuration.py |
| `GITHUB_TOKEN` | core/main.py, core/serveur_mcp_github.py |
| `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET` | connexions/oauth_generique.py, core/main.py (connexion OAuth GitHub par agent) |
| `TAVILY_API_KEY` | core/registre_outils.py (outil de recherche web) |
| `CLOUDCONVERT_API_KEY` | core/conversion_pdf.py (aperçu PDF pour Word/Excel/PowerPoint) |
| `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY_PEM_B64` | core/notifications_push.py (générées une seule fois via `scripts/generer_cles_vapid.py`) |
| `VERCEL_API_TOKEN` | core/generation_site.py (déploiement de sites générés) |
| `URL_RETOUR_APP` | connexions/notion.py, connexions/oauth_generique.py, api/agents.py — retour OAuth, doit correspondre à l'URL publique réelle du déploiement API |
| `RAILPACK_BUILD_APT_PACKAGES` / `RAILPACK_DEPLOY_APT_PACKAGES` | config Railpack native (voir aussi `railpack.json`) |
| `RAILPACK_PYTHON_PLAYWRIGHT_INSTALL` | à mettre à `1` : installe le navigateur du rendu vidéo des animations (`core/rendu_animation_processus.py`), Railpack ne le fait plus par défaut depuis sa version 0.35 |

## Variable facultative : adresse du serveur d'outils class-tech

- `CLASSTECH_URL_MCP` — adresse complète du serveur MCP de diagnostic (lue par `core/registre_outils.py`). Absente ou vide : valeur par défaut `https://class-tech.up.railway.app/mcp/diagnostic` (service `class-tech`, projet Granink). À renseigner seulement si le serveur change d'adresse. Côté class-tech, la variable `MCP_HOTE_PUBLIC` doit contenir l'hôte public du service, sinon le serveur refuse les appels (protection anti-rebond DNS).

## Variables facultatives : OpenRouter (routeur de modèles gratuits)

- `OPENROUTER_API_KEY` : clé OpenRouter, lue par `core/fournisseurs_llm.py` pour le modèle `openrouter/free` du sélecteur (un routeur qui choisit un modèle gratuit au hasard à chaque requête, appels d'outils compris). À poser uniquement sur le serveur, jamais dans le frontend. Sans aucune clé OpenRouter (celle-ci ou une clé numérotée ci-dessous), le fournisseur OpenRouter disparaît silencieusement du sélecteur, comme tout fournisseur sans sa clé. Cette variable figurait parmi les inutilisées (ancienne route des embeddings) ; elle est de nouveau lue depuis le 11/12/2026.
- `OPENROUTER_API_KEY_1`, `OPENROUTER_API_KEY_2`, et ainsi de suite (depuis le 12/12/2026) : d'autres clés OpenRouter, autant qu'on veut, utilisées en rotation par `core/rotation_cles_openrouter.py`. Ajouter ou retirer une variable suffit, aucun code à changer. `OPENROUTER_API_KEY` sans numéro fonctionne toujours et passe en premier, puis viennent les clés numérotées dans l'ordre des numéros (les trous ne gênent pas). La première clé qui n'est pas écartée est utilisée. Quand OpenRouter refuse un appel à cause de la clé elle-même (limite du compte atteinte, crédits épuisés, clé invalide), la clé est écartée et n'est plus essayée avant la réinitialisation de sa limite : l'heure annoncée par OpenRouter, sinon 00:00 UTC, moment où les limites gratuites du jour repartent à zéro. Une clé invalide reste écartée jusqu'au redémarrage du serveur. Un refus qui vient du fournisseur amont du modèle (un modèle gratuit saturé) n'écarte jamais une clé. L'état vit seulement dans la mémoire du serveur : un redémarrage remet toutes les clés en jeu. Des clés d'un même compte OpenRouter partagent les mêmes limites : prendre des clés de comptes différents.
- Quand toutes les clés sont écartées, le message est rejoué sur le premier autre modèle du sélecteur que la personne a le droit d'utiliser (`api/chat.py`, `_modele_de_repli`), tant que rien n'a encore été écrit et qu'aucun outil n'a tourné. Le message enregistré garde le modèle réellement utilisé. Sans autre modèle disponible, l'erreur habituelle s'affiche.
- `OPENROUTER_BASE_URL` : remplacement facultatif de l'adresse d'OpenRouter (par défaut `https://openrouter.ai/api/v1`).

Avant de l'utiliser, exécuter `migrations/2026_12_11_fournisseur_openrouter.sql` dans le bon projet Supabase. Les modèles gratuits sont limités en débit par OpenRouter, et OpenRouter précise que les requêtes et réponses des modèles gratuits peuvent être journalisées par le fournisseur du modèle.

## Variable E2B mentionnée dans l'ancien audit

La note ci-dessous décrit une configuration E2B envisagée au moment de cet audit. Vérifier le fournisseur sélectionné et l'environnement déployé actuellement avant toute action.

- `E2B_API_KEY` — clé serveur E2B, lue par `core/outils_execution_code.py`. À configurer uniquement côté Railway, jamais dans le frontend.

Avant d'activer cette branche, exécuter `migrations/2026_10_23_execution_code_e2b.sql` dans le bon projet Supabase et vérifier que `gerer_execution_code` est activé dans `registre_outils_plateforme`. Le plafond de 100 USD est un garde-fou applicatif basé sur le coût estimé; il ne remplace pas un plafond de facturation configuré directement chez E2B. La concurrence n'est pas plafonnée arbitrairement par Classinus : les limites de capacité du compte E2B font autorité.

## Variable relevée comme configurée mais inutilisée au moment de l'audit

- `HF_API_TOKEN` — présente sur Railway, aucune référence dans le code
  actuellement. Intégration Hugging Face prévue mais pas encore branchée :
  nécessite un moyen de paiement/carte pour l'activer côté Hugging Face,
  pas encore en place. Laissée telle quelle en attendant, à récupérer plus
  tard une fois le moyen de paiement disponible.

## Variables précédemment identifiées comme inutilisées (revérifier avant suppression)

L'ancienne recherche dans le code avait identifié les noms suivants comme non lus à ce moment-là. Revérifier la branche et l'environnement déployé actuels avant de les supprimer :
- `NOTION_PAGE_ID` (remplacé par la colonne `agents.notion_page_id`, multi-agent)
- `AGENT_ID` (existait comme secret de repli avant le multi-agent ; l'app
  lit désormais l'agent depuis l'auth utilisateur, plus depuis une URL)

## Fichiers de config Railway dans ce dépôt

- `Procfile` — `uvicorn api.main:app --host 0.0.0.0 --port $PORT`
- `railpack.json` — paquets apt système (ffmpeg pour l'extraction
  vidéo, Pango/Cairo/GDK-Pixbuf pour WeasyPrint)
- `requirements.txt` — un seul, à la racine, dépendances Python

## Point encore ouvert

Le sous-domaine par agent (`son-agent.djiguigne.com`) nécessite un
enregistrement DNS wildcard (`*.djiguigne.com`) une fois le domaine
personnalisé branché dans Railway, plus la lecture de l'agent depuis le
sous-domaine de la requête plutôt que depuis l'auth utilisateur — reste à
coder, pas commencé.

## Serveur de montage vidéo séparé (03/11/2026)

Deuxième service Railway, même dépôt, branche main. Il ne fait que le montage vidéo
(`api/main_montage.py`) et le chat principal ne ralentit plus.

- Construction : variable `RAILWAY_DOCKERFILE_PATH=Dockerfile.montage` sur ce service. Tout ce qui est lent
  à installer (ffmpeg, Node, paquets Remotion, navigateur de rendu Remotion) l'est à la construction de l'image.
- Variables du service de montage : `SUPABASE_URL`, `SUPABASE_SECRET` (le même que le service principal, c'est
  le jeton interne), et les variables R2 du service principal (stockage des vidéos).
  Facultatives : `MONTAGE_SIMULTANES` (défaut 2), `MONTAGE_ATTENTE_MAX_S` (défaut 600).
- Branchement : sur le service principal, définir `MONTAGE_VIDEO_URL` avec l'adresse du service de montage
  (sans chemin, ex. `http://nom-du-service.railway.internal:8000`). Sans cette variable, le montage tourne
  sur le service principal comme avant : retirer la variable suffit pour revenir en arrière.
- Les outils d'IA lourds (transcription Whisper, séparation Demucs, Real-ESRGAN) ne sont pas inclus.
- Le service de montage doit lui aussi déployer la branche main.
