"""
app.py - Interface web du moteur de recherche textuelle (Flask).

Lancement :  python app.py   puis ouvrir http://127.0.0.1:5000

Pages :
    /            recherche (modèle vectoriel ou booléen) + correction automatique
                 + les exemples de exemples.py, cliquables
    /index       affiche le contenu de l'index (ce qui a été extrait de chaque image)
    /reindexer   relance l'indexation des pages HTML
"""
from flask import Flask, redirect, render_template, request, send_from_directory

from exemples import EXEMPLES, toutes_les_requetes
from indexation import DOSSIER_PAGES, construire_index
from recherche import champs_trouves, charger_index, rechercher

app = Flask(__name__)
index = charger_index()

NOMS_CHAMPS = {
    "nom_fichier": "nom du fichier",
    "alt": "attribut ALT",
    "legende": "légende",
    "texte_lien": "texte du lien",
    "texte_proche": "texte proche",
    "titre_page": "titre de la page",
}


@app.route("/")
def accueil():
    requete = request.args.get("q", "").strip()
    mode = request.args.get("mode", "vectoriel")
    resultats, corrections = [], []
    if requete:
        trouves, corrections = rechercher(requete, mode, index)
        for image, score, termes in trouves:
            resultats.append({
                "image": image,
                "score": score,
                # {'mot lisible': ['attribut ALT', ...]}
                "explication": {index["formes"].get(t, t): [NOMS_CHAMPS[c] for c in champs]
                                for t, champs in champs_trouves(image, termes).items()},
            })
    # si la requête est un des exemples, on affiche ce qu'elle démontre
    demo = next((ex["montre"] for ex in toutes_les_requetes()
                 if ex["q"] == requete and ex["mode"] == mode), None)
    nb_pages = len({img["page"] for img in index["images"]})
    return render_template("accueil.html", page="recherche", requete=requete, mode=mode,
                           resultats=resultats, corrections=corrections, demo=demo,
                           exemples=EXEMPLES, nb_images=index["nb_images"], nb_pages=nb_pages)


@app.route("/index")
def voir_index():
    return render_template("index.html", page="index", index=index, noms_champs=NOMS_CHAMPS)


@app.route("/reindexer")
def reindexer():
    global index
    index = construire_index()
    return redirect("/index")


@app.route("/pages/<path:fichier>")
def pages(fichier):
    """Sert les pages HTML du site et leurs images."""
    return send_from_directory(DOSSIER_PAGES, fichier)


if __name__ == "__main__":
    app.run(debug=True)
