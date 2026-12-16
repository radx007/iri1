"""
tests.py - Run every query from exemples.py and verify its results.

Run with: python tests.py
Each query reports PASS or FAIL, followed by a summary.
"""
import os
import sqlite3
from contextlib import closing

from exemples import toutes_les_requetes
from base_donnees import FICHIER_BASE, charger_asset
from indexation import construire_index
from recherche import charger_index, detecter_mode, rechercher


def verifier(ex, index):
    """Return any problems found for an example (an empty list means it passed)."""
    resultats, corrections = rechercher(ex["q"], ex["mode"], index)
    noms = [os.path.basename(image["src"]) for image, _, _ in resultats]
    problemes = []

    for nom in ex.get("attendu", []):
        if nom not in noms:
            problemes.append(f"{nom} should be in the results")
    for nom in ex.get("exclu", []):
        if nom in noms:
            problemes.append(f"{nom} should NOT be in the results")
    if ex.get("premier") and (not noms or noms[0] != ex["premier"]):
        problemes.append(f"{ex['premier']} should rank first (first = {noms[0] if noms else 'none'})")
    if ex.get("vide") and noms:
        problemes.append(f"expected no results, got: {noms}")
    proposes = [propose for _, propose in corrections]
    for mot in ex.get("correction", []):
        if mot not in proposes:
            problemes.append(f"expected spelling suggestion {mot!r} (suggestions: {proposes})")
    return noms, problemes


if __name__ == "__main__":
    index = construire_index()
    index_persistant = charger_index()
    if index_persistant != index:
        print("FAIL  SQLite round-trip changed the search index")
        raise SystemExit(1)
    print("PASS  SQLite round-trip preserves image records and search data")
    with closing(sqlite3.connect(FICHIER_BASE)) as connexion:
        assets = connexion.execute(
            "SELECT COUNT(*) FROM assets WHERE length(data) > 0"
        ).fetchone()[0]
        assets_attendus = len({image["src"] for image in index["images"]})
    if assets != assets_attendus:
        print(f"FAIL  SQLite contains {assets} image files; expected {assets_attendus}")
        raise SystemExit(1)
    print(f"PASS  SQLite stores all {assets} image files as binary data")
    from app import app
    image = index["images"][0]
    asset = charger_asset(image["src"])
    response = app.test_client().get(f"/pages/{image['src']}")
    if asset is None or response.status_code != 200 or response.data != asset[1]:
        print("FAIL  Flask did not serve the image stored in SQLite")
        raise SystemExit(1)
    print("PASS  Flask serves image bytes from SQLite")

    tests_detection = [
        ("beach sunset", "vector"),
        ("beach AND sunset", "boolean"),
        ("beach or mountain", "boolean"),
        ("mountain NOT beach", "boolean"),
    ]
    for requete, attendu in tests_detection:
        mode_detecte = detecter_mode(requete)
        if mode_detecte != attendu:
            print(f"FAIL  Automatic model detection: {requete}")
            raise SystemExit(1)
        resultats_auto, _ = rechercher(requete, "auto", index)
        resultats_explicit, _ = rechercher(requete, attendu, index)
        noms_auto = [os.path.basename(image["src"]) for image, _, _ in resultats_auto]
        noms_explicit = [os.path.basename(image["src"]) for image, _, _ in resultats_explicit]
        if noms_auto != noms_explicit:
            print(f"FAIL  Auto mode differs from explicit mode: {requete}")
            raise SystemExit(1)

    images_assurance = {
        os.path.basename(image["src"]): image
        for image in index["images"]
        if image["page"] == "assurance.html"
    }
    for nom in ("avocat_conseil.jpg", "avion.jpg"):
        if not images_assurance[nom]["champs"]["legende"]:
            print(f"FAIL  {nom} should have an indexed caption")
            raise SystemExit(1)
    for requete, attendu in (
        ("airline dispute lawyer", "avocat_conseil.jpg"),
        ("flight delay cancellation compensation", "avion.jpg"),
    ):
        resultats, _ = rechercher(requete, "vector", index)
        if not resultats or os.path.basename(resultats[0][0]["src"]) != attendu:
            premier = os.path.basename(resultats[0][0]["src"]) if resultats else "none"
            print(f"FAIL  {attendu} should rank first for {requete!r} (first = {premier})")
            raise SystemExit(1)

    exemples = toutes_les_requetes()
    nb_ok = 0
    for ex in exemples:
        noms, problemes = verifier(ex, index)
        nb_ok += not problemes
        print(f"{'PASS  ' if not problemes else 'FAIL  '} [{ex['mode']:9}] {ex['q']:28} -> {len(noms)} image(s)  {', '.join(noms[:4])}")
        for p in problemes:
            print("         !", p)
    print(f"\n{nb_ok}/{len(exemples)} tests passed")
