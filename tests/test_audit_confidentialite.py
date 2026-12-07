"""Audit de confidentialité du 07/12/2026, points 14 à 16.

1. Aucune donnée personnelle du propriétaire (adresse, identifiant de compte) dans un fichier suivi.
2. Aucun fournisseur d'IA ne reçoit d'identifiant ni d'adresse e-mail dans ses requêtes.
3. Toute table qui garde une colonne de compte doit être purgée à la suppression du compte, ou partir en cascade.
"""

import ast
import os
import re
import subprocess
import unittest

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Colonnes qui désignent un compte (même liste que celle utilisée pour l'audit du schéma réel).
MOTIF_COLONNE_COMPTE = re.compile(
    r"(user_id|owner_id|proprietaire_id|etudiant_id|auteur_id|createur_id|utilisateur_id|expediteur_id|"
    r"destinataire_id|publie_par|ajoute_par|active_par|profile_id|prof_id|enseignant_id|follower_id|creator_id)$"
)

# Tables gardées volontairement ou hors du périmètre de la purge, chacune avec sa raison.
TABLES_HORS_PURGE = {
    "journal_actions": "gardé pour la sécurité, user_id passe à NULL (ON DELETE SET NULL), à dire dans la politique de confidentialité",
    "profiles": "supprimé par api/profiles.py, dernière étape avant le compte Auth",
    # Tables créées par d'anciennes migrations puis supprimées de la base (vérifié dans la base de production le
    # 07/12/2026 : to_regclass renvoie NULL pour les trois). Les migrations restent comme historique.
    "audits_chapitre": "table supprimée de la base",
    "audits_programme": "table supprimée de la base",
    "corrections_pedagogiques": "table supprimée de la base",
}


def _fichiers_suivis():
    sortie = subprocess.run(["git", "ls-files"], cwd=RACINE, capture_output=True, text=True, check=True).stdout
    return [f for f in sortie.splitlines() if f]


def _litteraux_chaines(chemin):
    """Toutes les chaînes écrites dans un fichier Python : sert à savoir quelles tables il nomme."""
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        arbre = ast.parse(f.read())
    return {n.value for n in ast.walk(arbre) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


class TestPasDeDonneesPersonnellesDansLeDepot(unittest.TestCase):
    def test_pas_d_adresse_ni_d_identifiant_du_proprietaire(self):
        interdits = ("petitboura26", "44f90ccc-09aa-45e2-9cf2-f5251733e05e", "petitbouras-projects")
        trouves = []
        for chemin in _fichiers_suivis():
            if chemin == "tests/test_audit_confidentialite.py":
                continue
            try:
                with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
                    texte = f.read().lower()
            except (UnicodeDecodeError, OSError):
                continue
            for mot in interdits:
                if mot in texte:
                    trouves.append(f"{chemin} : {mot}")
        self.assertEqual(trouves, [], "donnée personnelle dans un fichier d'un dépôt public")

    def test_une_migration_n_insere_pas_d_adresse_e_mail(self):
        motif = re.compile(r"^\s*(?!--).*\binsert\s+into\b.*", re.IGNORECASE)
        adresse = re.compile(r"'[^'\s@]+@[^'\s@]+\.[a-z]{2,}'", re.IGNORECASE)
        fautes = []
        for chemin in _fichiers_suivis():
            if not (chemin.startswith("migrations/") and chemin.endswith(".sql")):
                continue
            with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
                lignes = f.read().splitlines()
            for i, ligne in enumerate(lignes):
                if ligne.lstrip().startswith("--"):
                    continue
                bloc = " ".join(lignes[i:i + 4])
                if motif.match(ligne) and adresse.search(bloc) and "@exemple." not in bloc and "@example." not in bloc:
                    fautes.append(f"{chemin}:{i + 1}")
        self.assertEqual(fautes, [], "une migration publique contient une adresse e-mail réelle")


class TestFournisseursSansIdentifiant(unittest.TestCase):
    """Les adaptateurs ne mettent ni identifiant de compte ni adresse dans ce qu'ils envoient aux fournisseurs."""

    def test_adaptateurs_sans_identifiant(self):
        fautes = []
        for nom in sorted(os.listdir(os.path.join(RACINE, "core"))):
            if not (nom.startswith("adaptateur_") and nom.endswith(".py")):
                continue
            with open(os.path.join(RACINE, "core", nom), encoding="utf-8") as f:
                arbre = ast.parse(f.read())
            for n in ast.walk(arbre):
                if isinstance(n, ast.Name) and n.id in ("user_id", "email", "utilisateur"):
                    fautes.append(f"core/{nom}:{n.lineno} ({n.id})")
                if isinstance(n, ast.keyword) and n.arg in ("user", "safety_identifier", "metadata", "user_id"):
                    fautes.append(f"core/{nom}:{n.value.lineno} (paramètre {n.arg})")
        self.assertEqual(fautes, [], "un adaptateur de fournisseur d'IA reçoit un identifiant : voir docs/DONNEES_ET_SECURITE.md")


class TestPurgeCouvreLesTablesDeCompte(unittest.TestCase):
    def test_toute_table_de_compte_est_purgee_ou_en_cascade(self):
        couvertes = set()
        for chemin in ("core/purge_compte.py", "api/profiles.py", "api/agents.py"):
            couvertes |= _litteraux_chaines(chemin)
        couvertes |= set(TABLES_HORS_PURGE)

        creation = re.compile(r"create\s+table\s+(?:if\s+not\s+exists\s+)?(?:public\.)?(\w+)\s*\((.*?)\n\s*\)\s*;", re.IGNORECASE | re.DOTALL)
        manquantes = {}
        for chemin in sorted(_fichiers_suivis()):
            if not (chemin.startswith("migrations/") and chemin.endswith(".sql")):
                continue
            with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
                texte = "\n".join(l for l in f.read().splitlines() if not l.lstrip().startswith("--"))
            for table, corps in creation.findall(texte):
                for ligne in corps.splitlines():
                    m = re.match(r"\s*(\w+)\s+uuid\b(.*)", ligne, re.IGNORECASE)
                    if not m or not MOTIF_COLONNE_COMPTE.search(m.group(1)):
                        continue
                    reste = m.group(2).lower()
                    if "references auth.users" in reste and "on delete cascade" in reste:
                        continue
                    if table in couvertes:
                        continue
                    manquantes.setdefault(table, []).append(f"{m.group(1)} ({chemin})")
        self.assertEqual(
            manquantes, {},
            "table avec une colonne de compte, ni purgée dans core/purge_compte.py ni en ON DELETE CASCADE vers auth.users. "
            "Voir la règle de CLAUDE.md sur la suppression du compte.",
        )


if __name__ == "__main__":
    unittest.main()
