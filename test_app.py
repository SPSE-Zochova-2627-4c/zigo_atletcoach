# Automatické testy. Spustíš ich príkazom: pytest
import io

import pytest

import app as appka
import databaza
from app import app
from casy import cas_na_sekundy, datum_sk, sekundy_na_cas


@pytest.fixture
def klient(tmp_path):
    """Pred každým testom: prázdna databáza v dočasnom priečinku a „prehliadač“ na skúšanie stránok."""
    databaza.SUBOR = str(tmp_path / "test.db")   # testy nesiahnu na skutočnú databázu
    databaza.vytvor_tabulky()
    appka.ZLE_POKUSY.clear()                     # zlé pokusy o prihlásenie z iného testu sa nepočítajú
    return app.test_client()


def registruj(klient, meno, rola="zverenec"):
    return klient.post("/registracia", data={"meno": meno, "heslo": "tajne123", "rola": rola})


def prihlas(klient, meno, heslo="tajne123"):
    return klient.post("/prihlasenie", data={"meno": meno, "heslo": heslo})


def test_domov_sa_zobrazi(klient):
    odpoved = klient.get("/")
    assert odpoved.status_code == 200
    assert "AthleteCoach" in odpoved.text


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


# ---------- Fáza 2: zverenci, výsledky a osobné rekordy ----------

def jano_id():
    return databaza.sql("SELECT id FROM pouzivatel WHERE meno = 'jano'")[0]["id"]


def pridaj_vysledok(klient, cas, disciplina="400 m"):
    return klient.post(f"/zverenec/{jano_id()}",
                       data={"disciplina": disciplina, "cas": cas, "datum": "2026-06-14", "preteky": "MSR"})


def test_prevod_casov():
    assert cas_na_sekundy("47.40") == 47.4
    assert cas_na_sekundy("47,40") == 47.4
    assert cas_na_sekundy("1:52.30") == 112.3
    assert cas_na_sekundy("rýchlo") is None
    assert cas_na_sekundy("0") is None
    assert sekundy_na_cas(47.4) == "47.40"
    assert sekundy_na_cas(112.3) == "1:52.30"
    assert sekundy_na_cas(62.05) == "1:02.05"
    assert datum_sk("2026-06-14") == "14. 6. 2026"


def test_trener_vidi_zverenca_az_po_potvrdeni(klient):
    registruj(klient, "tomas")
    registruj(klient, "kovac", rola="trener")
    registruj(klient, "jano")
    prihlas(klient, "kovac")
    klient.post("/zverenci", data={"meno": "jano"})              # tréner pošle žiadosť
    assert klient.get(f"/zverenec/{jano_id()}").status_code == 403
    prihlas(klient, "jano")
    klient.post("/prijat-trenera")                               # zverenec ju potvrdí
    prihlas(klient, "kovac")
    assert klient.get(f"/zverenec/{jano_id()}").status_code == 200


def test_zverenec_moze_odmietnut_trenera(klient):
    registruj(klient, "tomas")
    registruj(klient, "kovac", rola="trener")
    registruj(klient, "jano")
    prihlas(klient, "kovac")
    klient.post("/zverenci", data={"meno": "jano"})
    prihlas(klient, "jano")
    klient.post(f"/odpojit/{jano_id()}")
    assert databaza.sql("SELECT id FROM trener_zverenec") == []


