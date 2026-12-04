# Testy výpočtu krokov na umelom behu (bez videa a bez MediaPipe). Spustíš ich príkazom: pytest
import math

import numpy as np

import kroky
from kroky import uhol, vypocitaj
from technika import ohodnot

FPS = 240


def umely_beh(sekundy=2.0, kamera=0.0):
    """Vyrobí body kostry bežca, ktorý beží doprava rýchlosťou 300 px/s. Kontakt trvá 100 ms,
    krok 220 ms (let 120 ms) a nohy sa striedajú. kamera = koľko px/s sa kamera posúva za bežcom."""
    rychlost, kontakt, krok = 300, 0.10, 0.22
    cyklus = 2 * krok                                   # od dopadu ľavej po ďalší dopad ľavej
    snimky = []
    for i in range(int(sekundy * FPS)):
        t = i / FPS
        panva_x = rychlost * t
        body = [(panva_x, 300.0)] * 33                  # hlava a ramená sú zvislo nad panvou
        body[23] = body[24] = (panva_x, 500.0)          # bedrá
        for (koleno, clenok, pata, spicka), posun in [((25, 27, 29, 31), 0.0), ((26, 28, 30, 32), krok)]:
            n = (t - posun) // cyklus                   # koľký kontakt tejto nohy
            tau = (t - posun) - n * cyklus              # čas od dopadu tejto nohy
            miesto = rychlost * (posun + n * cyklus + kontakt / 2)    # kde chodidlo stojí na zemi
            dalsie = miesto + rychlost * cyklus                       # kde bude stáť nabudúce
            if tau < kontakt:
                x, zdvih = miesto, 0.0                  # na zemi: chodidlo sa nehýbe
            else:
                faza = (tau - kontakt) / (cyklus - kontakt)          # 0 = odraz, 1 = ďalší dopad
                x = miesto + (dalsie - miesto) * (faza - math.sin(2 * math.pi * faza) / (2 * math.pi))
                zdvih = 80 * math.sin(math.pi * faza)                # vo vzduchu letí dopredu a zdvihne sa
            body[clenok] = (x, 700.0 - zdvih)
            body[koleno] = ((panva_x + x) / 2, 600.0 - zdvih / 2)
            body[pata] = (x - 5, 710.0 - zdvih)
            body[spicka] = (x + 15, 710.0 - zdvih)
        posun_kamery = kamera * t                       # kamera sa hýbe, všetko v obraze sa posunie
        snimky.append([(x - posun_kamery, y) for x, y in body])
    return snimky


def test_najde_dopady_a_odrazy():
    kroky_behu = vypocitaj(umely_beh(), FPS, 180)["kroky"]
    assert len(kroky_behu) >= 7
    for krok, dalsi in zip(kroky_behu, kroky_behu[1:]):
        assert krok["noha"] != dalsi["noha"]            # nohy sa striedajú
    for krok in kroky_behu:
        assert 40 <= krok["kontakt_ms"] <= 130          # skutočný kontakt je 100 ms (presnosť meria test nižšie)


def vymen_nohy(body):
    """Body s vymenenou ľavou a pravou nohou (takú chybu robí MediaPipe pri zábere z boku)."""
    nove = list(body)
    for a, b in zip(kroky.BODY_NOHY["ľavá"], kroky.BODY_NOHY["pravá"]):
        nove[a], nove[b] = body[b], body[a]
    return nove


def kontakty(snimky):
    return [(k["noha"], k["dopad"], k["odraz"]) for k in vypocitaj(snimky, FPS, 180)["kroky"]]


def test_zamena_noh_sa_opravi():
    """MediaPipe zamení nohy na 3 krátkych úsekoch a na jednom dlhom (0,2 s). Výsledok má byť rovnaký."""
    snimky = umely_beh()
    pokazene = list(snimky)
    for zaciatok, dlzka in ((60, 3), (150, 5), (230, 48), (380, 2)):
        for i in range(zaciatok, zaciatok + dlzka):
            pokazene[i] = vymen_nohy(snimky[i])
    opravene, pocet = kroky.oprav_zamenu_noh(pokazene)
    assert pocet == 3 + 5 + 48 + 2
    assert opravene == [list(s) for s in snimky]
    assert kontakty(pokazene) == kontakty(snimky)


def test_kratky_skok_bodu_zmizne():
    """Na 2 snímkach MediaPipe položí pravú nohu na miesto ľavej. Kontakty sa nesmú rozpadnúť."""
    snimky = umely_beh()
    pokazene = [list(s) for s in snimky]
    for i in (100, 101):
        for a, b in zip(kroky.BODY_NOHY["ľavá"], kroky.BODY_NOHY["pravá"]):
            pokazene[i][b] = snimky[i][a]
    assert kontakty(pokazene) == kontakty(snimky)


def test_rozpadnuty_kontakt_sa_spoji():
    kusky = [{"noha": "ľavá", "dopad": 100, "odraz": 110}, {"noha": "ľavá", "dopad": 118, "odraz": 125},
             {"noha": "pravá", "dopad": 150, "odraz": 170}, {"noha": "pravá", "dopad": 260, "odraz": 280}]
    spojene = kroky.spoj_kusky(kusky, FPS)      # medzera 8 snímok = 33 ms je kúsok, 90 snímok je ďalší krok
    assert sorted((k["noha"], k["dopad"], k["odraz"]) for k in spojene) == [
        ("pravá", 150, 170), ("pravá", 260, 280), ("ľavá", 100, 125)]


