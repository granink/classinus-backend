"""
Interrupteur de Higgsfield (17/12/2026, demande de Bourama : pas en usage, à rallumer vite).

Ligne `higgsfield_actif` de la table parametres_outils. 'true' : en service. Sinon (ou absente) :
aucune génération n'est lancée et aucun suivi ne tourne. Effet immédiat, sans redéploiement.
"""
import logging


def higgsfield_actif() -> bool:
    try:
        from api.auth import supabase

        res = supabase.table("parametres_outils").select("valeur").eq("cle", "higgsfield_actif").limit(1).execute()
    except Exception as e:
        logging.error(f"ERREUR SUPABASE (lecture higgsfield_actif) : {e}")
        return False
    return bool(res.data) and str(res.data[0]["valeur"]).strip().strip('"').lower() == "true"
