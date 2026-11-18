# Testy behu cez prekážky na umelom behu (bez videa a bez MediaPipe). Spustíš ich príkazom: pytest
import math

from kroky import vypocitaj
from prekazky import najdi_prechody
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
