#!/usr/bin/env python3
"""Génère le graphique SVG des salaires moyens dans la fonction publique (quiz 2).

Source des données : Insee, Siasp, figure 2 des Insee Premières n° 2100 (FPE),
2101 (FPT) et 2102 (FPH), mai 2026. Salaire net mensuel moyen en EQTP, en euros
constants 2024 ; champ France hors Mayotte, hors militaires, apprentis et internes.

Annotations permanentes : changement de source brute en 2021 et forte inflation
en 2022 ; étiquettes FPE, FPT, FPH à glisser sur les courbes (glisser-déposer) ;
repère du Ségur de la santé affiché au clic.

Usage, depuis la racine du dépôt :
    python3 scripts/quiz_salaires.py

Écrit _sections/_quiz-salaires-svg.qmd : un bloc HTML brut contenant un SVG en
ligne, inclus dans la diapositive du quiz 2. Bibliothèque standard uniquement.
"""

from __future__ import annotations

from pathlib import Path

# --- Données (euros constants 2024) -------------------------------------------

YEARS = list(range(2011, 2025))

SALAIRES = {
    "FPE": [3027, 3003, 2982, 2976, 2988, 2994, 3024, 2988, 2985, 3014, 3020, 2954, 2941, 3018],
    "FPT": [2284, 2273, 2270, 2289, 2307, 2316, 2339, 2318, 2327, 2346, 2334, 2309, 2287, 2317],
    "FPH": [2700, 2692, 2684, 2687, 2708, 2719, 2727, 2700, 2678, 2836, 2916, 2904, 2877, 2896],
}

# Lettre affichée, versant, couleur : correspondance fixe (la couleur suit le versant).
COURBES = [
    ("A", "FPH", "#3b4f7d"),
    ("B", "FPE", "#ec6842"),
    ("C", "FPT", "#00a08a"),
]

# Saut annoté : accords du Ségur de la santé
ANNEE_AVANT_SEGUR = 2019
ANNEE_SEGUR = 2020

# Repères permanents : changement de source brute et année de forte inflation
ANNEE_CHANGEMENT_SOURCE = 2021
ANNEE_INFLATION = 2022

# --- Géométrie du SVG ---------------------------------------------------------

LARGEUR, HAUTEUR = 1600, 730
MARGE_GAUCHE, MARGE_DROITE, MARGE_HAUT, MARGE_BAS = 120, 220, 30, 76
X0, X1 = MARGE_GAUCHE, LARGEUR - MARGE_DROITE
Y0, Y1 = MARGE_HAUT, HAUTEUR - MARGE_BAS

Y_MIN, Y_MAX, Y_PAS = 2200, 3100, 100
ECART_MIN_ETIQUETTES = 40  # px entre les lettres de fin de courbe

COULEUR_TEXTE = "#373a3c"
COULEUR_GRADUATIONS = "#646363"
COULEUR_GRILLE = "#e0e0e0"
COULEUR_CONTOUR = "#ffffff"

OUTPUT = Path(__file__).resolve().parent.parent / "_sections" / "_quiz-salaires-svg.qmd"


# --- Conversions données -> coordonnées ---------------------------------------


def x_de(annee: float) -> float:
    etendue = YEARS[-1] - YEARS[0]
    return X0 + (annee - YEARS[0]) / etendue * (X1 - X0)


def y_de(valeur: float) -> float:
    return Y1 - (valeur - Y_MIN) / (Y_MAX - Y_MIN) * (Y1 - Y0)


def formate_euros(valeur: int) -> str:
    # Séparateur de milliers : espace fine insécable
    return f"{valeur:,}".replace(",", " ") + " €"


def points_courbe(serie: list[int]) -> list[tuple[float, float]]:
    return [(x_de(annee), y_de(valeur)) for annee, valeur in zip(YEARS, serie)]


def etiquettes_fin() -> list[dict]:
    """Ordonnées des lettres en bout de courbe, écartées d'au moins ECART_MIN_ETIQUETTES."""
    etiquettes = [
        {"lettre": lettre, "versant": versant, "couleur": couleur, "y": y_de(SALAIRES[versant][-1])}
        for lettre, versant, couleur in COURBES
    ]
    etiquettes.sort(key=lambda e: e["y"])
    for precedente, courante in zip(etiquettes, etiquettes[1:]):
        if courante["y"] - precedente["y"] < ECART_MIN_ETIQUETTES:
            courante["y"] = precedente["y"] + ECART_MIN_ETIQUETTES
    return etiquettes


# --- Éléments du SVG ----------------------------------------------------------


