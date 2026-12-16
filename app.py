"""
app.py - Flask web interface for the text-based image search engine.

Run with:  python app.py, then open http://127.0.0.1:5000

Routes:
    /            search with vector or Boolean model and spelling suggestions
    /index       display the information extracted for each image
    /reindex     rebuild the index from the HTML pages
"""
import os

from flask import Flask, Response, abort, redirect, render_template, request, send_from_directory

from base_donnees import charger_asset
from indexation import DOSSIER_PAGES, EXTENSIONS_IMAGES, construire_index
from recherche import champs_trouves, charger_index, detecter_mode, rechercher

app = Flask(__name__)
index = charger_index()

NOMS_CHAMPS = {
    "nom_fichier": "file name",
    "alt": "ALT text",
    "legende": "caption",
    "texte_lien": "link text",
    "texte_proche": "nearby text",
    "titre_page": "page title",
}


@app.route("/")
def accueil():
    requete = request.args.get("q", "").strip()
    mode_demande = request.args.get("mode", "auto")
    mode = (mode_demande if mode_demande in ("vector", "boolean")
            else detecter_mode(requete))
    resultats, corrections = [], []
    if requete:
        mode_effectif = mode if mode_demande in ("vector", "boolean") else "auto"
        trouves, corrections = rechercher(requete, mode_effectif, index)
        for image, score, termes in trouves:
            description_parts = [
                image["champs"][champ].strip()
                for champ in ("alt", "legende")
                if image["champs"][champ].strip()
            ]
            description = " — ".join(description_parts)
            if not description:
                description = next(
                    (image["champs"][champ].strip()
                     for champ in ("texte_lien", "texte_proche", "nom_fichier")
                     if image["champs"][champ].strip()),
                    "",
                )
            resultats.append({
                "image": image,
                "score": score,
                "description": description,
                # {'readable term': ['ALT text', ...]}
                "explication": {index["formes"].get(t, t): [NOMS_CHAMPS[c] for c in champs]
                                for t, champs in champs_trouves(image, termes).items()},
            })
    nb_pages = len({img["page"] for img in index["images"]})
    return render_template("accueil.html", page="recherche", requete=requete, mode=mode,
                           resultats=resultats, corrections=corrections,
                           nb_images=index["nb_images"], nb_pages=nb_pages)


@app.route("/index")
def voir_index():
    return render_template("index.html", page="index", index=index, noms_champs=NOMS_CHAMPS)


@app.route("/reindex")
def reindexer():
    global index
    index = construire_index()
    return redirect("/index")


@app.route("/pages/<path:fichier>")
def pages(fichier):
    """Serve HTML pages from disk and image assets from SQLite."""
    if os.path.splitext(fichier)[1].lower() in EXTENSIONS_IMAGES:
        asset = charger_asset(fichier)
        if asset is None:
            abort(404)
        content_type, contenu = asset
        return Response(contenu, mimetype=content_type)
    return send_from_directory(DOSSIER_PAGES, fichier)


if __name__ == "__main__":
    app.run(debug=True)
