# Testy behu cez prekážky na umelom behu (bez videa a bez MediaPipe). Spustíš ich príkazom: pytest
import math

import cv2

from kroky import vypocitaj
from prekazky import k_prekazke, najdi_prechody, najdi_prekazky
from test_kroky import umely_beh

FPS = 240


def umely_prekazkovy_beh(rytmus=3, prekazok=4):
    """Bežec beží doprava 300 px/s, kamera stojí. Kontakt trvá 100 ms, bežný let 120 ms a let nad
    prekážkou 340 ms. Medzi prekážkami urobí `rytmus` krokov. Vráti body kostry pre každú snímku."""
    rychlost, kontakt = 300, 0.10
    kontakty, t = [], 0.0                               # (noha, začiatok, koniec); noha 0 = ľavá, 1 = pravá
    for i in range((prekazok + 1) * (rytmus + 1)):
        kontakty.append((i % 2, t, t + kontakt))
        odraz_pred_prekazkou = i % (rytmus + 1) == rytmus
        t += kontakt + (0.34 if odraz_pred_prekazkou else 0.12)
    snimky = []
    for i in range(int(kontakty[2][1] * FPS), int(kontakty[-3][2] * FPS)):   # okraje vynecháme
        t = i / FPS
        panva_x = rychlost * t
        body = [(panva_x, 300.0)] * 33                  # hlava a ramená sú zvislo nad panvou
        body[23] = body[24] = (panva_x, 500.0)          # bedrá
        for noha, (koleno, clenok, pata, spicka) in enumerate([(25, 27, 29, 31), (26, 28, 30, 32)]):
            moje = [k for k in kontakty if k[0] == noha]
            pred = max((k for k in moje if k[1] <= t), key=lambda k: k[1])          # posledný kontakt tejto nohy
            po = min((k for k in moje if k[1] > t), key=lambda k: k[1])             # ďalší kontakt tejto nohy
            miesto_pred = rychlost * (pred[1] + pred[2]) / 2
            miesto_po = rychlost * (po[1] + po[2]) / 2
            if t <= pred[2]:
                x, zdvih = miesto_pred, 0.0             # na zemi: chodidlo stojí
            else:
                faza = (t - pred[2]) / (po[1] - pred[2])
                x = miesto_pred + (miesto_po - miesto_pred) * (faza - math.sin(2 * math.pi * faza) / (2 * math.pi))
                zdvih = (140 if po[1] - pred[2] > 0.5 else 80) * math.sin(math.pi * faza)
            body[clenok] = (x, 700.0 - zdvih)
            body[koleno] = ((panva_x + x) / 2, 600.0 - zdvih / 2)
            body[pata] = (x - 5, 710.0 - zdvih)
            body[spicka] = (x + 15, 710.0 - zdvih)
        snimky.append(body)
    return snimky


def test_najde_prekazky_medzicasy_a_kroky():
    kroky_behu = vypocitaj(umely_prekazkovy_beh(rytmus=3), FPS, 180)["kroky"]
    vysledok = najdi_prechody(kroky_behu, FPS, "110 m prek. muži")
    prechody = vysledok["prechody"]
    assert len(prechody) >= 3
    for p in prechody:
        assert p["odrazova_noha"] == prechody[0]["odrazova_noha"]   # pri 3 krokoch vždy tá istá noha
    for p in prechody[:-1]:
        assert p["kroky"] == 3
        assert abs(p["medzicas_s"] - 1.10) < 0.03      # 4 kontakty po 0,1 s, 3 lety po 0,12 s a let 0,34 s
    assert vysledok["zhrnutie"]["rytmus"] == 3


def test_parny_rytmus_strieda_odrazovu_nohu():
    kroky_behu = vypocitaj(umely_prekazkovy_beh(rytmus=4), FPS, 180)["kroky"]
    vysledok = najdi_prechody(kroky_behu, FPS, "400 m prek. ženy")
    assert vysledok["zhrnutie"]["rytmus"] == 4
    assert vysledok["zhrnutie"]["odrazova_noha"] == "striedavo"


def test_beh_bez_prekazok():
    kroky_behu = vypocitaj(umely_beh(), FPS, 180)["kroky"]          # obyčajný šprint z test_kroky.py
    assert najdi_prechody(kroky_behu, FPS, "110 m prek. muži")["prechody"] == []


def test_vzdialenost_od_prekazky():
    # Bežec beží doprava a nohy má vo výške y = 500. Rámček prekážky v jeho dráhe ide od nožičiek (x = 250)
    # po priečku (x = 320). Ďalšia prekážka je v inej dráhe (vyššie na obrázku) a jednu už preskočil.
    ramceky = [[250, 400, 320, 505], [150, 300, 210, 380], [0, 400, 60, 505]]
    assert k_prekazke(ramceky, (100, 500), 1, pred_bezcom=True) == 220     # odraz 220 px pred priečkou
    assert k_prekazke(ramceky, (450, 500), 1, pred_bezcom=False) == 130    # dopad 130 px za priečkou
    assert k_prekazke(ramceky, (400, 500), 1, pred_bezcom=True) is None    # pred ním už prekážka nie je
    assert k_prekazke(ramceky, (500, 500), -1, pred_bezcom=True) == 250    # beh doľava: priečka je vľavo


def test_model_najde_prekazky_na_skutocnej_snimke():
    """Snímka z videa, ktoré model pri trénovaní nevidel (110 m prek. muži, Lausanne 2012, Wikimedia Commons).
    Päť veľkých prekážok v predných dráhach sme označili ručne, každú zvlášť. (Pôvodne boli dve dvojice
    susedných prekážok označené jedným rámčekom; 2. verzia detektora ich správne našla ako dve.)"""
    rucne = [[8, 72, 95, 148], [172, 64, 249, 139], [249, 60, 332, 135], [410, 52, 482, 129], [482, 50, 558, 124]]
    ramceky = najdi_prekazky(cv2.imread("trenovanie/test_prekazky.jpg"))

    def prekryv(a, b):                                    # IoU: prienik / zjednotenie dvoch rámčekov
        sirka = max(0, min(a[2], b[2]) - max(a[0], b[0]))
        vyska = max(0, min(a[3], b[3]) - max(a[1], b[1]))
        prienik = sirka * vyska
        return prienik / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - prienik)

    najdene = [r for r in rucne if any(prekryv(r, m) > 0.5 for m in ramceky)]
    assert len(najdene) >= 3                              # väčšinu (2. verzia nájde 4 z 5)
