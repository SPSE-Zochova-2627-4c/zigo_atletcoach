# Automatické testy. Spustíš ich príkazom: pytest
import pytest

import databaza
from app import app


@pytest.fixture
def klient(tmp_path):
    """Pred každým testom: prázdna databáza v dočasnom priečinku a „prehliadač“ na skúšanie stránok."""
    databaza.SUBOR = str(tmp_path / "test.db")   # testy nesiahnu na skutočnú databázu
    databaza.vytvor_tabulky()
    return app.test_client()


def registruj(klient, meno, rola="zverenec"):
    return klient.post("/registracia", data={"meno": meno, "heslo": "tajne123", "rola": rola})


def prihlas(klient, meno, heslo="tajne123"):
    return klient.post("/prihlasenie", data={"meno": meno, "heslo": heslo})


def test_domov_sa_zobrazi(klient):
    odpoved = klient.get("/")
    assert odpoved.status_code == 200
    assert "AtletCoach" in odpoved.text


def test_prvy_pouzivatel_je_admin(klient):
    registruj(klient, "tomas")
    prihlas(klient, "tomas")
    assert klient.get("/admin").status_code == 200


def test_zverenec_nevidi_cudzie_stranky(klient):
    registruj(klient, "tomas")        # prvý = administrátor
    registruj(klient, "jano")         # druhý = zverenec
    prihlas(klient, "jano")
    assert klient.get("/profil").status_code == 200
    assert klient.get("/zverenci").status_code == 403
    assert klient.get("/admin").status_code == 403


def test_trener_vidi_zverencov_ale_nie_admina(klient):
    registruj(klient, "tomas")
    registruj(klient, "kovac", rola="trener")
    prihlas(klient, "kovac")
    assert klient.get("/zverenci").status_code == 200
    assert klient.get("/admin").status_code == 403


def test_neprihlaseneho_posle_na_prihlasenie(klient):
    odpoved = klient.get("/profil")
    assert odpoved.status_code == 302
    assert "/prihlasenie" in odpoved.headers["Location"]


def test_zle_heslo(klient):
    registruj(klient, "tomas")
    odpoved = prihlas(klient, "tomas", heslo="zleheslo")
    assert "Zlé meno alebo heslo" in odpoved.text


def test_heslo_sa_neuklada_priamo(klient):
    registruj(klient, "tomas")
    riadok = databaza.sql("SELECT heslo_hash FROM pouzivatel WHERE meno = 'tomas'")[0]
    assert riadok["heslo_hash"] != "tajne123"


def test_nikto_sa_nezaregistruje_ako_admin(klient):
    registruj(klient, "tomas")
    registruj(klient, "hacker", rola="admin")
    riadok = databaza.sql("SELECT rola FROM pouzivatel WHERE meno = 'hacker'")[0]
    assert riadok["rola"] == "zverenec"
