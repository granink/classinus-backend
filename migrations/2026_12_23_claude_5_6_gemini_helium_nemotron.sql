/*
23/12/2026, demande de Bourama.
1. Claude Opus 5.5 et Sonnet 5.5 deviennent Opus 5.6 et Sonnet 5.6 (memes groupes et classements).
2. Gemini Helium arrive en Avance (groupe 3, a la place d'Argon), Gemini 4 Hydrogen reste en Standard, juste en dessous.
3. Trois Nemotron servis par OpenRouter.
Rejouable sans risque.
*/
begin;

update public.modeles_llm set modele_id='claude-opus-5-6', label='Claude Opus 5.6',
  modele_id_openrouter='anthropic/claude-opus-5.6', updated_at=now() where modele_id='claude-opus-5-5';
update public.modeles_llm set modele_id='claude-sonnet-5-6', label='Claude Sonnet 5.6',
  modele_id_openrouter='anthropic/claude-sonnet-5.6', updated_at=now() where modele_id='claude-sonnet-5-5';

-- Les choix et les deblocages deja enregistres suivent le nouvel identifiant.
update public.agents set modele_choisi=replace(modele_choisi,'-5-5','-5-6') where modele_choisi in ('claude-opus-5-5','claude-sonnet-5-5');
update public.profiles set modele_prefere=replace(modele_prefere,'-5-5','-5-6') where modele_prefere in ('claude-opus-5-5','claude-sonnet-5-5');
update public.deblocages_modeles set modele_id=replace(modele_id,'-5-5','-5-6') where modele_id in ('claude-opus-5-5','claude-sonnet-5-5');
update public.liste_attente_modeles set modele_id=replace(modele_id,'-5-5','-5-6') where modele_id in ('claude-opus-5-5','claude-sonnet-5-5');

-- Helium prend la place de Hydrogen dans les classements, Hydrogen vient juste apres.
do $$
declare s text; r int;
begin
  if exists (select 1 from public.modeles_llm where modele_id='gemini-helium') then return; end if;
  -- Un seul modele par fournisseur et par groupe : Helium reprend la ligne d'Argon, deja retire et masque.
  update public.modeles_llm a set modele_id='gemini-helium', label='Gemini Helium', actif=true,
      specialites=h.specialites, rangs_specialites=h.rangs_specialites, reserve_abonnement=h.reserve_abonnement,
      bientot=h.bientot, abonnement_min=h.abonnement_min, voit_images=true, appelle_outils=true,
      voit_videos=null, entend_audio=null, capacites_verifiees_le=null, modele_id_openrouter='google/gemini-helium', updated_at=now()
    from public.modeles_llm h where a.modele_id='gemini-4-argon' and h.modele_id='gemini-4-hydrogen';
  update public.deblocages_modeles set modele_id='gemini-helium' where modele_id='gemini-4-argon';
  for s, r in select key, value::int from public.modeles_llm m, jsonb_each_text(m.rangs_specialites) where m.modele_id='gemini-4-hydrogen' loop
    update public.modeles_llm set rangs_specialites=jsonb_set(rangs_specialites, array[s], to_jsonb((rangs_specialites->>s)::int+1)), updated_at=now()
      where modele_id<>'gemini-helium' and rangs_specialites ? s and (rangs_specialites->>s)::int >= r;
  end loop;
end $$;

insert into public.modeles_llm (distributeur, modele_id, label, groupe, openrouter_seul, modele_id_openrouter, voit_images, appelle_outils)
select 'nvidia', v.id, v.label, v.groupe, true, v.slug, v.images, v.outils
from (values
  ('nemotron-3-ultra','Nemotron 3 Ultra',2,'nvidia/nemotron-3-ultra-550b-a55b',null::boolean,null::boolean),
  ('nemotron-3.5-super-vl','Nemotron 3.5 Super VL',3,'nvidia/nemotron-3.5-super-vl',true,true),
  ('nemotron-3.5-lightning','Nemotron 3.5 Lightning',4,'nvidia/nemotron-3.5-lightning',null::boolean,true)
) v(id,label,groupe,slug,images,outils)
where not exists (select 1 from public.modeles_llm m where m.modele_id=v.id);

commit;
