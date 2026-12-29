-- 29/12/2026 : xAI a arrêté grok-build-0.1 le 19/11/2026. Déjà appliqué en production et en préproduction.
update modeles_llm set actif = false, updated_at = now() where modele_id = 'grok-build-0.1';
