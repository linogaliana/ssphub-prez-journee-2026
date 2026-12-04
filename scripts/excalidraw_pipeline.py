"""Génère le schéma Excalidraw de la chaîne de production de Siasp.

Lancer depuis la racine du dépôt :

    python3 scripts/excalidraw_pipeline.py

Le script écrit le fichier `img/pipeline-siasp.excalidraw.json`, une scène
Excalidraw (version 2) décrivant les sources externes, les étapes
d'intégration, d'agrégation et d'enrichissement, puis les branches
d'évaluation et de diffusion, avec les acteurs de chaque étape.

Le script n'utilise que la bibliothèque standard. Les identifiants et les
nonces sont tirés d'un générateur à graine fixe (42) afin que la sortie
soit déterministe.
"""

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


def actor_color(name):
    """Couleur associée à un acteur."""
    if name.startswith("Insee"):
        return "#3b4f7d"
    if name.startswith("SSM"):
        return "#00a08a"
    if name.startswith("Externe"):
        return "#646363"
    if name.startswith("Extérieur"):
        return "#ec6842"
    return "#646363"


def badges(shape, names):
    """Rangée de pastilles d'acteurs, sous la forme donnée."""
    x = shape["x"]
    y = shape["y"] + shape["height"] + 12
    for name in names:
        color = actor_color(name)
        w = len(name) * 16 * 0.55 + 28
        pill = base(
            "rectangle",
            x,
            y,
            w,
            36,
            strokeColor=color,
            backgroundColor=color,
        )
        text_el(0, 0, name, 16, "#ffffff", container=pill)
        x += w + 10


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


def arrow(a, b, side_a, side_b, dashed=False, via=None):
    """Flèche attachée de la forme `a` à la forme `b`, avec points intermédiaires optionnels."""
    (p0x, p0y), (d0x, d0y) = side_point(a, side_a)
    (p1x, p1y), (d1x, d1y) = side_point(b, side_b)
    # Écart de 6 unités vers l'extérieur de chaque forme
    p0x, p0y = p0x + d0x * GAP, p0y + d0y * GAP
    p1x, p1y = p1x + d1x * GAP, p1y + d1y * GAP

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
    base(
        "rectangle",
        -30,
        -90,
        380,
        660,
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
    badges(bases, ["Insee", "Externe", "SSM"])

    # Étapes de la chaîne
    bleu = "#3b4f7d"
    bleu_clair = "#e8ecf5"
    integ = box(440, 170, 320, 120, "Intégration\nde la gestion", bleu, bleu_clair, size=26)
    badges(integ, ["Insee (gestion)"])
    agreg = box(840, 170, 320, 120, "Agrégation", bleu, bleu_clair, size=26)
    badges(agreg, ["Insee (DSI)", "Insee (métier)"])
    enrich = box(1240, 170, 320, 120, "Enrichissement", bleu, bleu_clair, size=26)
    badges(enrich, ["Insee (DSI)", "Insee (métier)"])

    # Branches : évaluation et diffusion
    evalu = box(1680, 0, 320, 120, "Évaluation", "#00a08a", "#e0f4f1", size=26)
    badges(evalu, ["Insee (métier)", "SSM"])
    diff = box(1680, 360, 320, 120, "Diffusion", "#ec6842", "#fdeee9", size=26)
    badges(diff, ["Insee", "SSM", "Extérieur"])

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


def main():
    construire_schema()
    scene = {
        "type": "excalidraw",
        "version": 2,
        "source": "scripts/excalidraw_pipeline.py",
        "elements": elements,
        "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"},
        "files": {},
    }
    # Le fichier est écrit à côté du dossier scripts/, dans img/
    sortie = Path(__file__).resolve().parent.parent / "img" / "pipeline-siasp.excalidraw.json"
    sortie.parent.mkdir(parents=True, exist_ok=True)
    with open(sortie, "w", encoding="utf-8") as f:
        f.write(json.dumps(scene, ensure_ascii=False, indent=1))
    print(sortie)


if __name__ == "__main__":
    main()
