"""
texte.py - Text processing shared by indexing and search.

Apply the same processing to pages and queries so their terms match:
    "The Desert Camels"
      1. lowercase and remove accents -> "the desert camels"
      2. split into words             -> ["the", "desert", "camels"]
      3. remove stop words            -> ["desert", "camels"]
      4. reduce plurals               -> ["desert", "camel"]
"""
import re
import unicodedata

# Common words that do not help distinguish images.
MOTS_VIDES = {
    "a", "an", "the", "and", "or", "not", "of", "to", "in", "on", "at", "by",
    "for", "from", "with", "without", "is", "are", "was", "were", "be", "been",
    "being", "this", "that", "these", "those", "it", "its", "as", "but", "if",
    "then", "than", "you", "your", "we", "our", "they", "their", "he", "she",
    "who", "what", "which", "how", "can", "could", "would", "should", "will",
    "do", "does", "did", "jpg", "jpeg", "png", "gif", "webp",
}


def normaliser(texte):
    """Lowercase text and remove accents."""
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def raciniser(mot):
    """Apply simple English plural reduction."""
    if len(mot) > 5 and mot.endswith("ies"):
        return mot[:-3] + "y"
    if len(mot) > 5 and mot.endswith(("ches", "shes", "xes", "zes", "sses")):
        return mot[:-2]
    if len(mot) > 4 and mot.endswith("s") and not mot.endswith(("ss", "us", "is")):
        return mot[:-1]
    return mot


def mots(texte):
    """Split normalized text into words and remove common stop words."""
    tous = re.findall(r"[a-z0-9]+", normaliser(texte))
    return [m for m in tous if m not in MOTS_VIDES]


def termes(texte):
    """Return normalized, stemmed indexing terms."""
    return [raciniser(m) for m in mots(texte)]
