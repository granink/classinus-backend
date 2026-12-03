# Chantier : repositionnement de Classinus, côté backend (28/11/2026)

Suite du chantier du même nom dans classinus-frontend (voir son etat.md).

## Fait (staging puis main, 28/11)
- Dans les consignes envoyées à l'IA (core/construction_system_prompt.py et core/profils_agents.py), « l'étudiant » et « l'élève » sont devenus « l'utilisateur » : réponses aux QCM, programme, et textes des 4 modes pédagogiques. Aucun comportement changé, seulement les mots. Aucun autre code ne compare ces phrases.
- Vérifié : aucune consigne ne décrit Classinus comme un assistant d'étude. Il n'y avait donc rien d'autre à reformuler sur ce point.

## Volontairement laissé tel quel
- Les noms des 4 modes (Socratique, Professeur, Tuteur, Examinateur) et le mode cours : ce sont des fonctions que l'utilisateur choisit, pas le positionnement.
- Les noms de fichiers, de tables et de variables qui contiennent « etudiant » ou « eleve » (comportements_etudiants.py, memoire_eleve.py, etc.) : les renommer casserait la base et les liens entre fichiers pour un gain nul côté public.

## Pas encore fait
- Autres textes pour l'IA qui disent encore élève ou étudiant (ex. consignes de mémoire, d'avancement des notions, de signalements) : à traiter si Bourama veut aller plus loin.

## Étape du 03/12/2026 : Classinus est l'IA, il est le chat (backend)
Décision de Bourama : on ne dit plus « le chat de Classinus ». Classinus est l'IA et il est le chat. Le frontend est fait (commit 8ba948c). Côté backend :
- Nouvelle règle d'identité donnée à l'IA (REGLE_IDENTITE_CLASSINUS dans core/profils_agents.py, injectée dans core/construction_system_prompt.py) : ne jamais dire « le chat de Classinus » ni « the Classinus chat », dans aucune langue.
- Textes affichés corrigés en français et en anglais : accès réservé aux mineurs (api/chat.py), limite de débit (core/erreurs.py), raisons de blocage des outils externes (core/exposition_externe.py), libellé « Fichiers de la conversation » (registre_outils.py et libelles_outils_anglais.py).
- Consignes données à l'IA et à la voix : « dans le chat » devient « dans la conversation » ou « à l'écran », bouton de l'éditeur « Vers Classinus » (aligné sur le frontend), messages des skills (« ici »).
- Supabase (prod et staging) : table guide_sections, « Le chat » devient « Parler à Classinus » et « Utilitaires du chat » devient « Utilitaires » ; le nom de section cité dans core/profils_agents.py a été aligné.
- Laissé tel quel : les commentaires et docstrings internes, les noms de fichiers et de tables (zip_chat.py, tours_chat_persistes, etc.), Google Chat (produit tiers), les conversations des utilisateurs.
- Fait ensuite le même jour : skills de plateforme (SKILL.md et SKILL.fr.md de 7 skills, « dans le chat » devient « dans la réponse » ou « à la conversation », synchronisés vers Supabase au prochain démarrage du backend) et prompt principal Notion (« Tu es l'assistant de Classinus » devient « Tu es Classinus. Classinus est l'IA, et c'est toi qui es le chat »). Les articles de la base de connaissance et le blog ont été faits par Bourama.
- Reste : rien de connu côté backend.
- Non exécuté ici : les tests Python (fastapi absent et installation bloquée dans cet environnement). Un test a été mis à jour (test_etat_connexions.py).
