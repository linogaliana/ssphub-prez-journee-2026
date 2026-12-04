"""Génère le schéma Excalidraw de la chaîne de production de Siasp.

Lancer depuis la racine du dépôt :

    python3 scripts/excalidraw_pipeline.py

Le script écrit deux fichiers dans `img/`, chacun une scène Excalidraw
(version 2) :

- `pipeline-siasp.excalidraw.json` décrit les sources externes, les étapes
  d'intégration, d'agrégation et d'enrichissement, puis les branches
  d'évaluation et de diffusion, avec les acteurs de chaque étape ;
- `agregation-siasp.excalidraw.json` détaille les étapes de l'agrégation.

Le script n'utilise que la bibliothèque standard. Les identifiants et les
nonces sont tirés d'un générateur à graine fixe (42) afin que la sortie
soit déterministe.
"""

import base64
import json
import random
from pathlib import Path

# Générateur pseudo-aléatoire à graine fixe : sortie reproductible
rng = random.Random(42)

# Liste globale des éléments de la scène
elements = []
counter = 0

GAP = 6  # écart entre une flèche et la forme à laquelle elle est attachée


def next_id():
    """Retourne un identifiant déterministe unique."""
    global counter
    counter += 1
    return f"el{counter}"


def base(type, x, y, w, h, **kw):
    """Crée un élément Excalidraw avec les champs communs, puis ajoute `kw`."""
    el = {
        "id": next_id(),
        "type": type,
        "x": x,
        "y": y,
        "width": w,
        "height": h,
        "angle": 0,
        "strokeColor": "#1e1e1e",
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": "solid",
        "roughness": 1,
        "opacity": 100,
        "groupIds": [],
        "frameId": None,
        "roundness": {"type": 3},
        "seed": rng.randint(1, 2**31 - 1),
        "version": 1,
        "versionNonce": rng.randint(1, 2**31 - 1),
        "isDeleted": False,
        "boundElements": [],
        "updated": 1,
        "link": None,
        "locked": False,
    }
    el.update(kw)
    elements.append(el)
    return el


def text_el(x, y, txt, size, color, container=None, align="center"):
    """Ajoute un texte. Si `container` est donné, le texte y est centré et lié."""
    lines = txt.split("\n")
    width = max(len(line) for line in lines) * size * 0.55
    height = len(lines) * size * 1.25
    container_id = None
    if container is not None:
        cx = container["x"] + container["width"] / 2
        cy = container["y"] + container["height"] / 2
        x = cx - width / 2
        y = cy - height / 2
        container_id = container["id"]

    el = base(
        "text",
        x,
        y,
        width,
        height,
        text=txt,
        originalText=txt,
        fontSize=size,
        fontFamily=5,
        textAlign=align,
        verticalAlign="middle",
        containerId=container_id,
        lineHeight=1.25,
        autoResize=True,
        roundness=None,
        strokeColor=color,
    )
    if container is not None:
        container["boundElements"].append({"type": "text", "id": el["id"]})
    return el


def box(x, y, w, h, label, stroke, fill, size=24, text_color="#1e1e1e", dashed=False):
    """Rectangle avec son étiquette liée. Retourne le rectangle."""
    rect = base(
        "rectangle",
        x,
        y,
        w,
        h,
        strokeColor=stroke,
        backgroundColor=fill,
        strokeStyle="dashed" if dashed else "solid",
    )
    text_el(0, 0, label, size, text_color, container=rect)
    return rect


# Acteurs : nom -> (couleur, icône)
ACTEURS = {
    "Insee (gestion)": ("#6886bb", "🗂️"),
    "Insee (DSI)": ("#1f2a4d", "💻"),
    "Insee (métier)": ("#7a4fa0", "📊"),
    "Insee (externe)": ("#2f7d9b", "🏢"),
    "SSM": ("#00a08a", "🏛️"),
    "Externe": ("#646363", "📥"),
    "Extérieur": ("#ec6842", "👥"),
    # Détail de l'agrégation : type de traitement
    "Application (Java)": ("#b07219", "☕"),
    "Chaîne stat (R)": ("#276dc3", "📈"),
}

