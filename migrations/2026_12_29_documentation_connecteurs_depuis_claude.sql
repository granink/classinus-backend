-- Documentation : utiliser ses applications connectées depuis Claude (fiche 11 et page connecter-claude).
-- À appliquer au moment où le pont est mis en service. Sans effet si déjà appliquée.
UPDATE documents SET contenu = contenu || $t$

## Utiliser tes applications connectées depuis Claude

Les applications que tu as connectées dans Classinus, ainsi que tes serveurs MCP personnalisés, sont aussi utilisables depuis Claude. Tu n'as rien à reconnecter.

Tu choisis le réglage de chaque outil dans Classinus, sur la page **Appli MCP**, en ouvrant l'application :

- **Autoriser** : Claude utilise l'outil directement.
- **Demander** : Claude te demande ton accord avant de l'utiliser.
- **Bloquer** : Claude te répond que l'outil est refusé et que tu dois l'autoriser dans Classinus.

Dans les réglages du connecteur Classinus sur Claude, tu peux mettre **Utiliser un outil d'une application connectée** sur « toujours autoriser ». Laisse **Utiliser un outil avec mon accord** sur « demander », sinon ton réglage Demander ne provoquera plus aucune question.

Exemple : « Avec Classinus, montre-moi les applications que j'ai connectées. »

Si Claude ne propose pas encore ces outils, déconnecte puis reconnecte le connecteur Classinus.$t$,
embedding = NULL
WHERE nom = '11-connecter-claude.md' AND contenu NOT LIKE '%## Utiliser tes applications connectées depuis Claude%';

UPDATE articles_blog SET contenu_fr = replace(contenu_fr, $t$## Questions fréquentes$t$, $t$## Utiliser tes applications connectées depuis Claude

Les applications que tu as connectées dans Classinus, ainsi que tes serveurs MCP personnalisés, sont aussi utilisables depuis Claude. Tu n'as rien à reconnecter.

Tu choisis le réglage de chaque outil dans Classinus, sur la page Appli MCP, en ouvrant l'application :

- Autoriser : Claude utilise l'outil directement.
- Demander : Claude te demande ton accord avant de l'utiliser.
- Bloquer : Claude te répond que l'outil est refusé et que tu dois l'autoriser dans Classinus.

Dans les réglages du connecteur Classinus sur Claude, tu peux mettre « Utiliser un outil d'une application connectée » sur toujours autoriser. Laisse « Utiliser un outil avec mon accord » sur demander, sinon ton réglage Demander ne provoquera plus aucune question.

Exemple : « Avec Classinus, montre-moi les applications que j'ai connectées. »

## Questions fréquentes$t$), modifie_le = now()
WHERE slug = 'connecter-claude' AND contenu_fr NOT LIKE '%## Utiliser tes applications connectées depuis Claude%';

UPDATE articles_blog SET contenu_en = replace(contenu_en, $t$## Frequently asked questions$t$, $t$## Use your connected apps from Claude

The apps you connected in Classinus, and your custom MCP servers, can also be used from Claude. You do not need to connect them again.

You choose the setting of each tool in Classinus, on the MCP apps page, by opening the app:

- Allow: Claude uses the tool directly.
- Ask: Claude asks for your approval before using it.
- Block: Claude tells you the tool is blocked and that you need to allow it in Classinus.

In the settings of the Classinus connector in Claude, you can set the tool that uses a connected app to always allow. Keep the tool that runs with your approval on ask, otherwise your Ask setting will no longer trigger any question.

Example: "With Classinus, show me the apps I have connected."

## Frequently asked questions$t$), modifie_le = now()
WHERE slug = 'connecter-claude' AND contenu_en NOT LIKE '%## Use your connected apps from Claude%';
