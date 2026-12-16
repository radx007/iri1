"""
recherche.py - PHASE 2: search for images using a text query.

Three parts:
  1. Automatic query correction (Levenshtein distance)
  2. Vector model: cosine similarity between the query and each image (TF-IDF)
  3. Boolean model: AND / OR / NOT operators, matching images without a score

Run in a console: python recherche.py "beach sunset"
"""
import math
import re
import sys

try:
    from spellchecker import SpellChecker
except ImportError:
    SpellChecker = None

from base_donnees import (
    base_contient_assets,
    charger_index as charger_index_sqlite,
)
from indexation import construire_index
from texte import mots, raciniser, termes


def charger_index():
    if not base_contient_assets():
        return construire_index()
    return charger_index_sqlite()


BOOLEAN_OPERATORS = ("AND", "OR", "NOT")
_SPELLCHECKERS = {}


def obtenir_spellchecker(index):
    """Build a spell checker once, limited to the vocabulary in the index."""
    vocabulaire = tuple(sorted(index["idf"]))
    cache_key = vocabulaire
    if cache_key in _SPELLCHECKERS:
        return _SPELLCHECKERS[cache_key]

    if SpellChecker is None:
        correcteur = None
    else:
        correcteur = SpellChecker(language="en", case_sensitive=False)
        correcteur.word_frequency.load_words(vocabulaire)
    _SPELLCHECKERS[cache_key] = correcteur
    return correcteur


def detecter_mode(requete):
    """Choose Boolean mode only when the query contains a complete operator."""
    if re.search(r"\b(" + "|".join(BOOLEAN_OPERATORS) + r")\b", requete, flags=re.IGNORECASE):
        return "boolean"
    return "vector"


# ----------------------------------------------------------------------
# 1) CORRECTION AUTOMATIQUE
# ----------------------------------------------------------------------
def levenshtein(a, b):
    """Return the minimum number of insertions, deletions, or substitutions."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            cout = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1,
                          d[i][j - 1] + 1,
                          d[i - 1][j - 1] + cout)
    return d[len(a)][len(b)]


def corriger_terme(terme, index):
    """Suggest a nearby indexed English term when the query term is unknown."""
    vocabulaire = index["idf"]
    if terme in vocabulaire:
        return terme

    correcteur = obtenir_spellchecker(index)
    candidats = set()
    if correcteur is not None:
        candidats.update(correcteur.candidates(terme) or [])
        candidats.update([correcteur.correction(terme)])
    seuil = 1 if len(terme) <= 4 else 2
    candidats.update(
        mot for mot in vocabulaire
        if abs(len(terme) - len(mot)) <= seuil
    )
    candidats = {c for c in candidats if c in vocabulaire}
    if not candidats:
        return terme

    proches = [(levenshtein(terme, candidat), candidat) for candidat in candidats]
    proches = [(distance, candidat) for distance, candidat in proches if distance <= seuil]
    if not proches:
        return terme

    proches.sort()
    if len(proches) > 1 and proches[0][0] == proches[1][0]:
        return terme
    return proches[0][1]


def corriger_requete(requete, index):
    """Correct each query word and return corrected terms and visible suggestions."""
    resultat, corrections = [], []
    for mot in mots(requete):
        terme = raciniser(mot)
        corrige = corriger_terme(terme, index)
        if corrige != terme:
            corrections.append((mot, index["formes"].get(corrige, corrige)))
        resultat.append(corrige)
    return resultat, corrections


# ----------------------------------------------------------------------
# 2) VECTOR MODEL (TF-IDF + cosine similarity)
# ----------------------------------------------------------------------
def recherche_vectorielle(termes_requete, index):
    """Return cosine similarity scores between the query and indexed images."""
    idf = index["idf"]
    # Query weight: query term frequency multiplied by IDF.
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
# 3) BOOLEAN MODEL (AND / OR / NOT)
# ----------------------------------------------------------------------
def recherche_booleenne(requete, index):
    """Evaluate queries such as beach AND sun or harbour NOT city."""
    toutes = {img["id"] for img in index["images"]}
    ensemble = None
    operateur = "AND"
    negation = False
    corrections = []

    for morceau in requete.split():
        operateur_morceau = morceau.upper()
        if operateur_morceau == "AND":
            operateur = "AND"
            continue
        if operateur_morceau == "OR":
            operateur = "OR"
            continue
        if operateur_morceau == "NOT":
            negation = True
            continue
        liste_termes, corr = corriger_requete(morceau, index)
        corrections += corr
        if not liste_termes:
            continue
        # Find images containing all terms in this query fragment.
        trouve = {img["id"] for img in index["images"]
                  if all(t in img["tf"] for t in liste_termes)}
        if negation:
            trouve = toutes - trouve
            negation = False
        if ensemble is None:
            ensemble = trouve
        elif operateur == "AND":
            ensemble = ensemble & trouve
        else:
            ensemble = ensemble | trouve
        operateur = "AND"

    if not ensemble:
        return [], corrections
    resultats = []
    for img in index["images"]:
        if img["id"] in ensemble:
            trouves = [t for t in termes(requete) if t in img["tf"]]
            resultats.append((img, 1.0, trouves))
    return resultats, corrections


# ----------------------------------------------------------------------
# Function called by the web interface.
# ----------------------------------------------------------------------
def rechercher(requete, mode, index):
    if mode == "auto":
        mode = detecter_mode(requete)
    if mode == "boolean":
        return recherche_booleenne(requete, index)
    termes_corriges, corrections = corriger_requete(requete, index)
    return recherche_vectorielle(termes_corriges, index), corrections


def champs_trouves(image, termes_trouves):
    """Return the indexed fields containing each matched term."""
    return {t: [champ for champ, texte in image["champs"].items() if t in termes(texte)]
            for t in termes_trouves}


if __name__ == "__main__":
    req = " ".join(sys.argv[1:]) or "beach"
    mode = detecter_mode(req)
    idx = charger_index()
    res, corr = rechercher(req, mode, idx)
    for tape, propose in corr:
        print(f"Spelling suggestion: {tape} -> {propose}")
    print(f"{mode.title()} model - {len(res)} result(s) for \"{req}\"")
    for image, score, trouves in res:
        print(f"  {score:.3f}  {image['src']:28} ({image['page']})  terms: {trouves}"
              f"  fields: {champs_trouves(image, trouves)}")
