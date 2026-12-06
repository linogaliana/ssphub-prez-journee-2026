# Le data engineer en conditions réelles

*Dompter un pipeline de production statistique*, une présentation de Lino Galiana.

👉 **[Voir les slides](https://linogaliana.github.io/ssphub-prez-journee-2026/)**

Comment passer d'un empilement de scripts à une chaîne de production statistique fiable ? À partir d'un cas réel, SIASP (les données sur l'emploi et les salaires dans la fonction publique), la présentation montre ce que le data engineering apporte à la statistique publique :

- **les rôles** dans une production statistique et l'organisation actuelle de SIASP ;
- **les principes** du data engineering : cycle de vie des données et bonne architecture ;
- **le DataOps en pratique** : tester, observer, versionner, documenter ;
- **une stack légère** : Parquet, DuckDB, stockage et calcul découplés dans le *cloud*.

Avec deux quiz en ouverture, pour se mettre en jambes.

## Compiler les slides

```bash
quarto render
```

Les slides sont générées dans `_output/`. Elles sont publiées sur GitHub Pages à chaque push sur `main`.