def grille_et_graduations() -> list[str]:
    lignes = []
    for valeur in range(Y_MIN, Y_MAX + 1, Y_PAS):
        y = y_de(valeur)
        lignes.append(
            f'  <line x1="{X0}" y1="{y:.1f}" x2="{X1}" y2="{y:.1f}" '
            f'stroke="{COULEUR_GRILLE}" stroke-width="1"/>'
        )
        lignes.append(
            f'  <text x="{X0 - 16}" y="{y + 9:.1f}" text-anchor="end" font-size="26" '
            f'fill="{COULEUR_GRADUATIONS}">{formate_euros(valeur)}</text>'
        )
    # Toutes les années, en deux rangées alternées : paires en haut, impaires en bas
    for i, annee in enumerate(YEARS):
        x = x_de(annee)
        lignes.append(
            f'  <line x1="{x:.1f}" y1="{Y1}" x2="{x:.1f}" y2="{Y1 + 6}" '
            f'stroke="{COULEUR_GRADUATIONS}" stroke-width="2"/>'
        )
        if i % 2 == 1:
            # Rappel discret reliant l'année à son libellé bas
            lignes.append(
                f'  <line x1="{x:.1f}" y1="{Y1 + 6}" x2="{x:.1f}" y2="{Y1 + 42}" '
                f'stroke="{COULEUR_GRILLE}" stroke-width="1"/>'
            )
            y_libelle = Y1 + 66
        else:
            y_libelle = Y1 + 34
        lignes.append(
            f'  <text x="{x:.1f}" y="{y_libelle}" text-anchor="middle" font-size="24" '
            f'fill="{COULEUR_GRADUATIONS}">{annee}</text>'
        )
    return lignes


def repere_inflation() -> list[str]:
    """Bande claire centrée sur 2022, année de forte inflation (toujours visible)."""
    x_gauche = x_de(ANNEE_INFLATION - 0.5)
    x_droite = x_de(ANNEE_INFLATION + 0.5)
    return [
        f'  <rect x="{x_gauche:.1f}" y="{Y0}" width="{x_droite - x_gauche:.1f}" '
        f'height="{Y1 - Y0}" fill="#ec6842" fill-opacity="0.10"/>',
        f'  <text x="{x_de(ANNEE_INFLATION):.1f}" y="{Y0 + 26}" text-anchor="middle" font-size="24" '
        f'font-style="italic" fill="#b4441f">Forte inflation</text>',
    ]


def repere_changement_source() -> list[str]:
    """Ligne pointillée en 2021 : changement de source brute (toujours visible)."""
    x = x_de(ANNEE_CHANGEMENT_SOURCE)
    return [
        f'  <line x1="{x:.1f}" y1="{Y0}" x2="{x:.1f}" y2="{Y1}" stroke="#8a5a00" stroke-width="2" '
        'stroke-dasharray="2 6" stroke-linecap="round"/>',
        f'  <text x="{x - 10:.1f}" y="{Y1 - 18}" text-anchor="end" font-size="24" '
        'font-style="italic" fill="#8a5a00">Changement de source brute</text>',
    ]


def courbes() -> list[str]:
    lignes = []
    for _, versant, couleur in COURBES:
        pts = points_courbe(SALAIRES[versant])
        pts_txt = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        lignes.append(
            f'  <polyline points="{pts_txt}" fill="none" stroke="{couleur}" stroke-width="5" '
            f'stroke-linejoin="round" stroke-linecap="round"/>'
        )
        for x, y in pts:
            lignes.append(
                f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{couleur}" '
                f'stroke="{COULEUR_CONTOUR}" stroke-width="3"/>'
            )
    return lignes


def lettres_fin(etiquettes: list[dict]) -> list[str]:
    lignes = []
    for e in etiquettes:
        lignes.append(f'  <circle cx="{X1 + 30}" cy="{e["y"]:.1f}" r="12" fill="{e["couleur"]}"/>')
        lignes.append(
            f'  <text x="{X1 + 56}" y="{e["y"] + 12:.1f}" font-size="34" font-weight="bold" '
            f'fill="{COULEUR_TEXTE}">{e["lettre"]}</text>'
        )
    return lignes


