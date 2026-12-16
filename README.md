# Text-Based Image Indexing and Search

This project indexes images from a fictional travel website and retrieves them
using the English text surrounding each image. Search uses text metadata only;
it does not analyse image pixels.

## Install and run

```powershell
python -m pip install -r requirements.txt
python indexation.py
python app.py
```

SQLite is included with Python; no additional database package is needed.
Open <http://127.0.0.1:5000> to search. Run `python tests.py` to rebuild the
index and execute the search examples and regression checks.

To try a query from the console, run:

```powershell
python recherche.py "beach sunset"
```

## Project layout

| File or folder | Purpose |
|---|---|
| `pages/` | English travel pages, image assets, and photo credits |
| `texte.py` | Text normalization, English stop words, and plural reduction |
| `indexation.py` | Extract image descriptions and build the weighted TF-IDF index |
| `base_donnees.py`, `images.db` | Store the image records and search index in SQLite |
| `recherche.py` | English spelling suggestions, vector search, and Boolean search |
| `exemples.py` | Demonstration queries and expected results |
| `tests.py` | Search, spelling, ranking, and indexing regression checks |
| `app.py`, `templates/`, `static/` | Flask search interface |

## Indexed content

The site contains 48 images across ten destination pages, plus its home and
photo-credit pages. SQLite stores each image's binary data and content type,
along with its page, file path, descriptions, terms, and ranking weights. The
original image files remain in `pages/images/` as source files for rebuilding
the database; the web app serves images from SQLite. Images are credited to
Wikimedia Commons; see
[`pages/credits.html`](pages/credits.html).

For each image, the indexer collects:

- the image filename;
- the image's `alt` text;
- a `<figcaption>` caption, when present;
- text from links that point to image files;
- nearby headings and paragraphs;
- the page title as supporting context.

Image descriptions use English alt text and captions. Descriptions identify the
visible subject and add relevant context, such as a destination, activity, or
travel topic. The image asset filenames and page paths are retained so existing
references continue to work.

## Ranking

The vector model uses cosine similarity with field-weighted TF-IDF. Image-specific
fields receive more weight than generic page context:

| Text field | Weight |
|---|---:|
| `alt` and captions | 4 |
| filename and image-link text | 2 |
| nearby text | 1 |
| page title | 0.25 |

The inverse document frequency is `idf(t) = log10(N / df(t))`, where `N` is the
number of indexed images and `df(t)` is the number of images containing term `t`.
Rare terms help distinguish images; common terms contribute less.

## Search and spelling

- Queries without Boolean operators use vector search and are ranked by cosine
  similarity.
- `AND`, `OR`, and `NOT` select Boolean search. Operators are case-insensitive.
- Unknown query words receive English spelling suggestions using `pyspellchecker`
  and the indexed vocabulary.
- Text is lowercased, accents are normalized, common English stop words are
  removed, and common English plurals are reduced.

## Rebuild and test

Whenever page content or image descriptions change, rebuild the SQLite database
with `python indexation.py`, or use **Rebuild the index** in the web interface.
The database is created automatically if it is missing. The test suite also
rebuilds the database before checking its cases.

The tests cover vector ranking, Boolean operators, English spelling correction,
metadata extraction, and representative searches such as `beach sunset`,
`airline dispute lawyer`, and `flight delay cancellation compensation`.

## Current limitations

- Search is based on literal indexed terms; it does not understand all synonyms
  or semantic relationships.
- Nearby text can describe a section rather than the image itself. Image-specific
  `alt` text and captions are therefore weighted more strongly.
- Image filenames remain unchanged for compatibility with the HTML pages and
  image-credit records.