# Dimensions des badges de type shield
BADGE_H = 36
ICON_W = 36
BADGE_FONT = 16
BADGE_GAP = 10
ROW_GAP = 8


def largeur_badge(name):
    """Largeur d'un badge shield : pastille d'icône, nom et marges."""
    tw = len(name) * BADGE_FONT * 0.55
    return ICON_W + tw + 20


def badge(x, y, name):
    """Dessine un badge shield (icône + nom) en (x, y). Retourne sa largeur."""
    colour, icon = ACTEURS.get(name, ("#646363", "•"))
    w = largeur_badge(name)
    # Identifiant de groupe unique : les deux morceaux du badge sont groupés
    g = f"badge{next_id()}"

    # a. partie droite : badge complet, nom centré à droite de l'icône
    fond = base(
        "rectangle",
        x,
        y,
        w,
        BADGE_H,
        strokeColor=colour,
        backgroundColor="#ffffff",
        strokeWidth=2,
        roundness={"type": 3},
        groupIds=[g],
    )
    texte = text_el(0, 0, name, BADGE_FONT, colour, container=fond)
    texte["x"] = x + ICON_W + (w - ICON_W - texte["width"]) / 2
    texte["groupIds"] = [g]

    # b. partie gauche : pastille de l'icône
    icone_fond = base(
        "rectangle",
        x,
        y,
        ICON_W,
        BADGE_H,
        strokeColor=colour,
        backgroundColor=colour,
        strokeWidth=2,
        roundness={"type": 3},
        groupIds=[g],
    )
    icone = text_el(0, 0, icon, 18, "#ffffff", container=icone_fond)
    icone["width"] = 20
    icone["x"] = x + (ICON_W - 20) / 2
    icone["groupIds"] = [g]

    return w


def badges(shape, names):
    """Badges de type shield (icône + nom) sous la forme, sur plusieurs rangées.

    Retourne l'ordonnée du bas de la dernière rangée.
    """
    x0 = shape["x"]
    y0 = shape["y"] + shape["height"] + 12
    largeur_max = max(shape["width"], 390)
    x, y = x0, y0
    for name in names:
        w = largeur_badge(name)
        # Retour à la ligne si le badge dépasse la largeur max (sauf en début de rangée)
        if x + w > x0 + largeur_max and x > x0:
            x = x0
            y += BADGE_H + ROW_GAP
        w = badge(x, y, name)
        x += w + BADGE_GAP
    return y + BADGE_H


def side_point(shape, side):
    """Point milieu d'un côté d'une forme, et direction sortante unitaire."""
    x, y, w, h = shape["x"], shape["y"], shape["width"], shape["height"]
    cx, cy = x + w / 2, y + h / 2
    if side == "right":
        return (x + w, cy), (1, 0)
    if side == "left":
        return (x, cy), (-1, 0)
    if side == "top":
        return (cx, y), (0, -1)
    if side == "bottom":
        return (cx, y + h), (0, 1)
    raise ValueError(f"Côté inconnu : {side}")


def arrow(a, b, side_a, side_b, dashed=False, via=None, start=None, end=None):
    """Flèche attachée de la forme `a` à la forme `b`, avec points intermédiaires optionnels.

    `start` et `end`, si donnés, sont des points absolus (x, y) qui remplacent
    le point milieu du côté, sans écart de 6 unités.
    """
    (p0x, p0y), (d0x, d0y) = side_point(a, side_a)
    (p1x, p1y), (d1x, d1y) = side_point(b, side_b)
    # Écart de 6 unités vers l'extérieur de chaque forme
    p0x, p0y = p0x + d0x * GAP, p0y + d0y * GAP
    p1x, p1y = p1x + d1x * GAP, p1y + d1y * GAP
    # Points absolus fournis explicitement : utilisés tels quels
    if start is not None:
        p0x, p0y = start
    if end is not None:
        p1x, p1y = end

    # Points relatifs au point de départ
    points = [[0, 0]]
    for vx, vy in via or []:
        points.append([vx - p0x, vy - p0y])
    points.append([p1x - p0x, p1y - p0y])

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    width = max(xs) - min(xs)
    height = max(ys) - min(ys)

    arr = base(
        "arrow",
        p0x,
        p0y,
        width,
        height,
        strokeColor="#373a3c",
        strokeWidth=2,
        roundness=None if via else {"type": 2},
        strokeStyle="dashed" if dashed else "solid",
        points=points,
        startArrowhead=None,
        endArrowhead="arrow",
        lastCommittedPoint=None,
        startBinding={"elementId": a["id"], "focus": 0, "gap": GAP},
        endBinding={"elementId": b["id"], "focus": 0, "gap": GAP},
        elbowed=False,
    )
    a["boundElements"].append({"type": "arrow", "id": arr["id"]})
    b["boundElements"].append({"type": "arrow", "id": arr["id"]})
    return arr


