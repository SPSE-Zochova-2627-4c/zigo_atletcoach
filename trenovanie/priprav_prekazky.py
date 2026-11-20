# Príprava dát pre detektor prekážok. Spúšťa sa raz, hotový dataset je v data/prekazky/.
#
# 1. Z videí prekážok (Wikimedia Commons, voľné licencie) vyberie každú 12. snímku.
# 2. Veľký model D-FINE, natrénovaný na datasete Objects365 (365 druhov vecí, medzi nimi „Hurdle“ = prekážka),
#    na nich nakreslí rámčeky okolo prekážok. Je veľký a pomalý, preto v appke beží malý model YOLO,
#    ktorý sa od neho naučí len prekážky (učiteľ a žiak).
# 3. Rámčeky sme skontrolovali okom (kontrola_prekazok.json):
#      ok  = rámčeky sedia,
#      rez = blízke prekážky sedia, vzdialené rady nie sú označené, preto ich zakryjeme sivou farbou,
#      bez = na snímke nie je žiadna prekážka (učí model, čo prekážka nie je, napr. titulky v TV).
#    Snímky, ktoré v súbore nie sú, majú zlé rámčeky, a preto ich nepoužijeme.
# 4. Zapíše dataset v tvare YOLO: obrázok + textový súbor s rámčekmi (trieda, stred x, stred y, šírka, výška).
#    Jedno video dáme celé bokom na testovanie, aby test bol na zábere, ktorý model nikdy nevidel.
#
# Spustenie: python trenovanie/priprav_prekazky.py <priečinok s videami> <priečinok D-FINE> <váhy učiteľa .pth>
# D-FINE: https://github.com/Peterande/D-FINE, váhy dfine_l_obj365_e25.pth z jeho stránky (128 MB).
import json
import os
import sys

import cv2
import torch
import torchvision.transforms as T
from PIL import Image

VIDEA, DFINE, VAHY = sys.argv[1], sys.argv[2], sys.argv[3]
VYSTUP = "data/prekazky"
TEST_VIDEO = "110_m_hurdle_male_Athletissima_2012"        # celé video je len na test
TEST_SNIMKY = {"100_metres_hurdles_0552.jpg", "100_metres_hurdles_0564.jpg", "100_metres_hurdles_0576.jpg",
               "100_metres_hurdles_0600.jpg", "100_metres_hurdles_0612.jpg"}   # titulky v TV, tiež len na test
PREKAZKA = 253                                             # číslo triedy „Hurdle“ v Objects365


def ucitel():
    """Načíta model D-FINE (učiteľ) z jeho repozitára."""
    sys.path.insert(0, DFINE)
    from src.core import YAMLConfig
    nastavenie = YAMLConfig(os.path.join(DFINE, "configs/dfine/objects365/dfine_hgnetv2_l_obj365.yml"))
    nastavenie.yaml_cfg["HGNetv2"]["pretrained"] = False
    vahy = torch.load(VAHY, map_location="cpu", weights_only=True)
    nastavenie.model.load_state_dict(vahy["ema"]["module"])
    return nastavenie.model.deploy().eval(), nastavenie.postprocessor.deploy()


def prekryv(a, b):
    """IoU: plocha prieniku dvoch rámčekov / plocha ich zjednotenia."""
    sirka = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    vyska = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    prienik = sirka * vyska
    return prienik / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - prienik)


def vnutri(a, b):
    """Aká časť rámčeka a leží v rámčeku b."""
    sirka = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    vyska = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return sirka * vyska / ((a[2] - a[0]) * (a[3] - a[1]))


def oznac(model, upravy, obrazok):
    """Rámčeky prekážok od učiteľa: istota aspoň 35 %, bez dvojíc a bez rámčeka cez viac prekážok naraz."""
    sirka, vyska = obrazok.size
    with torch.no_grad():
        triedy, ramceky, istoty = upravy(model(T.Compose([T.Resize((640, 640)), T.ToTensor()])(obrazok)[None]),
                                         torch.tensor([[sirka, vyska]]))
    kandidati = sorted([(float(s), b.tolist()) for t, b, s in zip(triedy[0], ramceky[0], istoty[0])
                        if t == PREKAZKA and s >= 0.35], reverse=True)
    vybrane = []
    for _, b in kandidati:                                 # od najistejšieho: preskoč takmer rovnaký rámček
        if all(prekryv(b, v) < 0.5 for v in vybrane):
            vybrane.append(b)
    return [b for b in vybrane if sum(1 for v in vybrane if v is not b and vnutri(v, b) >= 0.7) < 2]


def main():
    kontrola = json.load(open("trenovanie/kontrola_prekazok.json"))
    model, upravy = ucitel()
    for subor in sorted(os.listdir(VIDEA)):
        video = cv2.VideoCapture(os.path.join(VIDEA, subor))
        meno_videa = os.path.splitext(subor)[0]
        cislo = 0
        while True:
            ok, snimka = video.read()
            if not ok:
                break
            meno = f"{meno_videa}_{cislo:04d}.jpg"
            if cislo % 12 == 0 and meno in kontrola:
                vyska = snimka.shape[0]
                ramceky = [] if kontrola[meno] == "bez" else oznac(model, upravy, Image.fromarray(snimka[:, :, ::-1]))
                if kontrola[meno] == "rez":                # zakry vzdialené rady nad najvyššou veľkou prekážkou
                    rez = max(0, int(min(b[1] for b in ramceky if b[3] - b[1] >= 0.1 * vyska)) - 3)
                    snimka[:rez] = 114
                    ramceky = [[b[0], max(b[1], rez), b[2], b[3]] for b in ramceky if b[3] > rez + 4]
                cast = "val" if meno_videa == TEST_VIDEO or meno in TEST_SNIMKY else "train"
                uloz(snimka, ramceky, meno, cast)
            cislo += 1
        video.release()
    with open(os.path.join(VYSTUP, "data.yaml"), "w") as subor:
        subor.write(f"path: {os.path.abspath(VYSTUP)}\ntrain: images/train\nval: images/val\nnames:\n  0: prekazka\n")


def uloz(snimka, ramceky, meno, cast):
    """Obrázok do images/<cast>/, rámčeky do labels/<cast>/ (čísla od 0 do 1, relatívne k veľkosti obrázka)."""
    vyska, sirka = snimka.shape[:2]
    os.makedirs(os.path.join(VYSTUP, "images", cast), exist_ok=True)
    os.makedirs(os.path.join(VYSTUP, "labels", cast), exist_ok=True)
    cv2.imwrite(os.path.join(VYSTUP, "images", cast, meno), snimka)
    with open(os.path.join(VYSTUP, "labels", cast, meno[:-4] + ".txt"), "w") as subor:
        for x1, y1, x2, y2 in ramceky:
            subor.write(f"0 {(x1 + x2) / 2 / sirka:.5f} {(y1 + y2) / 2 / vyska:.5f} "
                        f"{(x2 - x1) / sirka:.5f} {(y2 - y1) / vyska:.5f}\n")


if __name__ == "__main__":
    main()
