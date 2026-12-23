/*
  15/12/2026, demande de Bourama : GPT-6.3 Astra remplace GPT-6.2 Astra (palier ultra, groupe 1).
  Une seule place par palier dans modeles_llm (unique distributeur + palier), donc le modele est
  remplace, comme GPT-6.2 Astra l'avait fait pour GPT-6 Astra le 21/11/2026.
  Identifiant verifie dans la doc OpenAI (developers.openai.com/api/docs/models/gpt-6.3-astra).
  Efforts : low, medium, high, xhigh, max (core/efforts_modeles.py).
  Les personnes qui avaient gpt-6.2-astra en modele prefere, deblocage ou liste d'attente passent
  sur gpt-6.3-astra pour ne pas rester sur un identifiant qui n'est plus au catalogue.
  Idempotente : chaque mise a jour ne vise que l'ancien identifiant.
*/
update public.modeles_llm
   set modele_id = 'gpt-6.3-astra', label = 'GPT-6.3 Astra', updated_at = now()
 where distributeur = 'gpt' and palier = 'ultra' and modele_id = 'gpt-6.2-astra';

update public.profiles set modele_prefere = 'gpt-6.3-astra' where modele_prefere = 'gpt-6.2-astra';
update public.deblocages_modeles set modele_id = 'gpt-6.3-astra' where modele_id = 'gpt-6.2-astra';
update public.liste_attente_modeles set modele_id = 'gpt-6.3-astra' where modele_id = 'gpt-6.2-astra';