def test_zverenec_nevidi_ineho_zverenca(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    registruj(klient, "fero")
    prihlas(klient, "fero")
    assert klient.get(f"/zverenec/{jano_id()}").status_code == 403


def test_admin_vidi_vsetkych_zverencov(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "tomas")
    assert "jano" in klient.get("/zverenci").text


def test_osobny_rekord_je_najlepsi_cas(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    for cas in ["48.10", "47.40", "49.00"]:
        pridaj_vysledok(klient, cas)
    rekord = databaza.sql("SELECT MIN(cas) AS najlepsi FROM vysledok")[0]["najlepsi"]
    assert rekord == 47.4
    assert "47.40" in klient.get(f"/zverenec/{jano_id()}").text


def test_zly_cas_sa_neulozi(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    pridaj_vysledok(klient, "rýchlo")
    assert databaza.sql("SELECT id FROM vysledok") == []


def test_uprava_a_zmazanie_vysledku(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    pridaj_vysledok(klient, "48.10")
    vysledok_id = databaza.sql("SELECT id FROM vysledok")[0]["id"]
    klient.post(f"/vysledok/{vysledok_id}",
                data={"disciplina": "400 m", "cas": "47.95", "datum": "2026-06-14", "preteky": "MSR"})
    assert databaza.sql("SELECT cas FROM vysledok")[0]["cas"] == 47.95
    klient.post(f"/vysledok/{vysledok_id}/zmazat")
    assert databaza.sql("SELECT id FROM vysledok") == []


def test_cudzi_vysledok_sa_neda_zmazat(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    registruj(klient, "fero")
    prihlas(klient, "jano")
    pridaj_vysledok(klient, "11.20", disciplina="100 m")
    vysledok_id = databaza.sql("SELECT id FROM vysledok")[0]["id"]
    prihlas(klient, "fero")
    assert klient.post(f"/vysledok/{vysledok_id}/zmazat").status_code == 403
    assert len(databaza.sql("SELECT id FROM vysledok")) == 1


# ---------- Fáza 3: analýza videa ----------

def test_analyza_videa_sa_ulozi_a_zobrazi(klient, monkeypatch, tmp_path):
    """Skutočná analýza potrebuje video a model kostry, preto ju v teste nahradíme falošnou."""
    def falosna_analyza(cesta, fps, vyska_cm, priecinok, kod, disciplina):
        return {"kroky": [{"noha": "ľavá", "dopad": 10, "odraz": 34, "kontakt_ms": 100,
                           "koleno": 160, "holen": 5, "trup": 6}],
                "priemer": {"kontakt_ms": 100, "trup": 6}, "fps": 240}
    monkeypatch.setattr("app.analyzuj_video", falosna_analyza)
    monkeypatch.setattr("app.VIDEA", str(tmp_path))
    registruj(klient, "tomas")
    registruj(klient, "jano")
    registruj(klient, "fero")
    prihlas(klient, "jano")
    odpoved = klient.post("/video", data={"zverenec_id": jano_id(), "vyska_cm": "182", "fps": "",
                                          "disciplina": "šprint", "video": (io.BytesIO(b"video"), "beh.mp4")})
    assert odpoved.status_code == 302                   # po analýze presmeruje na výsledok
    adresa = odpoved.headers["Location"]
    stranka = klient.get(adresa).text
    assert "Kontakt so zemou" in stranka and "beh.mp4" in stranka
    prihlas(klient, "fero")
    assert klient.get(adresa).status_code == 403        # cudzí zverenec analýzu neuvidí


def test_video_bez_spravnej_pripony(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    odpoved = klient.post("/video", data={"zverenec_id": jano_id(), "vyska_cm": "182", "fps": "",
                                          "disciplina": "šprint", "video": (io.BytesIO(b"text"), "poznamky.txt")})
    assert "Vyber video" in odpoved.text
    assert databaza.sql("SELECT id FROM analyza") == []


# ---------- Fáza 5: kalendár tréningov a grafy výkonnosti ----------

def trener_a_jano(klient):
    """Administrátor tomas, tréner kovac a zverenec jano, ktorý trénera potvrdil."""
    registruj(klient, "tomas")
    registruj(klient, "kovac", rola="trener")
    registruj(klient, "jano")
    prihlas(klient, "kovac")
    klient.post("/zverenci", data={"meno": "jano"})
    prihlas(klient, "jano")
    klient.post("/prijat-trenera")


def test_trener_naplanuje_a_zverenec_splni(klient):
    trener_a_jano(klient)
    prihlas(klient, "kovac")
    klient.post(f"/kalendar/{jano_id()}", data={"datum": "2026-11-24", "text": "6 × 200 m, pauza 3 min"})
    assert "6 × 200 m" in klient.get(f"/kalendar/{jano_id()}?rok=2026&mesiac=11").text
    trening_id = databaza.sql("SELECT id FROM trening")[0]["id"]
    prihlas(klient, "jano")
    klient.post(f"/trening/{trening_id}", data={"splnene": "1", "zapis": "Posledné dve boli ťažké"})
    prihlas(klient, "kovac")
    assert "Splnené 1 z 1" in klient.get(f"/kalendar/{jano_id()}?rok=2026&mesiac=11").text
    assert "Posledné dve boli ťažké" in klient.get(f"/trening/{trening_id}").text


def test_zverenec_si_zapise_vlastny_trening(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    klient.post(f"/kalendar/{jano_id()}", data={"datum": "2026-11-08", "text": "Výbeh 40 min"})
    trening = databaza.sql("SELECT * FROM trening")[0]
    assert trening["zapis"] == "Výbeh 40 min" and trening["plan"] == "" and trening["splnene"] == 1


def test_cudzi_kalendar_a_trening_su_zakazane(klient):
    trener_a_jano(klient)
    registruj(klient, "fero")
    prihlas(klient, "kovac")
    klient.post(f"/kalendar/{jano_id()}", data={"datum": "2026-11-24", "text": "Štarty 6 × 30 m"})
    trening_id = databaza.sql("SELECT id FROM trening")[0]["id"]
    prihlas(klient, "fero")
    assert klient.get(f"/kalendar/{jano_id()}").status_code == 403
    assert klient.get(f"/trening/{trening_id}").status_code == 403


def test_zverenec_nezmaze_plan_trenera(klient):
    trener_a_jano(klient)
    prihlas(klient, "kovac")
    klient.post(f"/kalendar/{jano_id()}", data={"datum": "2026-11-24", "text": "Štarty 6 × 30 m"})
    trening_id = databaza.sql("SELECT id FROM trening")[0]["id"]
    prihlas(klient, "jano")
    assert klient.post(f"/trening/{trening_id}/zmazat").status_code == 403
    prihlas(klient, "kovac")
    klient.post(f"/trening/{trening_id}/zmazat")
    assert databaza.sql("SELECT id FROM trening") == []


def test_zly_datum_treningu_sa_neulozi(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    klient.post(f"/kalendar/{jano_id()}", data={"datum": "zajtra", "text": "Výbeh"})
    assert databaza.sql("SELECT id FROM trening") == []


def test_graf_vysledkov(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    registruj(klient, "fero")
    prihlas(klient, "jano")
    pridaj_vysledok(klient, "48.03")
    pridaj_vysledok(klient, "47.40")
    assert "/graf/" in klient.get(f"/zverenec/{jano_id()}").text      # pri 2 výsledkoch je na stránke graf
    obrazok = klient.get(f"/graf/{jano_id()}?disciplina=400 m")
    assert obrazok.mimetype == "image/png" and obrazok.data[:4] == b"\x89PNG"   # súbor PNG začína takto
    assert klient.get(f"/graf/{jano_id()}?disciplina=800 m").status_code == 404   # v 800 m nič nebežal
    prihlas(klient, "fero")
    assert klient.get(f"/graf/{jano_id()}?disciplina=400 m").status_code == 403   # cudzí graf nie


def test_graf_s_takmer_rovnakymi_casmi(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    pridaj_vysledok(klient, "7.22", "60 m")
    pridaj_vysledok(klient, "7.23", "60 m")        # dva behy v jeden deň, časy líšia o 0,01 s (rozbeh a finále v hale)
    obrazok = klient.get(f"/graf/{jano_id()}?disciplina=60 m")
    assert obrazok.status_code == 200 and obrazok.data[:4] == b"\x89PNG"


# ---------- Fáza 6: stopky s virtuálnou fotobunkou a import z World Athletics ----------

def test_meranie_stopkami_sa_ulozi(klient):
    trener_a_jano(klient)
    prihlas(klient, "kovac")
    assert "fotofinis" in klient.get("/stopky").text              # stránka so živými stopkami
    klient.post("/stopky", data={"zverenec_id": jano_id(), "usek": "30 m z polovysokého štartu", "cas": "3.95"})
    meranie = databaza.sql("SELECT * FROM meranie")[0]
    assert meranie["cas"] == 3.95 and meranie["sposob"] == "kamera"
    stranka = klient.get(f"/zverenec/{jano_id()}").text
    assert "30 m z polovysokého štartu" in stranka and "3.95 s" in stranka


def test_cudzie_meranie_sa_neulozi_ani_nezmaze(klient):
    trener_a_jano(klient)
    registruj(klient, "fero")
    prihlas(klient, "fero")
    odpoved = klient.post("/stopky", data={"zverenec_id": jano_id(), "usek": "30 m", "cas": "4.10"})
    assert odpoved.status_code == 403
    prihlas(klient, "jano")
    klient.post("/stopky", data={"zverenec_id": jano_id(), "usek": "30 m", "cas": "4.10"})
    meranie_id = databaza.sql("SELECT id FROM meranie")[0]["id"]
    prihlas(klient, "fero")
    assert klient.post(f"/meranie/{meranie_id}/zmazat").status_code == 403
    prihlas(klient, "kovac")
    klient.post(f"/meranie/{meranie_id}/zmazat")
    assert databaza.sql("SELECT id FROM meranie") == []


def test_zly_cas_merania_sa_neulozi(klient):
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    klient.post("/stopky", data={"zverenec_id": jano_id(), "usek": "30 m", "cas": "rýchlo"})
    klient.post("/stopky", data={"zverenec_id": jano_id(), "usek": "", "cas": "4.10"})
    assert databaza.sql("SELECT id FROM meranie") == []


def test_stopky_z_nahraneho_videa(klient, monkeypatch, tmp_path):
    from test_stopky import vyrob_video
    monkeypatch.setattr("app.VIDEA", str(tmp_path))
    cesta = str(tmp_path / "usek.avi")
    vyrob_video(cesta, [(-40, 3, (30, 30, 30))])
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    with open(cesta, "rb") as subor:
        odpoved = klient.post("/stopky/video", data={"video": (subor, "usek.avi"), "pocet": "2", "ciara1": "75",
                                                     "ciara2": "25", "vzdialenost": "10", "fps": ""})
    assert "0.44 s" in odpoved.text                              # 53 snímok pri 120 fps
    assert "data:image/jpeg;base64," in odpoved.text             # cieľová fotografia priamo v stránke
    assert "22.6" in odpoved.text or "22.7" in odpoved.text      # 10 m / 0,44 s ≈ 22,6 m/s
    assert [p for p in tmp_path.iterdir() if p.name.startswith("stopky_")] == []   # nahraté video sa zmaže


def test_import_z_world_athletics(klient, monkeypatch):
    import world_athletics
    from test_world_athletics import PROFIL, stranka
    monkeypatch.setattr(world_athletics, "stiahni_html", lambda cislo: stranka(PROFIL))
    trener_a_jano(klient)
    prihlas(klient, "kovac")
    pridaj_vysledok(klient, "47.40")                          # 400 m 47.40 je v appke, ale s iným dátumom
    adresa = "https://worldathletics.org/athletes/slovak-republic/tomas-zigo-15197600"
    nahlad = klient.get(f"/zverenec/{jano_id()}/world-athletics?profil={adresa}").text
    assert "Tomáš ŽIGO" in nahlad and "48.03" in nahlad and "Vynechané výsledky (5)" in nahlad
    assert databaza.sql("SELECT COUNT(*) AS n FROM vysledok")[0]["n"] == 1      # náhľad nič neukladá
    vybrane = ["400 m|47.4|2026-07-11|MSR", "400 m|48.03|2026-08-06|World U20 Championships"]
    klient.post(f"/zverenec/{jano_id()}/world-athletics", data={"vybrane": vybrane})
    klient.post(f"/zverenec/{jano_id()}/world-athletics", data={"vybrane": vybrane})   # druhýkrát nič nepribudne
    assert databaza.sql("SELECT COUNT(*) AS n FROM vysledok")[0]["n"] == 3
    nahlad = klient.get(f"/zverenec/{jano_id()}/world-athletics?profil=15197600").text
    assert nahlad.count("už je v appke") == 2


def test_import_wa_kontroluje_prava_a_udaje(klient, monkeypatch):
    import world_athletics
    monkeypatch.setattr(world_athletics, "stiahni_html", lambda cislo: "")
    trener_a_jano(klient)
    registruj(klient, "fero")
    prihlas(klient, "fero")
    assert klient.get(f"/zverenec/{jano_id()}/world-athletics").status_code == 403
    prihlas(klient, "jano")
    assert "Vlož adresu profilu" in klient.get(f"/zverenec/{jano_id()}/world-athletics?profil=Tomáš").text
    assert "zmenilo stránku" in klient.get(f"/zverenec/{jano_id()}/world-athletics?profil=15197600").text
    klient.post(f"/zverenec/{jano_id()}/world-athletics", data={"vybrane": ["skok do diaľky|7.20|2026-06-01|X",
                                                                          "400 m|rýchlo|2026-06-01|X"]})
    assert databaza.sql("SELECT id FROM vysledok") == []


def test_import_wa_z_ulozenej_stranky(klient):
    from test_world_athletics import PROFIL, stranka
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    subor = (io.BytesIO(stranka(PROFIL).encode()), "Tomáš ŽIGO | Profile | World Athletics.html")
    nahlad = klient.post(f"/zverenec/{jano_id()}/world-athletics/subor", data={"stranka": subor}).text
    assert "Tomáš ŽIGO" in nahlad and "47.40" in nahlad
    assert f'action="/zverenec/{jano_id()}/world-athletics"' in nahlad     # výber sa uloží cez bežný import
    zly = (io.BytesIO("<html>iná stránka</html>".encode()), "nieco.html")
    assert "nie sú údaje" in klient.post(f"/zverenec/{jano_id()}/world-athletics/subor", data={"stranka": zly}).text


# ---------- Fáza 7: bezpečnosť, zálohy a nasadenie ----------

def test_zmena_hesla(klient):
    registruj(klient, "tomas")
    prihlas(klient, "tomas")
    assert "nie je správne" in klient.post("/profil/heslo", data={"stare": "zle", "nove": "noveheslo"},
                                           follow_redirects=True).text
    assert "aspoň 6" in klient.post("/profil/heslo", data={"stare": "tajne123", "nove": "kra"},
                                    follow_redirects=True).text
    klient.post("/profil/heslo", data={"stare": "tajne123", "nove": "noveheslo"})
    klient.post("/odhlasenie")
    odpoved = prihlas(klient, "tomas")                                        # staré heslo už nefunguje
    assert odpoved.status_code == 200 and "Zlé meno alebo heslo" in odpoved.text
    assert prihlas(klient, "tomas", heslo="noveheslo").status_code == 302    # nové heslo funguje


def test_po_5_zlych_heslach_sa_prihlasenie_zablokuje(klient):
    registruj(klient, "tomas")
    for _ in range(5):
        prihlas(klient, "tomas", heslo="zleheslo")
    odpoved = prihlas(klient, "tomas")                   # aj so správnym heslom
    assert odpoved.status_code == 200 and "Príliš veľa" in odpoved.text
    appka.ZLE_POKUSY.clear()                             # o 10 minút (tu hneď) to zase ide
    assert prihlas(klient, "tomas").status_code == 302


def test_odhlasenie_len_cez_post_a_bezpecna_cookie(klient):
    registruj(klient, "tomas")
    odpoved = prihlas(klient, "tomas")
    assert "SameSite=Lax" in odpoved.headers["Set-Cookie"]   # cookie s prihlásením nejde s cudzím formulárom
    assert klient.get("/odhlasenie").status_code == 405       # odkaz (GET) nikoho neodhlási
    klient.post("/odhlasenie")
    assert klient.get("/profil").status_code == 302           # po odhlásení presmeruje na prihlásenie


def test_admin_stiahne_zalohu_databazy(klient):
    import sqlite3
    registruj(klient, "tomas")
    registruj(klient, "jano")
    prihlas(klient, "jano")
    assert klient.get("/admin/zaloha").status_code == 403
    prihlas(klient, "tomas")
    odpoved = klient.get("/admin/zaloha")
    assert odpoved.headers["Content-Disposition"].startswith("attachment; filename=atletcoach_")
    subor = databaza.SUBOR + ".stiahnuta"
    with open(subor, "wb") as f:
        f.write(odpoved.data)
    spojenie = sqlite3.connect(subor)
    mena = [r[0] for r in spojenie.execute("SELECT meno FROM pouzivatel ORDER BY id")]
    spojenie.close()
    assert mena == ["tomas", "jano"]


def test_wsgi_pre_server_za_proxy(monkeypatch):
    import sys
    from werkzeug.middleware.proxy_fix import ProxyFix
    with pytest.raises(RuntimeError, match="SECRET_KEY"):     # bez vlastného kľúča sa server nespustí
        import wsgi
    sys.modules.pop("wsgi", None)
    monkeypatch.setattr(app, "secret_key", "nahodny-kluc-pre-test")
    povodna = app.wsgi_app
    try:
        import wsgi
        assert isinstance(wsgi.app.wsgi_app, ProxyFix)
    finally:
        app.wsgi_app = povodna                                   # ostatné testy bez ProxyFix
        sys.modules.pop("wsgi", None)
