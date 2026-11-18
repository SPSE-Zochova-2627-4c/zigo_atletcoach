# Testy výpočtu krokov na umelom behu (bez videa a bez MediaPipe). Spustíš ich príkazom: pytest
from kroky import uhol, vypocitaj
from technika import ohodnot

FPS = 240


def umely_beh(sekundy=2.0):
    """Vyrobí body kostry bežca, ktorý beží doprava rýchlosťou 300 px/s, kamera stojí.
    Kontakt trvá 100 ms, krok 220 ms (let 120 ms) a nohy sa striedajú."""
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
                x = miesto                              # na zemi: chodidlo sa nehýbe
            else:
                x = miesto + (dalsie - miesto) * (tau - kontakt) / (cyklus - kontakt)  # vo vzduchu letí dopredu
            body[clenok] = (x, 700.0)
            body[koleno] = ((panva_x + x) / 2, 600.0)
            body[pata] = (x - 5, 710.0)
            body[spicka] = (x + 15, 710.0)
        snimky.append(body)
    return snimky


def test_najde_dopady_a_odrazy():
    kroky = vypocitaj(umely_beh(), FPS, 180)["kroky"]
    assert len(kroky) >= 7
    for krok, dalsi in zip(kroky, kroky[1:]):
        assert krok["noha"] != dalsi["noha"]            # nohy sa striedajú
    for krok in kroky:
        assert 85 <= krok["kontakt_ms"] <= 115          # skutočný kontakt je 100 ms


def test_priemery_kroku():
    p = vypocitaj(umely_beh(), FPS, 180)["priemer"]
    assert abs(p["frekvencia"] - 1 / 0.22) < 0.2       # skutočne 4.55 kroku za sekundu
    assert 100 <= p["let_ms"] <= 140                    # skutočný let je 120 ms
    assert 0.25 <= p["dlzka_m"] <= 0.31                 # 66 px pri mierke z výšky 180 cm
    assert p["trup"] == 0                               # trup je zvislo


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
