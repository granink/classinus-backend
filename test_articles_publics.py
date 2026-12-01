"""Tests des articles publics (30/11/2026) : logique pure, sans réseau.

On vérifie les promesses faites aux gens :
  - un titre ou un texte invalide est refusé avec un code clair ;
  - une image ne peut venir que du dossier d'articles du compte qui écrit (jamais celui d'un autre) ;
  - publier au nom d'un produit exige d'en être le créateur ou un rédacteur autorisé par e-mail ;
  - l'adresse d'un article est un slug propre, et un mot réservé n'est jamais un slug ;
  - un article d'un produit retiré n'est plus visible ;
  - seul l'auteur modifie ou supprime son article.
"""
import logging
import os
import unittest
from unittest import mock

os.environ.setdefault("SUPABASE_URL", "https://exemple.supabase.co")
os.environ.setdefault("SUPABASE_SECRET", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJyb2xlIjoic2VydmljZV9yb2xlIn0.x")
logging.disable(logging.CRITICAL)

from fastapi import HTTPException

from core import articles_publics as A
from core import config_articles_publics as cfg
from core import images_articles_publics as images

MOI, AUTRE = "11111111-1111-1111-1111-111111111111", "22222222-2222-2222-2222-222222222222"
PRODUIT = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
ARTICLE = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
HEX = "0123456789abcdef0123456789abcdef"


def code(exc: HTTPException) -> str:
    detail = exc.detail
    return detail.get("code") if isinstance(detail, dict) else str(detail)


def donnees(**surcharge):
    base = {"titre": "Mon premier article", "contenu": "Du **texte**.", "couverture_chemin": None, "produit_id": None}
    base.update(surcharge)
    return base


class TestValidation(unittest.TestCase):
    def test_article_valide(self):
        ligne = A.valider(donnees(titre="  Mon   titre  "), MOI)
        self.assertEqual(ligne["titre"], "Mon titre")

    def test_titre_refuse(self):
        for mauvais in ("", "ab", "x" * (cfg.TITRE_MAX + 1)):
            with self.assertRaises(HTTPException, msg=mauvais) as c:
                A.valider(donnees(titre=mauvais), MOI)
            self.assertEqual(code(c.exception), "ARTICLE_TITRE_INVALIDE")

    def test_contenu_trop_long(self):
        with self.assertRaises(HTTPException) as c:
            A.valider(donnees(contenu="a" * (cfg.CONTENU_MAX + 1)), MOI)
        self.assertEqual(code(c.exception), "ARTICLE_CONTENU_TROP_LONG")

    def test_couverture_du_compte_acceptee(self):
        chemin = f"articles/{MOI}/{HEX}.jpg"
        self.assertEqual(A.valider(donnees(couverture_chemin=chemin), MOI)["couverture_chemin"], chemin)

    def test_couverture_d_un_autre_compte_refusee(self):
        for chemin in (f"articles/{AUTRE}/{HEX}.jpg", f"produits/{MOI}/{HEX}.jpg", f"articles/{MOI}/../{AUTRE}/{HEX}.jpg"):
            with self.assertRaises(HTTPException, msg=chemin) as c:
                A.valider(donnees(couverture_chemin=chemin), MOI)
            self.assertEqual(code(c.exception), "ARTICLE_IMAGE_INVALIDE")

    def test_trop_d_images_dans_le_texte(self):
        images_md = "\n".join(
            f"![x](https://cdn.exemple/articles/{MOI}/{i:032x}.jpg)" for i in range(cfg.IMAGES_PAR_ARTICLE_MAX + 1)
        )
        with self.assertRaises(HTTPException) as c:
            A.valider(donnees(contenu=images_md), MOI)
        self.assertEqual(code(c.exception), "ARTICLE_TROP_D_IMAGES")


class TestSlug(unittest.TestCase):
    def test_slug_propre(self):
        self.assertEqual(A.slug_du_titre("Pourquoi l'IA, en Afrique ? Éducation!"), "pourquoi-l-ia-en-afrique-education")

    def test_slug_vide(self):
        self.assertEqual(A.slug_du_titre("???"), "article")

    def test_mot_reserve_n_est_jamais_un_slug(self):
        requete = mock.MagicMock()
        requete.execute.return_value.data = []
        with mock.patch.object(A, "supabase") as sb:
            sb.table.return_value.select.return_value.like.return_value.is_.return_value = requete
            slug = A._slug_libre("Mes articles", None)
        self.assertNotEqual(slug, "mes-articles")
        self.assertTrue(slug.startswith("mes-articles-"))

    def test_slug_deja_pris_prend_un_numero(self):
        requete = mock.MagicMock()
        requete.execute.return_value.data = [{"slug": "bonjour"}, {"slug": "bonjour-2"}]
        with mock.patch.object(A, "supabase") as sb:
            sb.table.return_value.select.return_value.like.return_value.eq.return_value = requete
            self.assertEqual(A._slug_libre("Bonjour", PRODUIT), "bonjour-3")


class TestImagesDuTexte(unittest.TestCase):
    def test_chemins_du_compte_seulement(self):
        md = (
            f"![a](https://cdn.exemple/articles/{MOI}/{HEX}.jpg)\n"
            f"![b](https://cdn.exemple/articles/{AUTRE}/{HEX}.png)\n"
            f"![c](https://cdn.exemple/articles/{MOI}/{HEX[::-1]}.png)"
        )
        self.assertEqual(
            images.chemins_dans_texte(md, MOI),
            {f"articles/{MOI}/{HEX}.jpg", f"articles/{MOI}/{HEX[::-1]}.png"},
        )


class TestPublierAuNomDuProduit(unittest.TestCase):
    def _publier(self, produit, redacteur=False, produit_id=PRODUIT, email="ami@exemple.com"):
        with mock.patch.object(A.produits_publics, "_ligne_publiee", return_value=produit), \
             mock.patch.object(A, "_est_redacteur", return_value=redacteur), \
             mock.patch.object(A, "_nombre_de_mes_articles", return_value=0), \
             mock.patch.object(A, "_slug_libre", return_value="mon-premier-article"), \
             mock.patch.object(A, "supabase") as sb:
            sb.table.return_value.insert.return_value.execute.return_value.data = [{
                "id": ARTICLE, "auteur_id": MOI, "produit_id": produit["id"] if produit else None,
                "slug": "mon-premier-article", "titre": "Mon premier article", "contenu": "Du **texte**.",
                "couverture_chemin": None, "publie_le": "x", "updated_at": "x",
            }]
            return A.publier(donnees(produit_id=produit_id), MOI, email)

    def test_createur_peut(self):
        article = self._publier({"id": PRODUIT, "auteur_id": MOI, "nom": "P", "slug": "p", "logo_chemin": None})
        self.assertEqual(article["produit"]["id"], PRODUIT)
        self.assertTrue(article["est_a_moi"])

    def test_redacteur_autorise_peut(self):
        article = self._publier({"id": PRODUIT, "auteur_id": AUTRE, "nom": "P", "slug": "p", "logo_chemin": None}, redacteur=True)
        self.assertEqual(article["produit"]["nom"], "P")

    def test_inconnu_refuse(self):
        with self.assertRaises(HTTPException) as c:
            self._publier({"id": PRODUIT, "auteur_id": AUTRE, "nom": "P", "slug": "p", "logo_chemin": None}, redacteur=False)
        self.assertEqual(code(c.exception), "ARTICLE_PRODUIT_NON_AUTORISE")
        self.assertEqual(c.exception.status_code, 403)

    def test_produit_inconnu_ou_retire(self):
        with self.assertRaises(HTTPException) as c:
            self._publier(None)
        self.assertEqual(code(c.exception), "PRODUIT_INTROUVABLE")

    def test_individuel_sans_produit(self):
        article = self._publier(None, produit_id=None)
        self.assertIsNone(article["produit"])


class TestRedacteurs(unittest.TestCase):
    def test_email_invalide(self):
        for mauvais in ("", "pas-un-mail", "a@b", "a b@c.com", "a@@c.com"):
            with self.assertRaises(HTTPException, msg=mauvais) as c:
                A._email(mauvais)
            self.assertEqual(code(c.exception), "REDACTEUR_EMAIL_INVALIDE")

    def test_email_mis_en_minuscules(self):
        self.assertEqual(A._email("  Ami@Exemple.COM "), "ami@exemple.com")

    def test_seul_le_createur_gere_les_redacteurs(self):
        with mock.patch.object(A.produits_publics, "_ligne_publiee", return_value={"id": PRODUIT, "auteur_id": AUTRE}):
            with self.assertRaises(HTTPException) as c:
                A.lister_redacteurs(PRODUIT, MOI)
        self.assertEqual(code(c.exception), "PRODUIT_INTROUVABLE")

    def test_le_createur_ne_s_ajoute_pas(self):
        with mock.patch.object(A.produits_publics, "_ligne_publiee", return_value={"id": PRODUIT, "auteur_id": MOI}):
            with self.assertRaises(HTTPException) as c:
                A.ajouter_redacteur(PRODUIT, MOI, "Moi@Exemple.com", "moi@exemple.com")
        self.assertEqual(code(c.exception), "REDACTEUR_EST_CREATEUR")

    def test_limite_de_redacteurs(self):
        existants = [{"email": f"r{i}@exemple.com"} for i in range(cfg.REDACTEURS_PAR_PRODUIT_MAX)]
        with mock.patch.object(A.produits_publics, "_ligne_publiee", return_value={"id": PRODUIT, "auteur_id": MOI}), \
             mock.patch.object(A, "supabase") as sb:
            sb.table.return_value.select.return_value.eq.return_value.execute.return_value.data = existants
            with self.assertRaises(HTTPException) as c:
                A.ajouter_redacteur(PRODUIT, MOI, "nouveau@exemple.com", "moi@exemple.com")
        self.assertEqual(code(c.exception), "REDACTEURS_LIMITE_ATTEINTE")


class TestVisibilite(unittest.TestCase):
    def test_article_individuel_visible(self):
        self.assertTrue(A._visible({"produit_id": None}, {}))

    def test_article_de_produit_publie_visible(self):
        self.assertTrue(A._visible({"produit_id": PRODUIT}, {PRODUIT: {"statut": "publie"}}))

    def test_article_de_produit_retire_ou_absent_invisible(self):
        self.assertFalse(A._visible({"produit_id": PRODUIT}, {PRODUIT: {"statut": "retire"}}))
        self.assertFalse(A._visible({"produit_id": PRODUIT}, {}))


class TestSeulL_auteur(unittest.TestCase):
    def test_modifier_l_article_d_un_autre_donne_404(self):
        ligne = {"id": ARTICLE, "auteur_id": AUTRE, "statut": "publie"}
        with mock.patch.object(A, "supabase") as sb:
            sb.table.return_value.select.return_value.eq.return_value.eq.return_value.maybe_single.return_value.execute.return_value.data = ligne
            with self.assertRaises(HTTPException) as c:
                A.modifier(ARTICLE, donnees(), MOI, "moi@exemple.com")
        self.assertEqual(code(c.exception), "ARTICLE_INTROUVABLE")

    def test_identifiant_invalide_donne_404(self):
        with self.assertRaises(HTTPException) as c:
            A.supprimer("pas-un-uuid", MOI)
        self.assertEqual(code(c.exception), "ARTICLE_INTROUVABLE")


if __name__ == "__main__":
    unittest.main()