def construire_schema():
    """Construit l'ensemble des éléments de la chaîne de production."""
    # Colonne des inputs : cadre pointillé, titre, puis trois sources
    cadre = base(
        "rectangle",
        -30,
        -90,
        420,
        710,
        strokeColor="#646363",
        strokeStyle="dashed",
        backgroundColor="transparent",
    )
    text_el(-30, -140, "Inputs externes", 32, "#646363", align="left")

    gris_clair = "#f1f1f1"
    gris = "#646363"
    dsn = box(0, 0, 320, 100, "Déclaration sociale\nnominative (DSN)", gris, gris_clair)
    badges(dsn, ["Externe"])
    ka = box(0, 170, 320, 100, "Fichiers de paie\nde l'État (KA)", gris, gris_clair)
    badges(ka, ["Externe"])
    bases = box(
        0,
        340,
        320,
        130,
        "Bases de connaissance\n(Sirene, ontologie\ndes grades, etc.)",
        gris,
        gris_clair,
    )
    badges(bases, ["Insee (externe)", "Insee (gestion)", "Externe", "SSM"])

    # Étapes de la chaîne
    bleu = "#3b4f7d"
    bleu_clair = "#e8ecf5"
    integ = box(440, 170, 320, 120, "Intégration\nde la gestion", bleu, bleu_clair, size=26)
    badges(integ, ["Insee (gestion)", "Insee (métier)"])
    agreg = box(840, 170, 320, 120, "Agrégation 🔍", bleu, bleu_clair, size=26)
    # Lien vers la scène détaillée : sur le rectangle et sur son texte lié
    agreg["link"] = "#detail-agregation"
    for lien in agreg["boundElements"]:
        if lien["type"] == "text":
            next(el for el in elements if el["id"] == lien["id"])["link"] = "#detail-agregation"
    badges(agreg, ["Insee (DSI)", "Insee (métier)"])
    enrich = box(1240, 170, 320, 120, "Enrichissement", bleu, bleu_clair, size=26)
    badges(enrich, ["Insee (DSI)", "Insee (métier)"])

    # Branches : évaluation et diffusion
    evalu = box(1680, 0, 320, 120, "Évaluation", "#00a08a", "#e0f4f1", size=26)
    badges(evalu, ["Insee (métier)", "SSM"])
    diff = box(1680, 360, 320, 120, "Diffusion", "#ec6842", "#fdeee9", size=26)
    badges(diff, ["Insee (externe)", "Insee (métier)", "SSM", "Extérieur"])

    # Flèches principales
    arrow(dsn, integ, "right", "left")
    arrow(ka, integ, "right", "left")
    arrow(bases, integ, "right", "left")
    arrow(integ, agreg, "right", "left")
    arrow(agreg, enrich, "right", "left")
    arrow(enrich, evalu, "right", "left")
    arrow(enrich, diff, "right", "left")

    # Retour en arrière : évaluation vers agrégation, par-dessus
    retour = arrow(
        evalu,
        agreg,
        "top",
        "top",
        dashed=True,
        via=[(1840, -110), (1000, -110)],
    )
    retour["strokeColor"] = "#00a08a"
    text_el(1180, -160, "retour en arrière possible", 22, "#00a08a", align="left")

    # Lecture directe des sources : flèche du cadre des inputs vers l'agrégation
    lecture = arrow(
        cadre,
        agreg,
        "right",
        "top",
        start=(396, -60),
        via=[(880, -60)],
        end=(880, 164),
    )
    lecture["strokeColor"] = "#646363"
    text_el(420, -100, "lecture directe des sources", 22, "#646363", align="left")


