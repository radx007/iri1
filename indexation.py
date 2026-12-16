"""
indexation.py - PHASE 1: text-based image indexing.

Read every HTML page in pages/ and extract the text associated with each image:

    - filename      : the filename in <img src="...">
    - alt           : the image's ALT text
    - caption       : the <figcaption> inside a <figure>
    - link text     : text from an <a href="..."> pointing to an image
    - nearby text   : the text immediately before and after the image
    - page title    : the page's <title>, used as supporting context

Build a field-weighted TF-IDF vector model:
    weighted tf = term frequency × the weight of the field where it appears
    idf(t)       = log10(N / df(t)); N is the number of images, df is the image count
    weight       = weighted tf × idf
A term present in every image (idf = 0) cannot distinguish results; a rare term
(high idf) is more discriminating.

The index is saved to images.db.
Run with: python indexation.py
"""
import math
import mimetypes
import os
from collections import Counter

from bs4 import BeautifulSoup

from base_donnees import FICHIER_BASE, enregistrer_index
from texte import mots, termes

DOSSIER_PAGES = os.path.join(os.path.dirname(__file__), "pages")
EXTENSIONS_IMAGES = (".jpg", ".jpeg", ".png", ".gif", ".webp")
BALISES_TEXTE = ["p", "h1", "h2", "h3", "li"]
POIDS_CHAMPS = {
    "alt": 4.0,
    "legende": 4.0,
    "nom_fichier": 2.0,
    "texte_lien": 2.0,
    "texte_proche": 1.0,
    "titre_page": 0.25,
}


def texte_autour(element):
    """Return text from the nearest text elements before and after an image."""
    avant = element.find_previous(BALISES_TEXTE)
    apres = element.find_next(BALISES_TEXTE)
    morceaux = [b.get_text(" ", strip=True) for b in (avant, apres) if b is not None]
    return " ".join(morceaux)


def nom_fichier(src):
    """Convert an image path such as images/eiffel_tower.jpg to searchable words."""
    nom = os.path.splitext(os.path.basename(src))[0]
    return nom.replace("_", " ").replace("-", " ")


def indexer_page(chemin):
    """Extract images and their text fields from one HTML page."""
    with open(chemin, encoding="utf-8") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    titre = soup.title.get_text(strip=True) if soup.title else ""
    page = os.path.basename(chemin)
    images = []

    # 1) Images displayed with <img src="..." alt="...">.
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

    # 2) Links that point directly to image files.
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
    # --- Step 1: extract text for images across all pages.
    images = []
    for fichier in sorted(os.listdir(DOSSIER_PAGES)):
        if fichier.endswith(".html"):
            images.extend(indexer_page(os.path.join(DOSSIER_PAGES, fichier)))

    # --- Step 2: index the text and calculate field-weighted term frequencies.
    formes = {}
    frequences_ponderees = []
    for i, image in enumerate(images):
        image["id"] = i
        tout_le_texte = " ".join(image["champs"].values())
        image["tf"] = dict(Counter(termes(tout_le_texte)))
        tf_pondere = Counter()
        for champ, texte in image["champs"].items():
            tf_champ = Counter(termes(texte))
            for terme, frequence in tf_champ.items():
                tf_pondere[terme] += frequence * POIDS_CHAMPS[champ]
        frequences_ponderees.append(tf_pondere)
        for m in mots(tout_le_texte):
            terme = termes(m)[0]
            formes.setdefault(terme, terme)

    # --- Step 3: idf = log10(N / df).
    N = len(images)
    df = Counter()
    for image in images:
        df.update(image["tf"].keys())
    idf = {t: math.log10(N / n) for t, n in df.items()}

    # --- Step 4: calculate field-weighted TF-IDF scores and vector norms.
    for image, tf_pondere in zip(images, frequences_ponderees):
        image["poids"] = {t: tf * idf[t] for t, tf in tf_pondere.items()}
        image["norme"] = math.sqrt(sum(p * p for p in image["poids"].values()))

    index = {
        "nb_images": N,
        "idf": idf,
        "formes": formes,
        "poids_champs": POIDS_CHAMPS,
        "images": images,
    }
    assets = {}
    dossier_racine = os.path.realpath(DOSSIER_PAGES)
    for image in images:
        src = image["src"]
        chemin = os.path.realpath(os.path.join(DOSSIER_PAGES, src))
        if os.path.commonpath((dossier_racine, chemin)) != dossier_racine:
            raise ValueError(f"Image path is outside the pages directory: {src}")
        if src not in assets:
            with open(chemin, "rb") as fichier:
                contenu = fichier.read()
            content_type = mimetypes.guess_type(src)[0] or "application/octet-stream"
            assets[src] = (content_type, contenu)

    enregistrer_index(index, assets)
    return index


if __name__ == "__main__":
    index = construire_index()
    print(f"Indexed {index['nb_images']} images and {len(index['idf'])} unique terms.")
    print("SQLite index saved to", FICHIER_BASE)
