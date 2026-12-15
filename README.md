# TP - Indexation et recherche textuelle d'images (Chapitre I)

Moteur de recherche d'images **par le texte** : les 48 photos d’un site de voyage
fictif (« Évasion Voyages », 10 pages HTML) sont retrouvées uniquement grâce au
texte qui les entoure dans le HTML. Les pixels ne sont jamais utilisés.

## Installation et lancement

    pip install flask beautifulsoup4
    python indexation.py       # phase 1 : construit index.json
    python app.py              # phase 2 : interface web -> http://127.0.0.1:5000
    python tests.py            # lance les 27 requêtes de test et vérifie les résultats

Test d'une requête en console :  `python recherche.py "plage soleil"`

## Organisation des fichiers

| Fichier | Rôle |
|---|---|
| `pages/` | le site web indexé : 10 pages de destinations + accueil + crédits, `images/` |
| `texte.py` | traitement du texte (minuscules, accents, mots vides, pluriel) |
| `indexation.py` | **phase 1** : extrait le texte de chaque image + calcule TF-IDF → `index.json` |
| `recherche.py` | **phase 2** : correction automatique, modèle vectoriel, modèle booléen |
| `exemples.py` | les requêtes de démonstration (affichées dans l'interface + testées) |
| `tests.py` | lance tous les exemples et vérifie les résultats |
| `app.py`, `templates/`, `static/` | interface web Flask |

## Le site indexé (`pages/`)

Les pages HTML sont statiques. Les photos viennent de **Wikimedia
Commons** (licences libres, voir `pages/credits.html`). Certaines images sont
volontairement « mal décrites » pour tester le moteur :

- `DSC_0042.jpg`, `img001.jpg`, `photo2.jpg` : noms de fichiers sans signification
- `DSC_0042.jpg`, `photo2.jpg` : pas d'attribut ALT ; `calanques.jpg`, `img001.jpg` : ALT vide
- `tour_eiffel_nuit.jpg` : pas affichée, seulement un lien `<a href="...jpg">`
- `phare.jpg` : dans une `<figure>` avec une légende `<figcaption>`
- la page d'accueil du site affiche les photos en **arrière-plan CSS** : elles ne sont
  pas indexées, car le moteur ne lit que `<img>` et `<a href>`

## Phase 1 : indexation (`indexation.py`)

Pour chaque image, on extrait avec BeautifulSoup les zones de texte vues en cours :

- **nom du fichier** dans `<img src="...">` (`tour_eiffel.jpg` → « tour eiffel »)
- **attribut ALT**
- **légende** `<figcaption>` si l'image est dans une `<figure>`
- **texte du lien** `<a href="image.jpg">` (lien hypertexte vers une image)
- **texte proche** : la balise de texte (`p`, `h1`, `h2`, `h3`, `li`) juste avant et juste après
- **titre de la page** `<title>` (page « support »)

Puis on applique le traitement de `texte.py` et on calcule les poids **TF-IDF** :

- `tf(t, d)` = nombre d'apparitions du terme t dans la description de l'image d
- `idf(t) = log10(N / df(t))`, avec N = nombre d'images et df = nombre d'images qui contiennent t
- `poids = tf × idf` : un mot rare est discriminant, un mot présent partout ne sert à rien

## Phase 2 : recherche (`recherche.py`)

**Correction automatique** : si un mot de la requête n'existe pas dans le vocabulaire
de l'index, on cherche le mot du vocabulaire le plus proche avec la **distance de
Levenshtein** (nombre minimum d'ajouts / suppressions / remplacements de lettres).
On accepte la correction si la distance est ≤ 1 (mot de 4 lettres ou moins) ou ≤ 2 (sinon).

**Modèle vectoriel** : la requête devient un vecteur de poids idf, et le score de chaque
image est le **cosinus** entre les deux vecteurs :
`cos(q, d) = (q · d) / (|q| × |d|)`, entre 0 et 1. Les résultats sont triés par score.

**Modèle booléen** : opérateurs `ET`, `OU`, `NON` en majuscules, évalués de gauche à droite
avec des ensembles (ET = intersection, OU = union, NON = complément). Sans opérateur
entre deux mots, c'est ET. Réponse binaire : pertinent ou non, pas de score.

## Guide de test complet

**Automatique** : `python tests.py` lance les 27 requêtes ci-dessous et affiche OK / ÉCHEC.

**À la main** : dans l'interface, la page d'accueil affiche toutes ces requêtes sous forme
de liens. Un clic lance la recherche, et un bandeau rappelle ce que l'exemple démontre.
Ouvrir aussi **« Voir l'index »** pour montrer ce que l'indexation a extrait de chaque image.

**Modèle vectoriel (TF-IDF + cosinus)**

| Requête | Mode | Résultat attendu | Ce que ça montre |
|---|---|---|---|
| `plage soleil` | vectoriel | **coucher_soleil.jpg** en 1er, puis plage.jpg, dunes.jpg | L'image qui contient les 2 mots passe devant celles qui n'en ont qu'un |
| `tour eiffel` | vectoriel | tour_eiffel.jpg, tour_eiffel_nuit.jpg | Plusieurs mots : le score combine les poids de chaque mot |
| `coucher soleil` | vectoriel | **coucher_soleil.jpg** en 1er, puis dunes.jpg | Les 2 images ont les 2 mots, mais le nom de fichier en plus donne un meilleur score |

**Zones de texte indexées**

| Requête | Mode | Résultat attendu | Ce que ça montre |
|---|---|---|---|
| `tortue` | vectoriel | **tortue.jpg** en 1er | Attribut ALT + nom du fichier |
| `chameau` | vectoriel | DSC_0042.jpg | DSC_0042.jpg n'a pas d'ALT et un nom sans sens : trouvée grâce au texte proche |
| `fontaine` | vectoriel | photo2.jpg | photo2.jpg : pas d'ALT, nom générique, trouvée grâce au texte proche |
| `ouessant` | vectoriel | phare.jpg | Trouvée grâce à la légende `<figcaption>` |
| `illuminée` | vectoriel | **tour_eiffel_nuit.jpg** en 1er | Image qui n'est pas affichée : seulement un lien `<a href>` vers le fichier |
| `marseille` | vectoriel | vieux_port.jpg, calanques.jpg, notre_dame_garde.jpg | calanques.jpg a un ALT vide : trouvée grâce au titre de la page |

**Traitement du texte**

| Requête | Mode | Résultat attendu | Ce que ça montre |
|---|---|---|---|
| `CRÊPE` | vectoriel | crepes.jpg | Majuscules et accents supprimés : CRÊPE = crepe |
| `dromadaires` | vectoriel | DSC_0042.jpg | Pluriel supprimé : dromadaires -> dromadaire |
| `le de la` | vectoriel | aucun résultat | Mots vides ignorés : la requête est vide |

**Correction automatique (Levenshtein)**

| Requête | Mode | Résultat attendu | Ce que ça montre |
|---|---|---|---|
| `plgae soliel` | vectoriel | corrigé en « plage soleil » → coucher_soleil.jpg | 2 fautes corrigées dans la même requête |
| `chameu` | vectoriel | corrigé en « chameau » → DSC_0042.jpg | Une lettre manquante (distance 1) |
| `montagen` | vectoriel | corrigé en « montagne » → chalet.jpg | Deux lettres inversées (distance 2) |
| `pizzza` | vectoriel | corrigé en « pizza » → pizza.jpg | Une lettre en trop (distance 1) |
| `avocat ET guacamol` | booleen | corrigé en « guacamole » → avocat.jpg (pas avocat_conseil.jpg) | La correction marche aussi en mode booléen |

**Modèle booléen (ET / OU / NON)**

| Requête | Mode | Résultat attendu | Ce que ça montre |
|---|---|---|---|
| `avocat ET fruit` | booleen | avocat.jpg (pas avocat_conseil.jpg) | ET = intersection : seulement le fruit |
| `avocat NON tribunal` | booleen | avocat.jpg (pas avocat_conseil.jpg) | NON = complément : on enlève l'avocat du tribunal |
| `plage OU montagne` | booleen | plage.jpg, chalet.jpg, coucher_soleil.jpg | OU = union des deux ensembles |
| `pyramide NON louvre` | booleen | pyramide_maya.jpg (pas louvre.jpg) | On lève l'ambiguïté du mot pyramide |
| `port ET voile` | booleen | crepes.jpg | Seule la crêpe a les deux mots (crêperie du port + page « voile ») |

**Limites du système (cours §8)**

| Requête | Mode | Résultat attendu | Ce que ça montre |
|---|---|---|---|
| `avocat` | vectoriel | avocat.jpg, avocat_conseil.jpg | Ambiguïté : le fruit et le métier |
| `pyramide` | vectoriel | pyramide_maya.jpg, louvre.jpg | Ambiguïté : pyramide maya et pyramide du Louvre |
| `port du voile` | vectoriel | **vieux_port.jpg** en 1er, puis img001.jpg | Exemple du cours : on cherche une femme voilée, on obtient d'abord un port |
| `portrait` | vectoriel | montmartre.jpg | Le texte proche ne décrit pas toujours l'image : la basilique sort pour « portrait » |
| `ocean` | vectoriel | aucun résultat | Pas de synonymes : « océan » ne trouve pas les images de « mer » |

## Limites (cours §8)

- Ambiguïté des mots (avocat, pyramide, notre dame, port, voile) : le système ne comprend pas le sens.
- Le texte proche n'est pas toujours lié à l'image (`portrait` → la basilique).
- Pas de synonymes : « océan » ne trouve pas « mer » (il faudrait WordNet / une ontologie).
- Les noms de fichiers génériques (`img001.jpg`, `DSC_0042.jpg`) n'apportent rien.
- La correction automatique peut se tromper : un mot correct mais absent du site
  peut être « corrigé » en un mot proche qui n'a rien à voir.
