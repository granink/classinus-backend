-- Sites d'images gratuites autorisés d'office dans le workspace (20/12/2026, demande de Bourama) :
-- les sites cités en exemple dans le skill conception-interface (et repris par les skills Word,
-- PowerPoint et PDF) ne demandent plus l'autorisation de l'utilisateur. Chaque site est ajouté avec
-- l'adresse où se trouvent ses fichiers images quand elle est différente (images.unsplash.com,
-- burst.shopifycdn.com, cdn.stocksnap.io, upload.wikimedia.org, c.pxhere.com, get.pxhere.com,
-- www.lifeofpix.com, cdn.lifeofpix.com), car le réseau n'accepte qu'un nom exact. Adresses vérifiées
-- en ligne le 20/12/2026 ; kaboompics, picjumbo, negativespace et gratisography servent leurs images
-- depuis leur propre domaine. Les domaines déjà présents sont gardés, sans doublon.
-- Appliqué à la main en production et en staging le 20/12/2026.

update public.execution_code_configuration
set allowed_domains = (
  select array_agg(d order by o)
  from (
    select d, min(o) as o
    from unnest(allowed_domains || array[
      'unsplash.com', 'images.unsplash.com',
      'burst.shopify.com', 'burst.shopifycdn.com',
      'stocksnap.io', 'cdn.stocksnap.io',
      'pxhere.com', 'c.pxhere.com', 'get.pxhere.com',
      'kaboompics.com', 'picjumbo.com',
      'lifeofpix.com', 'www.lifeofpix.com', 'cdn.lifeofpix.com',
      'negativespace.co', 'gratisography.com',
      'commons.wikimedia.org', 'upload.wikimedia.org'
    ]::text[]) with ordinality as t(d, o)
    group by d
  ) s
)
where id = true;
