"""
exemples.py - Demonstration search queries.

The automated test suite runs each query and checks its expected results.

For each query:
    q          : the query text
    mode       : "vector" or "boolean"
    montre     : what the query demonstrates
    attendu    : images expected in the results
    premier    : image expected in first place (vector model)
    exclu      : images that must not appear
    correction : spelling suggestions expected
    vide       : True if no results are expected
"""

EXEMPLES = [
    ("Vector model (TF-IDF + cosine similarity)", [
        dict(q="beach sunset", mode="vector", premier="coucher_soleil.jpg",
             attendu=["coucher_soleil.jpg", "plage.jpg", "dunes.jpg"],
             montre="An image matching both terms ranks above images matching only one"),
        dict(q="eiffel tower", mode="vector", attendu=["tour_eiffel.jpg", "tour_eiffel_nuit.jpg"],
             montre="The score combines the weight of each query term"),
        dict(q="sunset", mode="vector", premier="coucher_soleil.jpg",
             attendu=["coucher_soleil.jpg", "dunes.jpg"],
             montre="Several images match, but image-specific text changes their ranking"),
    ]),
    ("Indexed image descriptions", [
        dict(q="turtle", mode="vector", premier="tortue.jpg", attendu=["tortue.jpg"],
             montre="The image is described by its ALT text and filename"),
        dict(q="camel", mode="vector", attendu=["DSC_0042.jpg"],
             montre="A descriptive ALT text helps identify a generically named image"),
        dict(q="fountain", mode="vector", attendu=["photo2.jpg"],
             montre="Nearby text and the ALT text identify the Trevi Fountain"),
        dict(q="ouessant", mode="vector", attendu=["phare.jpg"],
             montre="The image is found through its figure caption"),
        dict(q="illuminated", mode="vector", premier="tour_eiffel_nuit.jpg",
             attendu=["tour_eiffel_nuit.jpg"],
             montre="The image is linked from the page but is not displayed inline"),
        dict(q="marseille", mode="vector",
             attendu=["vieux_port.jpg", "calanques.jpg", "notre_dame_garde.jpg"],
             montre="Image descriptions and nearby text identify places in Marseille"),
    ]),
    ("Text processing", [
        dict(q="CREPE", mode="vector", attendu=["crepes.jpg"],
             montre="Capitalization is normalized: CREPE matches crepe"),
        dict(q="camels", mode="vector", attendu=["DSC_0042.jpg"],
             montre="Plural reduction maps camels to camel"),
        dict(q="the and of", mode="vector", vide=True,
             montre="Common stop words are ignored"),
    ]),
    ("English spelling suggestions", [
        dict(q="bech sunst", mode="vector", correction=["beach", "sunset"],
             attendu=["coucher_soleil.jpg"], montre="Two misspelled query terms can be corrected"),
        dict(q="camell", mode="vector", correction=["camel"], attendu=["DSC_0042.jpg"],
             montre="A missing letter is corrected"),
        dict(q="mountan", mode="vector", correction=["mountain"], attendu=["chalet.jpg"],
             montre="A missing letter in a longer word is corrected"),
        dict(q="pizze", mode="vector", correction=["pizza"], attendu=["pizza.jpg"],
             montre="A misspelled food term is corrected"),
        dict(q="avocado AND guacamol", mode="boolean", correction=["guacamole"],
             attendu=["avocat.jpg"], exclu=["avocat_conseil.jpg"],
             montre="Spelling suggestions also work with Boolean search"),
    ]),
    ("Boolean model (AND / OR / NOT)", [
        dict(q="avocado AND fruit", mode="boolean", attendu=["avocat.jpg"], exclu=["avocat_conseil.jpg"],
             montre="AND returns images matching both terms"),
        dict(q="avocado NOT lawyer", mode="boolean", attendu=["avocat.jpg"], exclu=["avocat_conseil.jpg"],
             montre="NOT removes lawyer-related images from the avocado results"),
        dict(q="beach OR mountain", mode="boolean",
             attendu=["plage.jpg", "chalet.jpg", "coucher_soleil.jpg"],
             montre="OR combines the result sets for both terms"),
        dict(q="pyramid NOT louvre", mode="boolean", attendu=["pyramide_maya.jpg"], exclu=["louvre.jpg"],
             montre="NOT removes the Louvre image from the pyramid results"),
        dict(q="harbour AND sailing", mode="boolean", attendu=["crepes.jpg"],
             montre="The indexed nearby text can match both terms for one image"),
    ]),
    ("Search limitations", [
        dict(q="lawyer", mode="vector", attendu=["avocat_conseil.jpg"],
             montre="Search matches words, not broader meanings or related concepts"),
        dict(q="pyramid", mode="vector", attendu=["pyramide_maya.jpg", "louvre.jpg"],
             montre="The same term can describe different places"),
        dict(q="port veil", mode="vector", attendu=["vieux_port.jpg", "img001.jpg"],
             montre="Text matching can rank a harbour image before a veiled person"),
        dict(q="portrait", mode="vector", attendu=["montmartre.jpg"],
             montre="Nearby text does not always describe the image itself"),
        dict(q="ocean", mode="vector", vide=True,
             montre="The engine does not infer synonyms such as ocean and sea"),
    ]),
]


def toutes_les_requetes():
    """Return all examples as a flat list."""
    return [ex for _, liste in EXEMPLES for ex in liste]

