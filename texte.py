"""
texte.py - Traitement du texte (utilisé par l'indexation ET par la recherche).

Le même traitement doit être appliqué aux pages et à la requête, sinon les mots
ne se correspondraient pas. Étapes :
    "Les Chameaux du Désert"
      1. minuscules + sans accents  -> "les chameaux du desert"
      2. découpage en mots          -> ["les", "chameaux", "du", "desert"]
      3. suppression des mots vides -> ["chameaux", "desert"]
      4. racinisation (pluriel)     -> ["chameau", "desert"]
"""
import re
import unicodedata

# Mots vides : trop fréquents pour aider à retrouver une image
MOTS_VIDES = {
    "le", "la", "les", "l", "un", "une", "des", "de", "du", "d", "et", "ou", "a",
    "au", "aux", "en", "dans", "sur", "sous", "pour", "par", "avec", "est", "sont",
    "ce", "cette", "ces", "son", "sa", "ses", "il", "elle", "on", "qui", "que",
    "nos", "notre", "vos", "votre", "se", "y", "ne", "pas", "voir", "jpg", "png",
}


def normaliser(texte):
    """Met en minuscules et enlève les accents : 'Désert' -> 'desert'."""
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def raciniser(mot):
    """Racinisation très simple : on enlève le s / x du pluriel.
    'chameaux' -> 'chameau', 'dunes' -> 'dune'. (Les mots courts ne sont pas touchés.)"""
    if len(mot) > 4 and mot[-1] in "sx":
        return mot[:-1]
    return mot


def mots(texte):
    """Découpe un texte en mots normalisés (sans les mots vides, sans racinisation)."""
    tous = re.findall(r"[a-z0-9]+", normaliser(texte))
    return [m for m in tous if m not in MOTS_VIDES]


def termes(texte):
    """Liste des termes d'indexation d'un texte (mots normalisés + racinisés)."""
    return [raciniser(m) for m in mots(texte)]
