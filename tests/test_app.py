import threading
import urllib.request
import uuid
from http.server import ThreadingHTTPServer

import pytest

from terrset_html.app import Gestionnaire, Memoire, convertir, lire_formulaire


def multipart(champs: dict, fichiers: list[tuple[str, str, bytes]]) -> tuple[str, bytes]:
    b = uuid.uuid4().hex
    corps = b""
    for k, v in champs.items():
        corps += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    for champ, nom, octets in fichiers:
        corps += (f'--{b}\r\nContent-Disposition: form-data; name="{champ}"; filename="{nom}"\r\n'
                  f"Content-Type: text/html\r\n\r\n").encode() + octets + b"\r\n"
    return f"multipart/form-data; boundary={b}", corps + f"--{b}--\r\n".encode()


def test_formulaire_et_conversion(ex):
    octets = ex("tallinn/errmat_VALIDATION_CL_RF.html").read_bytes()  # ISO-8859-1, gardé tel quel
    ct, corps = multipart({"style": "latex"}, [("exports", "errmat.html", octets),
                                               ("classes", "classes.toml", ex("tallinn/classes.toml").read_bytes())])
    champs, fichiers = lire_formulaire(ct, corps)
    assert champs == {"style": "latex"}
    assert fichiers[0][1:] == ("errmat.html", octets)
    rapports, ignores = convertir([(n, o) for c, n, o in fichiers if c == "exports"], fichiers[1][2])
    assert not ignores and rapports[0]["fr"]["module"] == "ERRMAT"
    assert rapports[0]["fr"]["classes_source"] == "classes.toml"
    assert rapports[0]["en"]["titre"].startswith("Confusion matrix")
    rapports, ignores = convertir([("x.html", b"<html><title>Bonjour</title></html>")], None)
    assert not rapports and "pas un export TerrSet" in ignores[0][1]["fr"]
    assert "not a recognised TerrSet export" in ignores[0][1]["en"]


@pytest.fixture
def serveur():
    Gestionnaire.memoire = Memoire()
    s = ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_address[1]}"
    s.shutdown()
    s.server_close()


def test_application(serveur, ex):
    accueil = urllib.request.urlopen(serveur + "/").read().decode()
    assert 'name="exports"' in accueil and "Glissez ici" in accueil
    ct, corps = multipart({"style": "tallinn", "palette": "bleu"}, [("exports", "ctab1.html", ex("l3/ctab1.html").read_bytes())])
    rep = urllib.request.urlopen(urllib.request.Request(serveur + "/convertir", corps, {"Content-Type": ct}))
    assert "/rapport/" in rep.url  # redirection vers la page produite
    page = rep.read().decode()
    assert "barre-app" in page and "#08306b" in page and "Charte du projet Tallinn" in page
    enregistree = urllib.request.urlopen(rep.url.replace("?", "/telecharger?"))
    assert "attachment" in enregistree.headers["Content-Disposition"]
    assert 'class="barre-app"' not in enregistree.read().decode()


def test_changer_de_langue(serveur, ex):
    ct, corps = multipart({"langue": "en"}, [("exports", "RF.html", ex("tallinn/RF.html").read_bytes())])
    rep = urllib.request.urlopen(urllib.request.Request(serveur + "/convertir", corps, {"Content-Type": ct}))
    page = rep.read().decode()
    assert '<html lang="en">' in page and "94.10%" in page
    # la même page, en français, sans redéposer le fichier ; le choix est retenu
    rep_fr = urllib.request.urlopen(rep.url.replace("langue=en", "langue=fr"))
    page = rep_fr.read().decode()
    assert '<html lang="fr">' in page and "94,10\u00a0%" in page
    assert "langue=fr" in rep_fr.headers["Set-Cookie"]
    accueil = urllib.request.urlopen(urllib.request.Request(serveur + "/", headers={"Cookie": "langue=en"}))
    assert "Drop the TerrSet HTML export here" in accueil.read().decode()
    accueil = urllib.request.urlopen(urllib.request.Request(serveur + "/?langue=xx", headers={"Cookie": "langue=zz"}))
    assert "Glissez ici" in accueil.read().decode()  # valeurs inconnues : français
