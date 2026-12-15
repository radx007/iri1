"""
exemples.py - Les requêtes de démonstration.

Cette liste sert à deux choses :
  - l'interface les affiche comme exemples cliquables (page d'accueil)
  - tests.py les lance toutes et vérifie que le résultat est celui attendu

Pour chaque requête :
    q          : la requête tapée
    mode       : "vectoriel" ou "booleen"
    montre     : ce que la requête démontre (à dire à l'oral)
    attendu    : images qui doivent apparaître dans les résultats
    premier    : image qui doit arriver en 1re position (modèle vectoriel)
    exclu      : images qui ne doivent PAS apparaître
    correction : mots que la correction automatique doit proposer
    vide       : True si la requête ne doit rien trouver
"""

EXEMPLES = [
    ("Modèle vectoriel (TF-IDF + cosinus)", [
        dict(q="plage soleil", mode="vectoriel", premier="coucher_soleil.jpg",
             attendu=["coucher_soleil.jpg", "plage.jpg", "dunes.jpg"],
             montre="L'image qui contient les 2 mots passe devant celles qui n'en ont qu'un"),
        dict(q="tour eiffel", mode="vectoriel", attendu=["tour_eiffel.jpg", "tour_eiffel_nuit.jpg"],
             montre="Plusieurs mots : le score combine les poids de chaque mot"),
        dict(q="coucher soleil", mode="vectoriel", premier="coucher_soleil.jpg",
             attendu=["coucher_soleil.jpg", "dunes.jpg"],
             montre="Les 2 images ont les 2 mots, mais le nom de fichier en plus donne un meilleur score"),
    ]),
    ("Zones de texte indexées", [
        dict(q="tortue", mode="vectoriel", premier="tortue.jpg", attendu=["tortue.jpg"],
             montre="Attribut ALT + nom du fichier"),
        dict(q="chameau", mode="vectoriel", attendu=["DSC_0042.jpg"],
             montre="DSC_0042.jpg n'a pas d'ALT et un nom sans sens : trouvée grâce au texte proche"),
        dict(q="fontaine", mode="vectoriel", attendu=["photo2.jpg"],
             montre="photo2.jpg : pas d'ALT, nom générique, trouvée grâce au texte proche"),
        dict(q="ouessant", mode="vectoriel", attendu=["phare.jpg"],
             montre="Trouvée grâce à la légende <figcaption>"),
        dict(q="illuminée", mode="vectoriel", premier="tour_eiffel_nuit.jpg",
             attendu=["tour_eiffel_nuit.jpg"],
             montre="Image qui n'est pas affichée : seulement un lien <a href> vers le fichier"),
        dict(q="marseille", mode="vectoriel",
             attendu=["vieux_port.jpg", "calanques.jpg", "notre_dame_garde.jpg"],
             montre="calanques.jpg a un ALT vide : trouvée grâce au titre de la page"),
    ]),
    ("Traitement du texte", [
        dict(q="CRÊPE", mode="vectoriel", attendu=["crepes.jpg"],
             montre="Majuscules et accents supprimés : CRÊPE = crepe"),
        dict(q="dromadaires", mode="vectoriel", attendu=["DSC_0042.jpg"],
             montre="Pluriel supprimé : dromadaires -> dromadaire"),
        dict(q="le de la", mode="vectoriel", vide=True,
             montre="Mots vides ignorés : la requête est vide"),
    ]),
    ("Correction automatique (Levenshtein)", [
        dict(q="plgae soliel", mode="vectoriel", correction=["plage", "soleil"],
             attendu=["coucher_soleil.jpg"], montre="2 fautes corrigées dans la même requête"),
        dict(q="chameu", mode="vectoriel", correction=["chameau"], attendu=["DSC_0042.jpg"],
             montre="Une lettre manquante (distance 1)"),
        dict(q="montagen", mode="vectoriel", correction=["montagne"], attendu=["chalet.jpg"],
             montre="Deux lettres inversées (distance 2)"),
        dict(q="pizzza", mode="vectoriel", correction=["pizza"], attendu=["pizza.jpg"],
             montre="Une lettre en trop (distance 1)"),
        dict(q="avocat ET guacamol", mode="booleen", correction=["guacamole"],
             attendu=["avocat.jpg"], exclu=["avocat_conseil.jpg"],
             montre="La correction marche aussi en mode booléen"),
    ]),
    ("Modèle booléen (ET / OU / NON)", [
        dict(q="avocat ET fruit", mode="booleen", attendu=["avocat.jpg"], exclu=["avocat_conseil.jpg"],
             montre="ET = intersection : seulement le fruit"),
        dict(q="avocat NON tribunal", mode="booleen", attendu=["avocat.jpg"], exclu=["avocat_conseil.jpg"],
             montre="NON = complément : on enlève l'avocat du tribunal"),
        dict(q="plage OU montagne", mode="booleen",
             attendu=["plage.jpg", "chalet.jpg", "coucher_soleil.jpg"],
             montre="OU = union des deux ensembles"),
        dict(q="pyramide NON louvre", mode="booleen", attendu=["pyramide_maya.jpg"], exclu=["louvre.jpg"],
             montre="On lève l'ambiguïté du mot pyramide"),
        dict(q="port ET voile", mode="booleen", attendu=["crepes.jpg"],
             montre="Seule la crêpe a les deux mots (crêperie du port + page « voile »)"),
    ]),
    ("Limites du système (cours §8)", [
        dict(q="avocat", mode="vectoriel", attendu=["avocat.jpg", "avocat_conseil.jpg"],
             montre="Ambiguïté : le fruit et le métier"),
        dict(q="pyramide", mode="vectoriel", attendu=["pyramide_maya.jpg", "louvre.jpg"],
             montre="Ambiguïté : pyramide maya et pyramide du Louvre"),
        dict(q="port du voile", mode="vectoriel", premier="vieux_port.jpg", attendu=["img001.jpg"],
             montre="Exemple du cours : on cherche une femme voilée, on obtient d'abord un port"),
        dict(q="portrait", mode="vectoriel", attendu=["montmartre.jpg"],
             montre="Le texte proche ne décrit pas toujours l'image : la basilique sort pour « portrait »"),
        dict(q="ocean", mode="vectoriel", vide=True,
             montre="Pas de synonymes : « océan » ne trouve pas les images de « mer »"),
    ]),
]


def toutes_les_requetes():
    """Liste à plat de tous les exemples."""
    return [ex for _, liste in EXEMPLES for ex in liste]

