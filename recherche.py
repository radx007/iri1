"""
recherche.py - PHASE 2 : RECHERCHE d'images à partir d'une requête texte.

Trois parties :
  1. Correction automatique de la requête (distance de Levenshtein)
  2. Modèle vectoriel : score = cosinus entre la requête et chaque image (TF-IDF)
  3. Modèle booléen  : opérateurs ET / OU / NON, réponse oui/non sans score

Test en console :  python recherche.py "plage soleil"
"""
import json
import math
import os
import sys

from indexation import FICHIER_INDEX, construire_index
from texte import mots, raciniser, termes


def charger_index():
    if not os.path.exists(FICHIER_INDEX):   # premier lancement : on indexe
        return construire_index()
    with open(FICHIER_INDEX, encoding="utf-8") as f:
        return json.load(f)


# ----------------------------------------------------------------------
# 1) CORRECTION AUTOMATIQUE
# ----------------------------------------------------------------------
def levenshtein(a, b):
    """Nombre minimum de modifications (ajout, suppression, remplacement d'une
    lettre) pour passer du mot a au mot b.  ex : 'chamo' -> 'chameau' = 2.
    Programmation dynamique : d[i][j] = distance entre a[:i] et b[:j]."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i                      # i suppressions
    for j in range(len(b) + 1):
        d[0][j] = j                      # j ajouts
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cout = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1,          # suppression
                          d[i][j - 1] + 1,          # ajout
                          d[i - 1][j - 1] + cout)   # remplacement
    return d[len(a)][len(b)]


def corriger_terme(terme, index):
    """Si le terme n'existe pas dans le vocabulaire de l'index, on le remplace
    par le terme le plus proche (distance <= 1 pour un mot court, <= 2 sinon).
    Retourne le terme (corrigé ou non)."""
    vocabulaire = index["idf"]
    if terme in vocabulaire:
        return terme
    seuil = 1 if len(terme) <= 4 else 2
    meilleur, meilleure_distance = terme, seuil + 1
    for mot in vocabulaire:
        dist = levenshtein(terme, mot)
        if dist < meilleure_distance:
            meilleur, meilleure_distance = mot, dist
    return meilleur


def corriger_requete(requete, index):
    """Corrige chaque mot de la requête. Retourne (termes corrigés, corrections)
    où corrections = [(mot tapé, mot proposé), ...] pour l'affichage."""
    resultat, corrections = [], []
    for mot in mots(requete):
        terme = raciniser(mot)
        corrige = corriger_terme(terme, index)
        if corrige != terme:
            corrections.append((mot, index["formes"].get(corrige, corrige)))
        resultat.append(corrige)
    return resultat, corrections


# ----------------------------------------------------------------------
# 2) MODÈLE VECTORIEL (TF-IDF + cosinus)
# ----------------------------------------------------------------------
def recherche_vectorielle(termes_requete, index):
    """cos(q, d) = (q . d) / (|q| * |d|)  ->  entre 0 (rien en commun) et 1."""
    idf = index["idf"]
    # vecteur de la requête : tf (nb de fois que le mot est tapé) * idf
    q = {}
    for t in termes_requete:
        if t in idf:
            q[t] = q.get(t, 0) + idf[t]
    norme_q = math.sqrt(sum(p * p for p in q.values()))
    if norme_q == 0:
        return []

    resultats = []
    for image in index["images"]:
        produit = sum(poids * image["poids"].get(t, 0) for t, poids in q.items())
        if produit > 0:
            score = produit / (norme_q * image["norme"])
            trouves = [t for t in q if t in image["tf"]]
            resultats.append((image, score, trouves))
    resultats.sort(key=lambda r: r[1], reverse=True)
    return resultats


# ----------------------------------------------------------------------
# 3) MODÈLE BOOLÉEN (ET / OU / NON)
# ----------------------------------------------------------------------
def recherche_booleenne(requete, index):
    """Requête du type :  plage ET soleil   |   avocat NON cabinet   |   port OU voile
    Les opérateurs s'écrivent en MAJUSCULES. Entre deux mots sans opérateur : ET.
    Évaluation de gauche à droite. Retourne (résultats, corrections)."""
    toutes = {img["id"] for img in index["images"]}
    ensemble = None          # ensemble des images qui vérifient la requête
    operateur = "ET"
    negation = False
    corrections = []

    for morceau in requete.split():
        if morceau in ("ET", "OU"):
            operateur = morceau
            continue
        if morceau == "NON":
            negation = True
            continue
        liste_termes, corr = corriger_requete(morceau, index)
        corrections += corr
        if not liste_termes:            # mot vide ("le", "de"...) : ignoré
            continue
        # images qui contiennent tous les termes de ce mot
        trouve = {img["id"] for img in index["images"]
                  if all(t in img["tf"] for t in liste_termes)}
        if negation:
            trouve = toutes - trouve    # NON = complément
            negation = False
        if ensemble is None:
            ensemble = trouve
        elif operateur == "ET":
            ensemble = ensemble & trouve   # intersection
        else:
            ensemble = ensemble | trouve   # union
        operateur = "ET"

    if not ensemble:
        return [], corrections
    resultats = []
    for img in index["images"]:
        if img["id"] in ensemble:
            trouves = [t for t in termes(requete) if t in img["tf"]]
            resultats.append((img, 1.0, trouves))   # booléen : pas de degré de pertinence
    return resultats, corrections


# ----------------------------------------------------------------------
# Fonction appelée par l'interface
# ----------------------------------------------------------------------
def rechercher(requete, mode, index):
    if mode == "booleen":
        return recherche_booleenne(requete, index)
    termes_corriges, corrections = corriger_requete(requete, index)
    return recherche_vectorielle(termes_corriges, index), corrections


def champs_trouves(image, termes_trouves):
    """Pour chaque terme trouvé : dans quels champs (alt, nom de fichier...) il est.
    ex : {'plage': ['alt', 'titre_page']}"""
    return {t: [champ for champ, texte in image["champs"].items() if t in termes(texte)]
            for t in termes_trouves}


if __name__ == "__main__":
    req = " ".join(sys.argv[1:]) or "plage"
    mode = "booleen" if any(op in req.split() for op in ("ET", "OU", "NON")) else "vectoriel"
    idx = charger_index()
    res, corr = rechercher(req, mode, idx)
    for tape, propose in corr:
        print(f"Correction : {tape} -> {propose}")
    print(f"Modèle {mode} - {len(res)} résultat(s) pour « {req} »")
    for image, score, trouves in res:
        print(f"  {score:.3f}  {image['src']:28} ({image['page']})  termes: {trouves}"
              f"  champs: {champs_trouves(image, trouves)}")