def ecrire_scene(nom_fichier, construire, files=None):
    """Vide la liste des éléments, construit la scène puis l'écrit dans img/.

    Le compteur d'identifiants reste global : les ids sont uniques d'une scène à l'autre.
    """
    elements.clear()
    construire()
    scene = {
        "type": "excalidraw",
        "version": 2,
        "source": "scripts/excalidraw_pipeline.py",
        "elements": elements,
        "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"},
        "files": files or {},
    }
    # Le fichier est écrit à côté du dossier scripts/, dans img/
    sortie = Path(__file__).resolve().parent.parent / "img" / nom_fichier
    sortie.parent.mkdir(parents=True, exist_ok=True)
    with open(sortie, "w", encoding="utf-8") as f:
        f.write(json.dumps(scene, ensure_ascii=False, indent=1))
    print(sortie)


def construire_detail_agregation():
    """Construit la scène détaillée de l'agrégation : six étapes de gauche à droite."""
    bleu = "#3b4f7d"
    bleu_clair = "#e8ecf5"
    gris = "#646363"

    text_el(0, 0, "Agrégation : les étapes", 34, bleu, align="left")

    # Nom de l'outil, type de traitement (badge shield au-dessus), description
    etapes = [
        ("Diane", "Application (Java)", "annualisation et\nrestructuration\ndes données"),
        ("Arc-CTS", "Application (Java)", "standardisation"),
        ("Thésée", "Application (Java)", "déduplication avec\nle secteur privé"),
        ("Imputations", "Chaîne stat (R)", "correction des temps\nde travail aberrants"),
        ("Thésée", "Application (Java)", "déduplication avec\nle secteur privé"),
        ("Postprod", "Chaîne stat (R)", "finalisation de la base\net correctifs aval"),
    ]
    rectangles = []
    for i, (nom, acteur, description) in enumerate(etapes):
        x = i * 380
        rect = box(x, 120, 300, 90, nom, bleu, bleu_clair, size=28)
        rectangles.append(rect)

        # Description centrée horizontalement sous la boîte
        texte = text_el(0, 230, description, 20, "#373a3c", align="center")
        texte["x"] = x + 150 - texte["width"] / 2

        # Acteur de l'étape, au-dessus de la boîte
        badge(x, 70, acteur)

        if nom == "Imputations":
            # Étiquette « Libre service R » sous la description (plus large pour le logo R)
            libelle = "Libre service R"
            largeur_tag = len(libelle) * 16 * 0.55 + 28 + 50
            box(x, 300, largeur_tag, 36, libelle, gris, "#ffffff", size=16, text_color=gris)
            # Le texte lié de l'étiquette vient d'être ajouté en dernier
            elements[-1]["x"] += 22
            # Logo R à gauche de l'étiquette, texte décalé vers la droite
            base(
                "image",
                x + 8,
                304,
                36,
                28,
                fileId="rlogo",
                status="saved",
                scale=[1, 1],
                crop=None,
                roundness=None,
                strokeColor="transparent",
                backgroundColor="transparent",
            )

    # Flèches entre étapes successives
    for gauche, droite in zip(rectangles, rectangles[1:]):
        arrow(gauche, droite, "right", "left")


def main():
    ecrire_scene("pipeline-siasp.excalidraw.json", construire_schema)

    # Logo R encodé en base64 pour l'embarquer directement dans la scène
    logo = Path(__file__).resolve().parent.parent / "img" / "logos" / "Rlogo.svg"
    b64 = base64.b64encode(logo.read_bytes()).decode("ascii")
    files = {
        "rlogo": {
            "mimeType": "image/svg+xml",
            "id": "rlogo",
            "dataURL": "data:image/svg+xml;base64," + b64,
            "created": 1,
        }
    }
    ecrire_scene("agregation-siasp.excalidraw.json", construire_detail_agregation, files=files)


if __name__ == "__main__":
    main()
