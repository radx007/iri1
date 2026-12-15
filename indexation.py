"""
indexation.py - PHASE 1 : INDEXATION textuelle des images.

On lit toutes les pages HTML du dossier pages/ et, pour chaque image, on
récupère le texte qui la décrit (cf. cours, chapitre I, §3.1 et §5.2) :

    - nom_fichier  : le nom du fichier dans <img src="..."> ("tour_eiffel.jpg")
    - alt          : l'attribut ALT de la balise <img>
    - legende      : le <figcaption> si l'image est dans une <figure>
    - texte_lien   : le texte d'un lien <a href="..."> qui pointe vers une image
    - texte_proche : le texte juste avant et juste après l'image
    - titre_page   : le <title> de la page "support"

Ensuite on construit le modèle vectoriel TF-IDF :
    tf(t, d)  = nombre de fois que le terme t apparaît dans la description d
    idf(t)    = log10( N / df(t) )   N = nb d'images, df = nb d'images contenant t
    poids     = tf * idf
Un mot présent dans toutes les images (idf = 0) ne sert à rien pour les distinguer,
un mot rare (idf élevé) est très discriminant.

Le résultat est enregistré dans index.json.
Lancement :  python indexation.py
"""
import json
import math
import os
from collections import Counter

from bs4 import BeautifulSoup

from texte import mots, termes

DOSSIER_PAGES = os.path.join(os.path.dirname(__file__), "pages")
FICHIER_INDEX = os.path.join(os.path.dirname(__file__), "index.json")

EXTENSIONS_IMAGES = (".jpg", ".jpeg", ".png", ".gif", ".webp")
BALISES_TEXTE = ["p", "h1", "h2", "h3", "li"]


def texte_autour(element):
    """Texte de la balise de texte juste avant + juste après l'élément."""
    avant = element.find_previous(BALISES_TEXTE)
    apres = element.find_next(BALISES_TEXTE)
    morceaux = [b.get_text(" ", strip=True) for b in (avant, apres) if b is not None]
    return " ".join(morceaux)


def nom_fichier(src):
    """'images/tour_eiffel.jpg' -> 'tour eiffel'."""
    nom = os.path.splitext(os.path.basename(src))[0]
    return nom.replace("_", " ").replace("-", " ")


def indexer_page(chemin):
    """Retourne la liste des images (avec leurs champs texte) d'une page HTML."""
    with open(chemin, encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    titre = soup.title.get_text(strip=True) if soup.title else ""
    page = os.path.basename(chemin)
    images = []

    # 1) Les balises <img src="..." alt="...">
    for img in soup.find_all("img"):
        src = img.get("src", "")
        ancre = img
        legende = ""
        figure = img.find_parent("figure")
        if figure is not None:
            ancre = figure
            cap = figure.find("figcaption")
            legende = cap.get_text(" ", strip=True) if cap else ""

        images.append({
            "page": page,
            "src": src,
            "champs": {
                "nom_fichier": nom_fichier(src),
                "alt": img.get("alt", ""),
                "legende": legende,
                "texte_lien": "",
                "texte_proche": texte_autour(ancre),
                "titre_page": titre,
            },
        })

    # 2) Les liens <a href="..."> qui pointent directement vers une image
    for lien in soup.find_all("a", href=True):
        href = lien["href"]
        if not href.lower().endswith(EXTENSIONS_IMAGES):
            continue
        ancre = lien.parent if lien.parent.name in BALISES_TEXTE else lien
        images.append({
            "page": page,
            "src": href,
            "champs": {
                "nom_fichier": nom_fichier(href),
                "alt": "",
                "legende": "",
                "texte_lien": lien.get_text(" ", strip=True),
                "texte_proche": texte_autour(ancre),
                "titre_page": titre,
            },
        })
    return images


def construire_index():
    # --- Étape 1 : extraire le texte de toutes les images de toutes les pages
    images = []
    for fichier in sorted(os.listdir(DOSSIER_PAGES)):
        if fichier.endswith(".html"):
            images.extend(indexer_page(os.path.join(DOSSIER_PAGES, fichier)))

    # --- Étape 2 : tf = nombre d'occurrences de chaque terme dans la description
    formes = {}  # terme racinisé -> mot lisible (pour afficher la correction)
    for i, image in enumerate(images):
        image["id"] = i
        tout_le_texte = " ".join(image["champs"].values())
        image["tf"] = dict(Counter(termes(tout_le_texte)))
        for m in mots(tout_le_texte):
            formes.setdefault(termes(m)[0], m)

    # --- Étape 3 : idf = log10(N / df)
    N = len(images)
    df = Counter()
    for image in images:
        df.update(image["tf"].keys())          # chaque terme compté 1 fois par image
    idf = {t: math.log10(N / n) for t, n in df.items()}

    # --- Étape 4 : poids tf*idf et norme du vecteur (pour le cosinus)
    for image in images:
        image["poids"] = {t: tf * idf[t] for t, tf in image["tf"].items()}
        image["norme"] = math.sqrt(sum(p * p for p in image["poids"].values()))

    index = {"nb_images": N, "idf": idf, "formes": formes, "images": images}
    with open(FICHIER_INDEX, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    return index


if __name__ == "__main__":
    index = construire_index()
    print(f"{index['nb_images']} images indexées, {len(index['idf'])} termes différents.")
    print("Index enregistré dans", FICHIER_INDEX)
