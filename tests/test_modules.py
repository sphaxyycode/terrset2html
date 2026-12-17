import pytest

from terrset_html.calculs import indicateurs_matrice
from terrset_html.classes import charger
from terrset_html.cli import analyser_fichier
from terrset_html.lecture import lire
from terrset_html.modules.errmat import lire_matrice


def chiffre(r, libelle):
    return next(c["valeur"] for c in r["chiffres"] if c["libelle"] == libelle)


def test_errmat_cl_rf_valeurs_de_terrset(ex):
    m = lire_matrice(lire(ex("tallinn/errmat_VALIDATION_CL_RF.html")).tableaux()[0])
    assert m["cats_c"] == [str(i) for i in range(1, 8)]
    assert m["valeurs"][1][:3] == [0, 630, 9]
    assert m["err_globale"] == pytest.approx(0.075241)
    r = analyser_fichier(ex("tallinn/errmat_VALIDATION_CL_RF.html"))
    assert chiffre(r, "Kappa global") == "0,910"
    assert chiffre(r, "Précision globale") == "92,5 %"


def test_errmat_carte_finale_retrouve_le_rapport_tallinn(ex):
    # rapport Tallinn : précision globale 94,9 % et Kappa 0,939 pour la carte finale
    r = analyser_fichier(ex("tallinn/errmat_VALIDATION_CARTE_OCS_RF.html"))
    assert chiffre(r, "Précision globale") == "94,9 %"
    assert chiffre(r, "Kappa global") == "0,939"
    m = lire_matrice(lire(ex("tallinn/errmat_VALIDATION_CARTE_OCS_RF.html")).tableaux()[0])
    ind = indicateurs_matrice(m["valeurs"])
    assert ind["kappa"] == pytest.approx(0.938791, abs=1e-5)       # Kappa recalculé = Kappa de TerrSet
    assert 1 - ind["pa"][1] == pytest.approx(m["err_o"][1], abs=1e-6)  # PA = 1 − ErrorO
    assert 1 - ind["ua"][6] == pytest.approx(m["err_c"][6], abs=1e-6)  # UA = 1 − ErrorC


def test_errmat_noms_de_classes(ex):
    classes = charger(ex("tallinn/classes.toml"))
    r = analyser_fichier(ex("tallinn/errmat_VALIDATION_CL_RF.html"), classes)
    vue = r["sections"][0]["vues"][0]
    assert vue["lignes"][3]["entete"]["t"] == "4 · Forêt"
    assert vue["entetes"][0]["couleur"] == "#2166AC"
    assert len(r["sections"][0]["vues"]) == 2  # vue TerrSet + vue transposée


def test_indicateurs_matrice_simple():
    ind = indicateurs_matrice([[8, 2], [2, 8]])
    assert ind["precision_globale"] == pytest.approx(0.8)
    assert ind["kappa"] == pytest.approx(0.6)
    assert ind["f1_macro"] == pytest.approx(0.8)


def test_decisionforest(ex):
    r = analyser_fichier(ex("tallinn/RF.html"))
    assert chiffre(r, "Précision hors sac (OOB)") == "94,10 %"
    assert chiffre(r, "Arbres") == "200"
    assert chiffre(r, "Variables explicatives") == "9"


def test_makesig_accents_et_doublons(ex):
    r = analyser_fichier(ex("l3/MakeSigNamesFile_EMReport.html"))
    noms = [l[1]["t"] for l in r["sections"][0]["lignes"]]
    assert "étang" in noms and "Toits parisiens" in noms
    r = analyser_fichier(ex("l3/makesig_rapports_repetes.html"))
    assert len(r["sections"][0]["lignes"]) == 9
    assert r["avertissements"]  # lignes répétées signalées


def test_area(ex):
    r = analyser_fichier(ex("l3/Area1.html"))
    lignes = r["sections"][0]["lignes"]
    assert len(lignes) == 4
    assert lignes[1][1]["t"] == "eau"
    assert sum(l[2]["v"] for l in lignes) == pytest.approx(37917.09)


def test_crosstab(ex):
    r = analyser_fichier(ex("l3/ctab1.html"))
    assert chiffre(r, "Kappa global") == "0,2561"
    assert chiffre(r, "V de Cramér") == "0,4086"
    assert chiffre(r, "Pixels comparés") == "421 301"
    assert "rc1985" in r["titre"] and "rc2024" in r["titre"]


def test_pca(ex):
    r = analyser_fichier(ex("l3/t-mode1.html"))
    assert chiffre(r, "Variance de C1") == "72,2 %"
    assert chiffre(r, "Images en entrée") == "612"
    assert any(s["type"] == "courbe" for s in r["sections"])
