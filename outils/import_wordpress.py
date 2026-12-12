"""Copie mot pour mot des pages et articles de l'ancien WordPress de rtlconso.fr.

Lancé une seule fois par GitHub Actions (workflow « Import de l'ancien site ») :  python outils/import_wordpress.py
Pour chaque page : même adresse, même title, même meta description (aucune si Yoast n'en avait pas), même H1,
même texte. Seuls changent le design et ce qui n'est pas du texte éditorial (encadré auteur, blocs publicitaires,
scripts, boutons d'affiliation).
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests
import yaml
from bs4 import BeautifulSoup

RACINE = Path(__file__).resolve().parent.parent
SITE = "https://rtlconso.fr"
UA = {"User-Agent": "Mozilla/5.0 (compatible; RtlConsoImport/1.0)"}
GUIDES = RACINE / "content" / "guides"
ARCHIVES = RACINE / "archives-wordpress"

PAGES_CREDIT = {"/rachat-de-credit-conso/", "/rachat-de-credit-immobilier/"}
PAGES_SITE = {"/mentions-legales/", "/politique-de-confidentialite/", "/redacteurs/"}
# éléments retirés : encadré auteur, publicités, scripts, éléments de boutique ou d'affiliation
A_RETIRER = (".abh_box, script, noscript, style, ins.adsbygoogle, .code-block, .adsbygoogle, iframe[src*='doubleclick'], "
             ".wp-block-buttons, a.button[rel*='sponsored'], .aawp, .lasso-container, .affiliate, form")


def lister(type_):
    tout, page = [], 1
    while True:
        r = requests.get(f"{SITE}/wp-json/wp/v2/{type_}", headers=UA, timeout=30,
                         params={"per_page": 100, "page": page, "_fields": "link,date_gmt,modified_gmt,type,status"})
        if r.status_code == 400:
            break
        r.raise_for_status()
        lot = r.json()
        if not lot:
            break
        tout += lot
        page += 1
    return tout


def extraire(url):
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    r.encoding = "utf-8"
    s = BeautifulSoup(r.text, "html.parser")
    titre = s.title.get_text() if s.title else ""
    desc = s.find("meta", attrs={"name": "description"})
    h1 = s.find_all("h1")
    og = s.find("meta", attrs={"property": "og:image"})
    contenu = s.select_one(".entry-content")
    if contenu:
        for el in contenu.select(A_RETIRER):
            el.decompose()
        html = contenu.decode_contents().strip()
        html = re.sub(r"\n\s*\n+", "\n", html)
    else:
        html = ""
    return {
        "titre": titre,
        "description": desc["content"] if desc and desc.get("content") is not None else "",
        "h1": h1[0].get_text(" ", strip=True) if h1 else "",
        "nb_h1": len(h1),
        "image": og["content"] if og and og.get("content") else "",
        "html": html,
        "brut": r.text,
    }


def nom_fichier(chemin):
    return (chemin.strip("/").replace("/", "-") or "accueil") + ".md"


def ecrire_md(f, entete, corps):
    f.write_text("---\n" + yaml.safe_dump(entete, allow_unicode=True, sort_keys=False, width=1000) + "---\n" + corps + "\n",
                 encoding="utf-8")


def main():
    GUIDES.mkdir(parents=True, exist_ok=True)
    ARCHIVES.mkdir(parents=True, exist_ok=True)
    elements = lister("pages") + lister("posts")
    print(f"{len(elements)} pages et articles publiés")
    bilan = []
    for el in elements:
        if el.get("status", "publish") != "publish":
            continue
        chemin = urlparse(el["link"]).path
        try:
            x = extraire(el["link"])
        except Exception as exc:
            print(f"✗ {chemin} : {exc}")
            bilan.append({"url": chemin, "erreur": str(exc)})
            continue
        (ARCHIVES / (nom_fichier(chemin)[:-3] + ".html")).write_text(x["brut"], encoding="utf-8")
        date = (el.get("date_gmt") or "2023-10-01T00:00:00") + "+00:00"
        maj = (el.get("modified_gmt") or el.get("date_gmt") or "") + "+00:00"
        if chemin == "/":
            # texte de l'ancien accueil, gardé en bas du nouvel accueil
            ecrire_md(RACINE / "content" / "accueil-texte.md",
                      {"titre": x["h1"] or "Rachat de crédit : conseils", "format": "html", "origine": "wordpress",
                       "titre_exact_ancien": x["titre"], "description_ancienne": x["description"]}, x["html"])
            bilan.append({"url": chemin, "titre": x["titre"], "accueil": True})
            continue
        if chemin == "/actualite/":
            # ancienne page « Actualité » : même adresse, title, description et H1 ; elle affiche la liste des actualités
            (RACINE / "state" / "ancienne_actualite.json").write_text(json.dumps(
                {"url": chemin, "titre_exact": x["titre"], "description": x["description"], "h1": x["h1"], "html": x["html"]},
                ensure_ascii=False, indent=1), encoding="utf-8")
            bilan.append({"url": chemin, "titre": x["titre"]})
            continue
        rubrique = "credit" if chemin in PAGES_CREDIT else "le-site" if chemin in PAGES_SITE else "dossiers"
        entete = {
            "titre": x["h1"] or x["titre"],
            "titre_exact": x["titre"],
            "h1": x["h1"] or x["titre"],
            "url": chemin,
            "rubrique": rubrique,
            "date": date,
            "maj": maj if maj != date else None,
            "format": "html",
            "origine": "wordpress",
            "description": x["description"],
        }
        if x["image"]:
            entete["image"] = urlparse(x["image"]).path if x["image"].startswith(SITE) else x["image"]
            if entete["image"].split("/")[-1].rsplit("-", 1)[0] in x["html"]:
                entete["figure"] = False   # l'image est déjà dans le texte
        entete = {k: v for k, v in entete.items() if v is not None}
        ecrire_md(GUIDES / nom_fichier(chemin), entete, x["html"])
        bilan.append({"url": chemin, "titre": x["titre"], "description": bool(x["description"]), "h1": x["nb_h1"],
                      "mots": len(re.sub(r"<[^>]+>", " ", x["html"]).split())})
        print(f"✓ {chemin}")
    (RACINE / "legacy").mkdir(exist_ok=True)
    for f in ("ads.txt",):
        r = requests.get(f"{SITE}/{f}", headers=UA, timeout=30)
        if r.ok:
            (RACINE / "legacy" / f).write_text(r.text, encoding="utf-8")
    (RACINE / "state" / "import_wordpress.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf-8")
    erreurs = [b for b in bilan if "erreur" in b]
    print(f"Terminé : {len(bilan) - len(erreurs)} pages copiées, {len(erreurs)} erreurs")
    sys.exit(1 if erreurs else 0)


if __name__ == "__main__":
    main()
