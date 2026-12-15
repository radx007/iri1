"""
tests.py - Lance toutes les requêtes de exemples.py et vérifie les résultats.

Lancement :  python tests.py
Chaque ligne affiche OK ou ÉCHEC, puis un bilan à la fin.
"""
import os

from exemples import toutes_les_requetes
from indexation import construire_index
from recherche import rechercher


def verifier(ex, index):
    """Retourne la liste des problèmes trouvés pour un exemple (vide = OK)."""
    resultats, corrections = rechercher(ex["q"], ex["mode"], index)
    noms = [os.path.basename(image["src"]) for image, _, _ in resultats]
    problemes = []

    for nom in ex.get("attendu", []):
        if nom not in noms:
            problemes.append(f"{nom} devrait être dans les résultats")
    for nom in ex.get("exclu", []):
        if nom in noms:
            problemes.append(f"{nom} ne devrait PAS être dans les résultats")
    if ex.get("premier") and (not noms or noms[0] != ex["premier"]):
        problemes.append(f"{ex['premier']} devrait être 1er (1er = {noms[0] if noms else 'rien'})")
    if ex.get("vide") and noms:
        problemes.append(f"aucun résultat attendu, obtenu : {noms}")
    proposes = [propose for _, propose in corrections]
    for mot in ex.get("correction", []):
        if mot not in proposes:
            problemes.append(f"la correction devrait proposer « {mot} » (proposé : {proposes})")
    return noms, problemes


if __name__ == "__main__":
    index = construire_index()      # on ré-indexe pour tester l'état actuel des pages
    exemples = toutes_les_requetes()
    nb_ok = 0
    for ex in exemples:
        noms, problemes = verifier(ex, index)
        nb_ok += not problemes
        print(f"{'OK    ' if not problemes else 'ÉCHEC '} [{ex['mode']:9}] {ex['q']:22} -> {len(noms)} image(s)  {', '.join(noms[:4])}")
        for p in problemes:
            print("         !", p)
    print(f"\n{nb_ok}/{len(exemples)} tests réussis")
