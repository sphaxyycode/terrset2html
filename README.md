# terrset-html

Application qui transforme les exports HTML bruts de **TerrSet** (bouton « Save to File » de la fenêtre *Module Results*) en pages lisibles, autonomes et interactives, mises en forme comme un article LaTeX ou dans un style de rapport cartographique, **en français ou en anglais**. On dépose le fichier dans le navigateur, la page mise en forme s'affiche aussitôt ; on peut aussi traiter des dossiers entiers en ligne de commande.

```bash
terrset2html-app                      # ouvre l'application : glissez-y l'export de TerrSet
terrset2html mon_projet_terrset/ -o rapports/   # ou tout un dossier d'un coup
```

![Application : dépôt d'un export](captures/app_accueil.png)

| Avant : l'export de TerrSet | Après : la page produite |
|---|---|
| ![Export ERRMAT brut](captures/avant_errmat.png) | ![Page ERRMAT mise en forme](captures/apres_errmat.png) |
| ![Export CROSSTAB brut](captures/avant_crosstab.png) | ![Page CROSSTAB mise en forme](captures/apres_crosstab.png) |

Chaque matrice est dessinée comme une carte de chaleur de type matplotlib, et se télécharge en PNG d'un clic :

| Matrice de confusion (ERRMAT) | Tableau croisé (CROSSTAB) |
|---|---|
| ![Figure PNG de la matrice de confusion](captures/png_matrice_errmat.png) | ![Figure PNG du tableau croisé](captures/png_matrice_crosstab.png) |

## Pourquoi

Les exports de TerrSet sont en HTML 3.2, encodés en ISO-8859-1, avec des tableaux gris où les classes ne sont que des numéros. Plusieurs sont mal formés : MAKESIG répète `</body></html>` après chaque ligne, AREA contient des balises `</text-align: center>`, CROSSTAB écrit chaque cellule avec `document.write` (un analyseur HTML n'y voit aucune donnée). ERRMAT ne propose pas d'export CSV : il fallait passer par le presse-papiers et un tableur, puis transposer à la main.

`terrset2html` lit ces fichiers malgré leurs défauts, en extrait les données, ajoute les indicateurs que TerrSet n'affiche pas, et produit une page par export plus un index.

## Ce que fait chaque page

| Module TerrSet | Page produite |
|---|---|
| **ERRMAT** (matrice de confusion) | chiffres clés (précision globale avec son intervalle de confiance, Kappa, F1 macro) ; figure de la matrice (lignes = classe réelle, colonnes = classe prédite, effectif et part de la classe réelle dans chaque cellule, échelle rouge de 0 à 100 %, précision globale dans le titre), transposable, avec le tableau détaillé des totaux et des erreurs d'omission et de commission ; tableau des précisions producteur et utilisateur, du F1 et du KIA par classe ; intervalles de confiance |
| **DECISIONFOREST** (forêt aléatoire) | précision et *skill* hors sac (OOB), nombre d'arbres, variables explicatives, fichier d'entraînement |
| **MAKESIG** (signatures) | taille des échantillons par classe avec barres, total, classes sous la taille minimale ; les lignes répétées par TerrSet sont retirées et signalées |
| **AREA** (surfaces) | surface et part de chaque catégorie, barres aux couleurs des classes, total |
| **CROSSTAB** (tableau croisé) | figure de la matrice de changement « de → vers » (part de chaque catégorie de départ, échelle verte), transposable ; Kappa, V de Cramér et χ² ; liste triable des changements de catégorie |
| **PCA** (dont le mode T) | variance expliquée et cumulée, courbe SVG des chargements dans le temps, tableau des chargements |
| autre module | titres, textes et tableaux repris tels quels, mis en forme |

**Mise en forme dynamique** : les pages sont générées automatiquement pour tout un dossier, et elles réagissent dans le navigateur, avec quelques lignes de JavaScript sans dépendance :
- tri de chaque tableau en cliquant sur un en-tête ;
- survol des matrices : info-bulle avec les deux classes, l'effectif et sa part ;
- transposition des matrices ;
- bouton **PNG** sur chaque bloc : la figure de la matrice telle qu'affichée (en double résolution, prête pour un rapport ou une présentation), ou le tableau, la courbe et leurs notes pour les autres blocs ;
- bouton CSV sur chaque tableau (séparateur `;` et virgule décimale en français, virgule et point décimal en anglais).

Les fichiers téléchargés portent le nom de l'export et du bloc, par exemple `errmat_VALIDATION_CARTE_OCS_RF_matrice-de-confusion.png`. L'export PNG passe par un canevas du navigateur, sans bibliothèque ni connexion ; Safari peut refuser de convertir les tableaux, qui sont alors livrés en SVG (les figures des matrices, elles, passent partout).

Chaque page est **un seul fichier** (CSS et JavaScript intégrés, aucune ressource externe), lisible hors ligne, sur téléphone, et imprimable en A4. Sans JavaScript, tout reste lisible.

Les chiffres clés indiquent leur origine : « TerrSet » quand la valeur est lue dans l'export, « calculé » quand elle est dérivée par l'outil (F1, totaux, parts…). Pour ERRMAT, la précision producteur et la précision utilisateur viennent des erreurs d'omission et de commission de TerrSet (1 − erreur) ; le Kappa recalculé depuis la matrice est vérifié dans les tests.

## L'application

`terrset2html-app` (ou `terrset2html` sans argument) lance un petit serveur sur cet ordinateur et ouvre `http://127.0.0.1:8460` dans le navigateur :

1. dans TerrSet, enregistrez le résultat du module avec *Save to File* ;
2. glissez le fichier HTML sur la page (ou cliquez pour le choisir ; plusieurs fichiers à la fois sont acceptés) ;
3. la page mise en forme s'ouvre : téléchargez les figures et les tableaux en PNG ou en CSV, ou enregistrez la page entière (un seul fichier HTML, lisible hors ligne). Pour plusieurs exports, une page de lot les liste et propose un `.zip` de toutes les pages.

Avant le dépôt, on peut choisir le style (LaTeX ou charte Tallinn), les couleurs des matrices et un fichier `classes.toml` pour nommer les classes. Le bouton **FR / EN** en haut de la page change la langue de l'application et de la page produite, sans redéposer le fichier ; le choix est retenu pour la fois suivante. Les fichiers déposés sont lus dans un dossier temporaire puis effacés ; les pages produites restent en mémoire jusqu'à l'arrêt de l'application (Ctrl+C). Le serveur n'écoute que sur cet ordinateur (`--langue en` pour démarrer en anglais, `--hote` pour changer d'adresse, `--port` pour changer de port, `--sans-navigateur` pour ne pas ouvrir le navigateur). Il n'utilise que la bibliothèque standard de Python.

## Installation

Python 3.11 ou plus récent.

```bash
git clone <ce dépôt> terrset-html
cd terrset-html
python3 -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -e .
```

Dépendances : `beautifulsoup4` et `html5lib` (lecture tolérante), `jinja2` (gabarits).

## Utilisation

```bash
# un dossier entier (parcouru récursivement) : une page par export + index.html
terrset2html exemples/exports -o rapports/

# un seul fichier
terrset2html errmat_VALIDATION_CL_RF.html -o rapports/

# avec les noms et couleurs des classes, et un CSV par tableau
terrset2html exports/ -o rapports/ --classes classes.toml --csv
```

| Option | Rôle |
|---|---|
| `-o`, `--sortie` | dossier de sortie (défaut : `sortie_html`) ; l'arborescence du dossier d'entrée est conservée |
| `-c`, `--classes` | fichier TOML des noms et couleurs des classes |
| `--csv` | écrit aussi un CSV par tableau (séparateur virgule, point décimal, pour R ou Python) |
| `--palette` | couleurs des matrices : `rouge`, `vert`, `bleu` ou `violet` (défaut : rouge pour ERRMAT, vert pour CROSSTAB) |
| `--style` | `latex` (défaut : police Latin Modern, mise en page d'article) ou `tallinn` (charte du projet Tallinn) |
| `--langue` (ou `--lang`) | langue des pages : `fr` (défaut) ou `en` |
| `--titre` | titre de la page d'index |
| `-q` | n'affiche que les erreurs |

On peut aussi lancer `python -m terrset_html …`. Les fichiers HTML qui ne sont pas des exports TerrSet sont ignorés, de même que les pages déjà produites par l'outil.

### Noms et couleurs des classes

TerrSet ne désigne les classes que par leur numéro dans ERRMAT et CROSSTAB, et le plus souvent dans AREA. Un fichier `classes.toml` les nomme :

```toml
[classes.1]
nom = "Eau"
nom_en = "Water"      # facultatif : nom utilisé dans les pages en anglais
couleur = "#2166AC"

[classes.4]
nom = "Forêt"
couleur = "#0E4D24"
```

S'il s'appelle `classes.toml` et se trouve dans le dossier des exports (ou un dossier parent), il est pris automatiquement. Sans fichier, les numéros restent affichés et les couleurs suivent la palette du projet Tallinn. Exemple complet : [`exemples/exports/tallinn/classes.toml`](exemples/exports/tallinn/classes.toml).

## Style des pages

Par défaut (`--style latex`), les pages ressemblent à un article LaTeX :
- police **Latin Modern**, la version OpenType des Computer Modern de Knuth, la police par défaut de LaTeX ; elle est intégrée à chaque page (sous-ensemble woff2 de 108 Ko), qui reste un seul fichier lisible hors ligne ;
- titre centré comme `\maketitle`, sections numérotées, petites capitales, espace fine avant « % » et entre les milliers ;
- tableaux façon `booktabs` (filets horizontaux seulement), légendes « Figure n », notes en pied de page ;
- figures des matrices dans le style d'une carte de chaleur matplotlib avec `text.usetex` : cellules sans grille dans un cadre noir, étiquettes « C1 » suivies du nom de la classe, barre de couleur à droite, échelles séquentielles de ColorBrewer (`Reds`, `Greens`, `Blues`, `Purples` de matplotlib) ; le texte d'une cellule passe en blanc au-delà de 40 %. Les PNG gardent la police.

Les polices sont dans [`terrset_html/statique/polices/`](terrset_html/statique/polices/) avec leur licence (GUST Font License) et la façon dont les sous-ensembles ont été faits ; comme le demande la licence, ils sont renommés « T2H LM Roman ».

`--style tallinn` part de la charte du rapport et de la présentation du projet Tallinn :
- bandeau bleu nuit `#1F3A4D` surmonté des couleurs des 7 classes `#2166AC` `#E8414A` `#F7B6D2` `#0E4D24` `#E8C547` `#9A8F80` `#7A2E7A`, panneaux blancs sur fond gris bleu, bleu acier `#2F6F8F` pour les liens ;
- police Carlito, libre et de mêmes dimensions que Calibri, intégrée aux pages (88 Ko) : le rendu est le même sur tous les ordinateurs ;
- premier chiffre clé mis en avant, petite jauge sous les précisions par classe ;
- figures des matrices avec la même police, un filet blanc entre les cellules et la couleur de chaque classe à côté de son nom.

Feuilles de style : [`latex.css`](terrset_html/statique/latex.css) et [`charte_tallinn.css`](terrset_html/statique/charte_tallinn.css).

### Style Tallinn

![Page ERRMAT, style Tallinn, en anglais](captures/apres_errmat_tallinn_en.png)

## Anglais

`--langue en`, ou le bouton EN de l'application, traduit toute la page : titres, colonnes, notes, figures, boutons, et les conventions d'écriture (`1,234`, `94.9%`, date, CSV). Les noms des classes suivent `nom_en` s'il est donné dans `classes.toml`. Les textes repris de l'export (noms de fichiers, légendes, modules non reconnus) restent tels quels, comme les messages de la ligne de commande, en français.

Les textes sont écrits en français dans le code, passés à `T("…")`, et leur traduction est dans [`langues.py`](terrset_html/langues.py) ; un test échoue si l'un d'eux n'est pas traduit.

## Exemples

[`exemples/exports/`](exemples/exports/) contient de vrais exports, copiés sans modification (ils ne contiennent que des noms de fichiers raster, aucune donnée personnelle) :
- `tallinn/` : projet d'occupation du sol de Tallinn en 2011 (Landsat 7, M2) : deux matrices ERRMAT, le rapport DECISIONFOREST et les signatures MAKESIG ;
- `l3/` : exercices de licence : AREA, CROSSTAB (cellules en `document.write`), PCA en mode T sur une série d'images NOAA, et trois MAKESIG mal formés (fin de document répétée, accents en ISO-8859-1, rapports ajoutés les uns aux autres).

Les pages produites sont dans [`exemples/sorties/`](exemples/sorties/) (ouvrir `index.html`).

![Index des exemples](captures/index.png)

![Analyse en composantes principales en mode T](captures/apres_pca.png)

## Tests

```bash
pip install -e ".[test]"
pytest
```

Les tests vérifient la lecture des fichiers mal formés et les valeurs des exemples, par exemple le Kappa de 0,910113 de la classification CL_RF, ou la précision globale de 94,9 % et le Kappa de 0,939 de la carte finale de Tallinn, ainsi que les figures des matrices (titres, parts par ligne, échelles de couleur), les boutons PNG, les deux styles, les deux langues et l'application (formulaire de dépôt, conversion, page enregistrée sans la barre de l'application).

Une première version a aussi été lancée sur les 38 exports TerrSet différents trouvés dans mes dossiers de cours (L3 et M2, doublons exclus) : 38 pages produites, aucune erreur.

## Organisation du code

```
terrset_html/
  lecture.py        décodage, dépliage des document.write, nettoyage, html5lib, type de module
  modules/          un analyseur par module (errmat, decisionforest, makesig, area, crosstab, pca, generique)
  calculs.py        précision globale, Kappa, PA, UA, F1 à partir d'une matrice
  modele.py         modèle intermédiaire (dictionnaires) entre lecture et affichage
  langues.py        français et anglais
  figure.py         figure SVG des matrices (carte de chaleur, barre de couleur, palettes)
  classes.py        noms et couleurs des classes (TOML)
  rendu.py          Jinja2, pages, styles, polices intégrées et CSV
  app.py            application locale (dépôt des exports dans le navigateur)
  gabarits/         base, rapport, sections, index, accueil et barre de l'application
  statique/         latex.css, charte_tallinn.css, app.css, interactions.js (tri, survol,
                    transposition, CSV, PNG), polices/ (Latin Modern et Carlito en woff2)
```

## Limites

- Seuls les six modules ci-dessus ont des analyseurs dédiés ; les autres sont repris tels quels.
- Les libellés anglais de TerrSet sont traduits pour les modules connus ; un export dans une autre langue d'interface ne serait reconnu que par son `<title>`.
- Les noms de classes ne sont pas lus dans les fichiers `.rdc` de TerrSet : il faut un `classes.toml`.

## Licence et mentions

Code sous licence MIT (voir [`LICENSE`](LICENSE)). Les exports d'exemple sont mes propres résultats de cours. Les polices Latin Modern (B. Jackowski et J. M. Nowacki, GUST e-foundry) sont distribuées sous GUST Font License ; Carlito (Ł. Dziedzic, tyPoland), renommée « T2H Sans », sous SIL Open Font License 1.1.

TerrSet est un logiciel de Clark Labs (Clark University). Cet outil est indépendant : il n'est ni affilié ni approuvé par Clark Labs, et ne contient aucun fichier du logiciel.

Syphax Mohammedi, Master GEOPRAD, Université Côte d'Azur (novembre et décembre 2026).

Contenu de la version : [`CHANGELOG.md`](CHANGELOG.md).
