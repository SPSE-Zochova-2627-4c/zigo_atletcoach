# Testy importu z World Athletics. Na internet sa nechodí: stránku profilu nahradí vzorka s rovnakou štruktúrou,
# akú má skutočný profil (osobné rekordy Tomáša Žiga z decembra 2026 a niekoľko vymyslených riadkov na zvláštne prípady).
import json

import pytest

import world_athletics as wa

PROFIL = {
    "basicData": {"givenName": "Tomáš", "familyName": "ŽIGO", "countryCode": "SVK"},
    "personalBests": {"results": [
        {"discipline": "4x400 Metres Relay", "mark": "3:11.12", "date": "24 JUN 2026",
         "venue": "Štadión SNP, Banská Bystrica (SVK)", "notLegal": False},
        {"discipline": "400 Metres", "mark": "47.40", "date": "11 JUL 2026",
         "venue": "Mestský atletický štadión Antona Hajmássyho, Trnava (SVK)", "notLegal": False},
        {"discipline": "300 Metres", "mark": "35.22", "date": "06 MAY 2026", "venue": "Trnava (SVK)", "notLegal": False},
        {"discipline": "800 Metres", "mark": "1:56.14", "date": "2025", "venue": "Senec (SVK)", "notLegal": False},
        {"discipline": "100 Metres", "mark": "10.98", "date": "01 JUN 2026", "venue": "Nitra (SVK)", "notLegal": True},
        {"discipline": "400 Metres Short Track", "mark": "48.95", "date": "15 FEB 2026",
         "venue": "Športová hala Elán, Bratislava (SVK) (i)", "notLegal": False},
    ]},
    "resultsByYear": {"parameters": {"resultsByYear": 2026}, "resultsByEvent": [
        {"discipline": "400 Metres", "results": [
            {"competition": "MSR dorastu a juniorov", "date": "11 JUL 2026", "mark": "47.40", "notLegal": False,
             "remark": "", "venue": "Trnava (SVK)"},
            {"competition": "World U20 Championships", "date": "06 AUG 2026", "mark": "48.03", "notLegal": False,
             "remark": "", "venue": "Eugene (USA)"},
            {"competition": "Liga, Senec", "date": "20 MAY 2026", "mark": "DNF", "notLegal": False, "remark": ""},
        ]},
        {"discipline": "200 Metres", "results": [
            {"competition": "Halové preteky", "date": "10 FEB 2026", "mark": "22.70", "notLegal": False,
             "remark": "ST", "venue": "Ostrava (CZE) (i)"},
        ]},
    ]},
}


def stranka(atlet):
    """HTML stránky profilu: údaje sú v značke __NEXT_DATA__ ako JSON, presne ako na worldathletics.org."""
    data = {"props": {"pageProps": {"competitor": atlet}}}
    return f'<html><body><script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script></body></html>'


def test_cislo_atleta_z_adresy():
    assert wa.cislo_atleta("https://worldathletics.org/athletes/slovak-republic/tomas-zigo-15197600") == "15197600"
    assert wa.cislo_atleta(" 15197600 ") == "15197600"
    assert wa.cislo_atleta("https://example.com/15197600") is None
    assert wa.cislo_atleta("Tomáš Žigo") is None


def test_casy_a_datumy():
    assert wa.cas_wa("47.40") == 47.4
    assert wa.cas_wa("1:56.14") == 116.14
    assert wa.cas_wa("10.13=") == 10.13                       # vyrovnaný osobný rekord
    assert wa.cas_wa("DNF") is None
    assert wa.datum_wa("11 JUL 2026") == "2026-07-11"
    assert wa.datum_wa("2025") is None


def test_vysledky_z_profilu(monkeypatch):
    monkeypatch.setattr(wa, "stiahni_html", lambda cislo: stranka(PROFIL))
    meno, na_import, vynechane = wa.vysledky(wa.udaje_atleta("15197600"))
    assert meno == "Tomáš ŽIGO"
    zoznam = [(v["disciplina"], v["cas"], v["datum"]) for v in na_import]
    assert zoznam == [("300 m", 35.22, "2026-05-06"),
                      ("400 m", 48.95, "2026-02-15"),              # hala (Short Track) ako 400 m
                      ("400 m", 47.4, "2026-07-11"),               # osobný rekord a výsledok roka je ten istý: len raz
                      ("400 m", 48.03, "2026-08-06")]
    assert "(hala)" in na_import[1]["preteky"]
    dovody = {v["disciplina"] + " " + v["vykon"]: v["dovod"] for v in vynechane}
    assert "štafeta" in dovody["4x400 Metres Relay 3:11.12"]
    assert "dátum" in dovody["800 Metres 1:56.14"]
    assert "vietor" in dovody["100 Metres 10.98"]
    assert "DNF" in dovody["400 Metres DNF"]
    assert "medzičas" in dovody["200 Metres 22.70"]


def test_zmenena_alebo_nedostupna_stranka(monkeypatch):
    monkeypatch.setattr(wa, "stiahni_html", lambda cislo: "<html>nová stránka bez údajov</html>")
    with pytest.raises(wa.ChybaWA, match="zmenilo"):
        wa.udaje_atleta("15197600")

    def bez_internetu(cislo):
        raise wa.ChybaWA("Stránku World Athletics sa nepodarilo načítať.")
    monkeypatch.setattr(wa, "stiahni_html", bez_internetu)
    with pytest.raises(wa.ChybaWA, match="nepodarilo"):
        wa.udaje_atleta("15197600")


def test_skutocny_profil():
    """Skutočné údaje z verejného profilu Tomáša Žiga na worldathletics.org (stiahnuté 4. 12. 2026)."""
    with open("testovacie_data/wa_profil_zigo.json", encoding="utf-8") as subor:
        atlet = json.load(subor)
    meno, na_import, vynechane = wa.vysledky(atlet)
    assert meno == "Tomáš ŽIGO"
    rekordy = {v["disciplina"]: v for v in na_import if v["zdroj"] == "osobný rekord"}
    assert rekordy["400 m"]["cas"] == 47.4 and rekordy["400 m"]["datum"] == "2026-07-11"
    assert "Slovak U20 Championships" in rekordy["400 m"]["preteky"]          # názov pretekov z výsledkov roka
    assert rekordy["800 m"]["cas"] == 116.14                                    # 1:56.14
    assert rekordy["200 m"]["preteky"].endswith("(hala)")
    assert len([v for v in na_import if v["disciplina"] == "400 m"]) == 7       # 7 behov na 400 m v roku 2026
    assert all("Relay" in v["disciplina"] or "Steeplechase" in v["disciplina"] for v in vynechane)
