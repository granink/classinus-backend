-- Interrupteur « Accessible depuis Claude » par connecteur personnalisé (30/12/2026, demande de Bourama).
-- À appliquer AVANT le déploiement du code.
alter table public.mcp_personnalises add column if not exists acces_claude boolean not null default true;

-- Documentation (fiche 11 et page connecter-claude).
UPDATE documents SET contenu = replace(contenu, $a$Les applications que tu as connectées dans Classinus, ainsi que tes serveurs MCP personnalisés, sont aussi utilisables depuis Claude. Tu n'as rien à reconnecter.$a$, $b$Les connecteurs personnalisés dont tu as saisi toi-même l'adresse sont utilisables depuis Claude. Les services intégrés et les connecteurs proposés par Classinus ne le sont pas. Pour couper un connecteur dans Claude, ouvre-le et désactive **Accessible depuis Claude** : il reste utilisable dans Classinus.$b$), embedding = NULL
WHERE nom = '11-connecter-claude.md';

UPDATE articles_blog SET contenu_fr = replace(contenu_fr, $a$Les applications que tu as connectées dans Classinus, ainsi que tes serveurs MCP personnalisés, sont aussi utilisables depuis Claude. Tu n'as rien à reconnecter.$a$, $b$Les connecteurs personnalisés dont tu as saisi toi-même l'adresse sont utilisables depuis Claude. Les services intégrés et les connecteurs proposés par Classinus ne le sont pas. Pour couper un connecteur dans Claude, ouvre-le et désactive Accessible depuis Claude : il reste utilisable dans Classinus.$b$), modifie_le = now()
WHERE slug = 'connecter-claude';

UPDATE articles_blog SET contenu_en = replace(contenu_en, $a$The apps you connected in Classinus, and your custom MCP servers, can also be used from Claude. You do not need to connect them again.$a$, $b$Custom connectors whose address you typed yourself can be used from Claude. Built-in services and connectors offered by Classinus cannot. To turn one off in Claude, open it and switch off Accessible from Claude: it keeps working in Classinus.$b$), modifie_le = now()
WHERE slug = 'connecter-claude';
