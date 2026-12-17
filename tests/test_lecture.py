from terrset_html.lecture import decoder, deplier_document_write, lire, nettoyer, type_de_module


def test_decodage_iso_8859_1():
    assert decoder("étang".encode("latin-1")) == "étang"
    assert decoder("étang".encode("utf-8")) == "étang"


def test_document_write_est_deplie():
    html = '<SCRIPT LANGUAGE="JavaScript">\ndocument.write("<td>1</td>")\n</SCRIPT>' \
           '<SCRIPT>document.write("<p id=\\x22small\\x22>Chi")</SCRIPT>'
    assert deplier_document_write(html) == '<td>1</td><p id="small">Chi'


def test_balises_invalides_et_fins_repetees():
    sale = '<td>5428.98</text-align: center></td></body></html><tr><td>2</td></body></html>'
    propre = nettoyer(sale)
    assert "text-align" not in propre
    assert "</body>" not in propre and "</html>" not in propre
    assert "<td>2</td>" in propre


def test_type_de_chaque_exemple(ex):
    attendus = {
        "tallinn/errmat_VALIDATION_CL_RF.html": "errmat",
        "tallinn/RF.html": "decisionforest",
        "tallinn/noms_signatures_EMReport.html": "makesig",
        "l3/Area1.html": "area",
        "l3/ctab1.html": "crosstab",
        "l3/t-mode1.html": "pca",
    }
    for nom, module in attendus.items():
        assert type_de_module(lire(ex(nom))) == module, nom


def test_makesig_mal_forme_garde_toutes_les_lignes(ex):
    # 5 </html> dans le fichier : html5lib seul perdrait les lignes 2 à 5
    doc = lire(ex("l3/makesig_EMReport.html"))
    lignes = doc.tableaux()[0].textes()
    assert [l[0] for l in lignes[1:]] == ["1", "2", "3", "4", "5"]


def test_crosstab_cellules_ecrites_en_javascript(ex):
    doc = lire(ex("l3/ctab1.html"))
    lignes = doc.tableaux()[0].textes()
    assert lignes[0] == ["Category", "1", "2", "3", "4", "Total"]
    assert lignes[1][:2] == ["1", "50128"]
