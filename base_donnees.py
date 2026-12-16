"""SQLite persistence for the image search index."""
import json
import os
import sqlite3
from contextlib import closing


FICHIER_BASE = os.path.join(os.path.dirname(__file__), "images.db")

CHAMPS_IMAGE = (
    "nom_fichier",
    "alt",
    "legende",
    "texte_lien",
    "texte_proche",
    "titre_page",
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS assets (
    src TEXT PRIMARY KEY,
    content_type TEXT NOT NULL,
    data BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS images (
    id INTEGER PRIMARY KEY,
    page TEXT NOT NULL,
    src TEXT NOT NULL REFERENCES assets(src),
    nom_fichier TEXT NOT NULL,
    alt TEXT NOT NULL,
    legende TEXT NOT NULL,
    texte_lien TEXT NOT NULL,
    texte_proche TEXT NOT NULL,
    titre_page TEXT NOT NULL,
    norme REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS terms (
    term TEXT PRIMARY KEY,
    idf REAL NOT NULL,
    form TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS image_terms (
    image_id INTEGER NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    term TEXT NOT NULL REFERENCES terms(term) ON DELETE CASCADE,
    frequency INTEGER NOT NULL,
    weight REAL NOT NULL,
    PRIMARY KEY (image_id, term)
);
CREATE INDEX IF NOT EXISTS image_terms_term_idx ON image_terms(term);
"""


def enregistrer_index(index, assets):
    """Replace the SQLite index in one transaction."""
    with closing(sqlite3.connect(FICHIER_BASE)) as connexion:
        connexion.execute("PRAGMA foreign_keys = ON")
        connexion.executescript(SCHEMA)
        with connexion:
            connexion.execute("DELETE FROM image_terms")
            connexion.execute("DELETE FROM images")
            connexion.execute("DELETE FROM terms")
            connexion.execute("DELETE FROM metadata")
            connexion.execute("DELETE FROM assets")

            connexion.executemany(
                "INSERT INTO metadata (key, value) VALUES (?, ?)",
                (
                    ("nb_images", str(index["nb_images"])),
                    ("poids_champs", json.dumps(index["poids_champs"])),
                ),
            )
            connexion.executemany(
                "INSERT INTO assets (src, content_type, data) VALUES (?, ?, ?)",
                (
                    (src, content_type, data)
                    for src, (content_type, data) in assets.items()
                ),
            )
            connexion.executemany(
                "INSERT INTO terms (term, idf, form) VALUES (?, ?, ?)",
                (
                    (term, idf, index["formes"].get(term, term))
                    for term, idf in index["idf"].items()
                ),
            )

            images_a_enregistrer = []
            termes_a_enregistrer = []
            for image in index["images"]:
                champs = image["champs"]
                images_a_enregistrer.append((
                    image["id"],
                    image["page"],
                    image["src"],
                    *(champs.get(champ, "") for champ in CHAMPS_IMAGE),
                    image["norme"],
                ))
                termes_a_enregistrer.extend(
                    (image["id"], term, frequency, image["poids"].get(term, 0.0))
                    for term, frequency in image["tf"].items()
                )

            connexion.executemany(
                """INSERT INTO images
                   (id, page, src, nom_fichier, alt, legende, texte_lien,
                    texte_proche, titre_page, norme)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                images_a_enregistrer,
            )
            connexion.executemany(
                """INSERT INTO image_terms (image_id, term, frequency, weight)
                   VALUES (?, ?, ?, ?)""",
                termes_a_enregistrer,
            )


def charger_index():
    """Load SQLite rows into the dictionary shape used by the search engine."""
    with closing(sqlite3.connect(FICHIER_BASE)) as connexion:
        connexion.row_factory = sqlite3.Row
        metadata = {
            row["key"]: row["value"]
            for row in connexion.execute("SELECT key, value FROM metadata")
        }
        if not metadata:
            raise RuntimeError(
                "The SQLite image index is empty. Rebuild it with python indexation.py."
            )

        idf = {}
        formes = {}
        for row in connexion.execute("SELECT term, idf, form FROM terms"):
            idf[row["term"]] = row["idf"]
            formes[row["term"]] = row["form"]

        termes_par_image = {}
        for row in connexion.execute(
            "SELECT image_id, term, frequency, weight FROM image_terms"
        ):
            tf, poids = termes_par_image.setdefault(row["image_id"], ({}, {}))
            tf[row["term"]] = row["frequency"]
            poids[row["term"]] = row["weight"]

        images = []
        for row in connexion.execute(
            """SELECT id, page, src, nom_fichier, alt, legende, texte_lien,
                      texte_proche, titre_page, norme
               FROM images ORDER BY id"""
        ):
            tf, poids = termes_par_image.get(row["id"], ({}, {}))
            images.append({
                "id": row["id"],
                "page": row["page"],
                "src": row["src"],
                "champs": {
                    champ: row[champ]
                    for champ in CHAMPS_IMAGE
                },
                "tf": tf,
                "poids": poids,
                "norme": row["norme"],
            })

    return {
        "nb_images": int(metadata["nb_images"]),
        "idf": idf,
        "formes": formes,
        "poids_champs": json.loads(metadata["poids_champs"]),
        "images": images,
    }


def charger_asset(src):
    """Return a stored image's MIME type and bytes, or None if it is absent."""
    with closing(sqlite3.connect(FICHIER_BASE)) as connexion:
        row = connexion.execute(
            "SELECT content_type, data FROM assets WHERE src = ?", (src,)
        ).fetchone()
    return (row[0], row[1]) if row else None


def base_contient_assets():
    """Return whether the database contains stored image files."""
    if not os.path.exists(FICHIER_BASE):
        return False
    with closing(sqlite3.connect(FICHIER_BASE)) as connexion:
        table = connexion.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'assets'"
        ).fetchone()
        if table is None:
            return False
        return connexion.execute("SELECT EXISTS (SELECT 1 FROM assets)").fetchone()[0] == 1
