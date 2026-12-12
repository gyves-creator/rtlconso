"""Rappels de produits : données ouvertes RappelConso (DGCCRF, DGAL, DGEC, DGPR), source officielle prioritaire.

Dans config.yaml, un flux s'écrit « rappelconso: » (tous les rappels) ou « rappelconso:Alimentation » (une catégorie).
Chaque fiche devient une « dépêche » dont le résumé et le texte reprennent les champs officiels de la fiche :
le robot n'a donc pas besoin de deviner les lots, le motif ni la conduite à tenir.
"""
import re
from datetime import datetime, timezone

import requests

from .util import USER_AGENT

API = "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/rappelconso-v2-gtin-espaces/records"

# Noms des champs de la V2 (avec des variantes, au cas où le jeu de données évolue)
CHAMPS = {
    "produit": ["libelle", "nom_de_la_marque_du_produit", "noms_des_modeles_ou_references"],
    "marque": ["marque_produit", "nom_de_la_marque_du_produit"],
    "references": ["modeles_ou_references", "noms_des_modeles_ou_references"],
    "lots": ["identification_produits", "identification_des_produits"],
    "categorie": ["categorie_produit", "categorie_de_produit"],
    "sous_categorie": ["sous_categorie_produit", "sous_categorie_de_produit"],
    "distributeurs": ["distributeurs"],
    "zone": ["zone_geographique_de_vente"],
    "periode": ["date_debut_commercialisation", "date_de_debut_fin_de_commercialisation"],
    "fin_periode": ["date_fin_commercialisation"],
    "motif": ["motif_rappel", "motif_du_rappel"],
    "risques": ["risques_encourus", "risques_encourus_par_le_consommateur"],
    "preconisations": ["preconisations_sanitaires"],
    "conduite": ["conduites_a_tenir_par_le_consommateur"],
    "compensation": ["modalites_de_compensation"],
    "fin_procedure": ["date_de_fin_de_la_procedure_de_rappel"],
    "lien": ["lien_vers_la_fiche_rappel"],
    "date": ["date_publication", "date_de_publication"],
    "fiche": ["numero_fiche", "reference_fiche"],
}

LIBELLES = [("produit", "Produit"), ("marque", "Marque"), ("references", "Modèles ou références"), ("lots", "Lots et identification"),
            ("categorie", "Catégorie"), ("sous_categorie", "Sous-catégorie"), ("distributeurs", "Distributeurs"),
            ("zone", "Zone de vente"), ("periode", "Début de commercialisation"), ("fin_periode", "Fin de commercialisation"),
            ("motif", "Motif du rappel"), ("risques", "Risques"), ("preconisations", "Préconisations sanitaires"),
            ("conduite", "Conduite à tenir"), ("compensation", "Modalités de compensation"),
            ("fin_procedure", "Fin de la procédure de rappel")]


def _val(fiche, cle):
    for nom in CHAMPS[cle]:
        v = fiche.get(nom)
        if v:
            if isinstance(v, list):
                v = ", ".join(str(x) for x in v if x)
            return re.sub(r"\s*\|\s*", ", ", str(v)).strip()
    return ""


def _date(v):
    try:
        d = datetime.fromisoformat(v.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def lire_rappels(categorie="", timeout=20, nombre=60):
    params = {"limit": min(nombre, 100), "order_by": "date_publication desc"}
    if categorie:
        params["where"] = f'categorie_produit="{categorie}"'
    r = requests.get(API, params=params, headers={"User-Agent": USER_AGENT}, timeout=timeout)
    r.raise_for_status()
    vus, depeches = set(), []
    for f in r.json().get("results", []):
        cle = _val(f, "fiche") or _val(f, "lien")
        if cle in vus:   # une fiche peut apparaître une fois par code-barres
            continue
        vus.add(cle)
        produit, marque = _val(f, "produit"), _val(f, "marque")
        if not produit:
            continue
        titre = f"Rappel : {produit}" + (f" ({marque})" if marque and marque.lower() not in produit.lower() else "")
        texte = "\n".join(f"{lib} : {_val(f, c)}" for c, lib in LIBELLES if _val(f, c))
        depeches.append({
            "titre": titre,
            "resume": (f"{_val(f, 'motif')} {_val(f, 'risques')}").strip()[:600],
            "texte": "Fiche officielle RappelConso.\n" + texte,
            "lien": _val(f, "lien") or "https://rappel.conso.gouv.fr/",
            "date": _date(_val(f, "date")),
            "media": "RappelConso (gouvernement)",
            "officiel": True,
        })
    return depeches