def couche_segur() -> list[str]:
    """Clic : repère du saut 2019 -> 2020 de la FPH."""
    fph = SALAIRES["FPH"]
    i_avant = YEARS.index(ANNEE_AVANT_SEGUR)
    i_apres = YEARS.index(ANNEE_SEGUR)
    hausse = (fph[i_apres] / fph[i_avant] - 1) * 100
    hausse_txt = f"{hausse:.1f}".replace(".", ",")

    # Ancrage sur le segment de saut, aux trois quarts du trajet
    t = 0.75
    ax = x_de(ANNEE_AVANT_SEGUR) + t * (x_de(ANNEE_SEGUR) - x_de(ANNEE_AVANT_SEGUR))
    ay = y_de(fph[i_avant]) + t * (y_de(fph[i_apres]) - y_de(fph[i_avant]))

    # Texte dans la zone vide située sous la FPH et au-dessus de la FPT
    texte_x = x_de(2013.5)
    texte_y = y_de(2420)
    depart_x, depart_y = 790.0, texte_y - 12

    return [
        '  <g class="fragment" data-fragment-index="2">',
        f'    <line x1="{x_de(ANNEE_SEGUR):.1f}" y1="{Y0}" x2="{x_de(ANNEE_SEGUR):.1f}" y2="{Y1}" '
        f'stroke="{COULEUR_GRADUATIONS}" stroke-width="2" stroke-dasharray="8 8"/>',
        f'    <line x1="{depart_x}" y1="{depart_y:.1f}" x2="{ax:.1f}" y2="{ay:.1f}" '
        f'stroke="{COULEUR_TEXTE}" stroke-width="2"/>',
        f'    <text x="{texte_x:.1f}" y="{texte_y:.1f}" font-size="28" fill="{COULEUR_TEXTE}">'
        f"Ségur de la santé (+{hausse_txt} %)</text>",
        "  </g>",
    ]


def couche_glisser(etiquettes: list[dict]) -> list[str]:
    """Glisser-déposer : zones de dépôt à droite des lettres, puis étiquettes FPE, FPT, FPH."""
    x = X1 + 82
    lignes = []
    for e in etiquettes:
        lignes.append(
            f'  <rect class="quiz-drop" data-answer="{e["versant"]}" x="{x}" y="{e["y"] - 26:.1f}" '
            f'width="128" height="52" rx="10" fill="none" stroke="{COULEUR_GRADUATIONS}" '
            'stroke-width="2" stroke-dasharray="8 6"/>'
        )
    for i, versant in enumerate(["FPE", "FPT", "FPH"]):
        lignes += [
            f'  <g class="quiz-tag" data-label="{versant}" tabindex="0" transform="translate({x},{260 + 80 * i})">',
            '    <rect width="128" height="52" rx="10" fill="#ffffff" stroke="#3b4f7d" stroke-width="3"/>',
            f'    <text x="64" y="36" text-anchor="middle" font-size="30" font-weight="bold" '
            f'fill="#3b4f7d">{versant}</text>',
            "  </g>",
        ]
    return lignes


def build_svg() -> str:
    etiquettes = etiquettes_fin()
    lignes = [
        f'<svg class="quiz-drag-svg" viewBox="0 0 {LARGEUR} {HAUTEUR}" width="100%" style="max-height: 540px; display: block; margin: 0 auto;" role="img" '
        'aria-labelledby="quiz-salaires-titre quiz-salaires-desc" '
        'xmlns="http://www.w3.org/2000/svg">',
        '  <title id="quiz-salaires-titre">Salaire net mensuel moyen dans la fonction publique, 2011-2024</title>',
        '  <desc id="quiz-salaires-desc">Trois courbes en euros constants 2024, notées A, B et C. '
        "Une ligne pointillée marque le changement de source brute en 2021 et une bande colorée "
        "marque l'année de forte inflation, 2022. Le public associe chaque courbe à son versant "
        "en faisant glisser les étiquettes FPE, FPT et FPH ; l'annotation du Ségur apparaît au clic. "
        "L'une des courbes progresse nettement en 2020.</desc>",
    ]
    lignes += grille_et_graduations()
    lignes += repere_inflation()
    lignes += repere_changement_source()
    lignes += courbes()
    lignes += lettres_fin(etiquettes)
    lignes += couche_segur()
    lignes += couche_glisser(etiquettes)
    lignes.append("</svg>")
    return "\n".join(lignes)


def build_bloc() -> str:
    return "```{=html}\n" + build_svg() + "\n```\n"


def verifie_donnees() -> None:
    for versant, serie in SALAIRES.items():
        if len(serie) != len(YEARS):
            raise ValueError(f"{versant} : {len(serie)} valeurs pour {len(YEARS)} années")


def main() -> None:
    verifie_donnees()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(build_bloc(), encoding="utf-8")
    print(f"Graphique écrit dans {OUTPUT}")


if __name__ == "__main__":
    main()