def test_priemery_kroku():
    snimky = umely_beh()
    p = vypocitaj(snimky, FPS, 180)["priemer"]
    assert abs(p["frekvencia"] - 1 / 0.22) < 0.2       # skutočne 4.55 kroku za sekundu
    krok_m = 300 * 0.22 * kroky.metre_na_pixel(snimky, 180)   # krok má 66 px, prepočítame ho na metre
    assert abs(p["dlzka_m"] - krok_m) < 0.02
    assert p["trup"] == 0                               # trup je zvislo


def test_kamera_sa_moze_hybat():
    stoji = vypocitaj(umely_beh(), FPS, 180)
    ide = vypocitaj(umely_beh(kamera=300), FPS, 180)    # kamera sleduje bežca
    assert len(ide["kroky"]) == len(stoji["kroky"])
    assert abs(ide["priemer"]["frekvencia"] - stoji["priemer"]["frekvencia"]) < 0.1


def test_model_rozozna_zem_a_vzduch():
    # 3 čísla: chodidlo dopredu, členok dopredu, chodidlo hore (vydelené rýchlosťou bežca)
    assert kroky.model_kontaktu.predict([[-1.0, -1.0, 0.0]])[0] == 1     # ide dozadu ako zem = na zemi
    assert kroky.model_kontaktu.predict([[1.0, 1.0, 0.3]])[0] == 0       # letí dopredu = vo vzduchu


def udalosti(na_zemi):
    """Prvá a posledná snímka najdlhšieho úseku na zemi."""
    zem = [i for i, z in enumerate(na_zemi) if z]
    najlepsi, zaciatok = (zem[0], zem[0]), zem[0]
    for a, b in zip(zem, zem[1:] + [None]):
        if b != a + 1:
            if a - zaciatok > najlepsi[1] - najlepsi[0]:
                najlepsi = (zaciatok, a)
            zaciatok = b
    return najlepsi


def test_model_na_skutocnych_krokoch():
    """Kroky bežcov, ktorých model pri učení nevidel. Pravdu povedal silomer (trenovanie/vysledky.md)."""
    d = np.load("trenovanie/testovacie_kroky.npz")
    zaciatky = np.cumsum([0] + list(d["dlzky"]))
    chyby = {240: [], 30: []}
    for i, fps in enumerate(d["fps"]):
        priznaky = d["priznaky"][zaciatky[i]:zaciatky[i + 1]]
        skutocne = udalosti(d["znacky"][zaciatky[i]:zaciatky[i + 1]])
        odhad = udalosti(kroky.model_kontaktu.predict(priznaky))
        chyby[int(fps)].append([(odhad[0] - skutocne[0]) * 1000 / fps, (odhad[1] - skutocne[1]) * 1000 / fps])
    for fps, limit in [(240, 15), (30, 30)]:
        rmse = np.sqrt((np.array(chyby[fps]) ** 2).mean(axis=0))     # typická chyba dopadu a odrazu v ms
        assert rmse[0] < limit and rmse[1] < limit


def test_uhol():
    assert round(uhol((0, 0), (1, 0), (2, 0))) == 180  # rovná čiara
    assert round(uhol((0, 1), (0, 0), (1, 0))) == 90   # pravý uhol


def test_hodnotenie_techniky():
    riadky = ohodnot({"kontakt_ms": 100, "trup": 20, "rychlost": 9.5})
    podla_nazvu = {r["nazov"]: r for r in riadky}
    assert podla_nazvu["Kontakt so zemou"]["ok"] is True
    assert podla_nazvu["Náklon trupu"]["ok"] is False
    assert podla_nazvu["Náklon trupu"]["tip"] != ""
    assert podla_nazvu["Rýchlosť"]["ok"] is None       # rýchlosť len ukazujeme, nehodnotíme


def test_zopakovane_snimky_sa_vynechaju(tmp_path):
    """Video so štvorcom, ktorý sa hýbe. Snímky 5, 11 a 17 sú kópiou predošlej (ako pri prevode 50 → 60 fps)."""
    import cv2
    import kostra
    cesta = str(tmp_path / "video.avi")
    zapis = cv2.VideoWriter(cesta, cv2.VideoWriter_fourcc(*"MJPG"), 60, (160, 90))
    x = 0
    for i in range(20):
        if i not in (5, 11, 17):
            x += 4                                      # na kópii sa štvorec nepohne
        obraz = np.full((90, 160, 3), 40, np.uint8)
        cv2.rectangle(obraz, (x, 30), (x + 20, 50), (255, 255, 255), -1)
        zapis.write(obraz)
    zapis.release()
    kopie, vsetkych = kostra.zopakovane_snimky(cesta)
    assert vsetkych == 20
    assert kopie == {5, 11, 17}
    assert [cislo for cislo, _ in kostra.snimky_videa(cesta, kopie)] == list(range(17))


def test_bezec_sa_nezameni():
    """Dvaja bežci vedľa seba. Appka sleduje toho, ktorého vybrala, aj keď MediaPipe zmení ich poradie."""
    import kostra

    def postava(x, vyska=200):
        body = [(x, 300.0)] * 33
        body[11] = body[12] = (x, 300.0)                # ramená
        body[23] = body[24] = (x, 400.0)                # bedrá
        body[27] = body[28] = (x, 300.0 + vyska)        # členky
        return body

    postavy = []
    for i in range(30):
        a, b = postava(100 + 5 * i), postava(400 + 4 * i, 150)
        postavy.append([a, b] if i % 2 else [b, a])     # MediaPipe ich vráti raz v jednom, raz v druhom poradí
    vybrane = kostra.vyber_bezca(postavy)               # najväčšia postava je bežec a
    assert all(kostra.stred_panvy(s)[0] == 100 + 5 * i for i, s in enumerate(vybrane))
    vpravo = kostra.vyber_bezca(postavy, "vpravo")
    assert all(kostra.stred_panvy(s)[0] == 400 + 4 * i for i, s in enumerate(vpravo))
