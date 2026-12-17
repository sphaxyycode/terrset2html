# Version 0.4.0 (décembre 2026)

- Lecture tolérante des exports HTML de TerrSet : ERRMAT, DECISIONFOREST, MAKESIG, AREA, CROSSTAB et PCA. Les autres modules sont repris tels quels.
- Application locale `terrset2html-app` : on glisse un ou plusieurs exports dans le navigateur et les pages mises en forme s'affichent ; choix du style, des couleurs et d'un `classes.toml`, enregistrement de la page ou du lot en `.zip`. Bibliothèque standard seulement.
- Ligne de commande `terrset2html`, avec les options `--style`, `--palette` et `--langue`.
- Deux styles de page : LaTeX (Latin Modern, tableaux booktabs, sections numérotées) et Tallinn (bandeau aux couleurs des classes, panneaux blancs, jauges sous les précisions par classe, police Carlito). Les polices sont intégrées aux pages.
- Matrices dessinées en figure SVG dans le style d'une carte de chaleur matplotlib, avec transposition et tableau détaillé.
- Export PNG et CSV de chaque bloc, tri des tableaux.
- Français et anglais : textes, nombres, dates et CSV ; `nom_en` facultatif dans `classes.toml`.
- 30 tests.
