# Detektor prekážok, verzia 2: k snímkam z videí pribudnú fotky prekážok z Wikimedia Commons.
#
# Fotky (266, voľné licencie, autor a licencia každej sú v fotky_info.json pri fotkách) sú z rôznych pretekov,
# uhlov a rokov, takže model uvidí oveľa viac druhov prekážok ako pri prvej verzii (12 snímok s prekážkami).
#
# 1. navrhy:  učiteľ D-FINE (Objects365, trieda „Hurdle“) nakreslí rámčeky na každú fotku → navrhy_fotky.json
# 2. nahlady: fotky s očíslovanými rámčekmi poskladá po 12 do náhľadov na kontrolu okom
# 3. Kontrola okom je v trenovanie/kontrola_fotiek.json:
#      ok  = rámčeky sedia,
#      bez = na fotke nie je prekážka (učí model, čo prekážka nie je),
#      fotky, ktoré v súbore nie sú (zlé alebo chýbajúce rámčeky), sa nepoužijú.
# 4. dataset: skopíruje dataset prvej verzie (data/prekazky) do data/prekazky_v2 a fotky ok a bez pridá
#    k trénovacím snímkam. Testovacie snímky ostávajú rovnaké ako pri prvej verzii, aby sa dali obe porovnať.
#
# Spustenie: python trenovanie/oznac_fotky.py navrhy <priečinok fotiek> <priečinok D-FINE> <váhy .pth>
#            python trenovanie/oznac_fotky.py nahlady <priečinok fotiek>
#            python trenovanie/oznac_fotky.py dataset <priečinok fotiek>
import json
import os
import shutil
import sys

import cv2

NAVRHY = "data/prekazky_fotky/navrhy_fotky.json"
NAHLADY = "data/prekazky_fotky/nahlady"
KONTROLA = "trenovanie/kontrola_fotiek.json"
DATASET_V1 = "data/prekazky"                                # dataset prvej verzie (snímky z videí)
DATASET = "data/prekazky_v2"                                # dataset druhej verzie: prvá verzia + fotky
PREKAZKA = 253                                              # číslo triedy „Hurdle“ v Objects365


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


def navrhy(fotky, dfine, vahy):
    """Učiteľ D-FINE navrhne rámčeky prekážok na všetkých fotkách (rovnaké pravidlá ako pri prvej verzii)."""
    import torch
    import torchvision.transforms as T
    from PIL import Image
    sys.path.insert(0, dfine)
    from src.core import YAMLConfig
    nastavenie = YAMLConfig(os.path.join(dfine, "configs/dfine/objects365/dfine_hgnetv2_l_obj365.yml"))
    nastavenie.yaml_cfg["HGNetv2"]["pretrained"] = False
    ulozene = torch.load(vahy, map_location="cpu", weights_only=True)
    nastavenie.model.load_state_dict(ulozene["ema"]["module"] if "ema" in ulozene else ulozene["model"])
    model, upravy = nastavenie.model.deploy().eval(), nastavenie.postprocessor.deploy()
    vysledok = {}
    for subor in sorted(f for f in os.listdir(fotky) if f.endswith(".jpg")):
        try:
            obrazok = Image.open(os.path.join(fotky, subor)).convert("RGB")
        except OSError:                                      # nedokončené stiahnutie (Commons vrátil chybu 429)
            print(subor, "poškodený súbor, vynechaný", flush=True)
            continue
        sirka, vyska = obrazok.size
        with torch.no_grad():
            triedy, ramceky, istoty = upravy(model(T.Compose([T.Resize((640, 640)), T.ToTensor()])(obrazok)[None]),
                                             torch.tensor([[sirka, vyska]]))
        kandidati = sorted([(float(s), b.tolist()) for t, b, s in zip(triedy[0], ramceky[0], istoty[0])
                            if t == PREKAZKA and s >= 0.35], reverse=True)
        vybrane = []
        for _, b in kandidati:                               # od najistejšieho: preskoč takmer rovnaký rámček
            if all(prekryv(b, v) < 0.5 for v in vybrane):
                vybrane.append(b)
        vybrane = [b for b in vybrane if sum(1 for v in vybrane if v is not b and vnutri(v, b) >= 0.7) < 2]
        vysledok[subor] = [[round(x, 1) for x in b] for b in vybrane]
        print(subor, len(vybrane), flush=True)
    os.makedirs(os.path.dirname(NAVRHY), exist_ok=True)
    with open(NAVRHY, "w") as subor:
        json.dump(vysledok, subor, indent=1)


def nahlady(fotky):
    """Náhľady na kontrolu: 12 fotiek s rámčekmi učiteľa na jednom obrázku, pod každou jej číslo."""
    with open(NAVRHY) as subor:
        vsetky = json.load(subor)
    os.makedirs(NAHLADY, exist_ok=True)
    mena = sorted(vsetky)
    for zaciatok in range(0, len(mena), 12):
        dlazdice = []
        for meno in mena[zaciatok:zaciatok + 12]:
            obraz = cv2.imread(os.path.join(fotky, meno))
            for x1, y1, x2, y2 in vsetky[meno]:
                cv2.rectangle(obraz, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 255), max(2, obraz.shape[1] // 200))
            obraz = cv2.resize(obraz, (400, int(400 * obraz.shape[0] / obraz.shape[1])))[:300]
            obraz = cv2.copyMakeBorder(obraz, 0, 330 - obraz.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
            cv2.putText(obraz, f"{meno[8:11]}: {len(vsetky[meno])}", (5, 322), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
            dlazdice.append(obraz)
        while len(dlazdice) % 4:
            dlazdice.append(dlazdice[-1] * 0 + 255)
        riadky = [cv2.hconcat(dlazdice[i:i + 4]) for i in range(0, len(dlazdice), 4)]
        cv2.imwrite(os.path.join(NAHLADY, f"nahlad_{zaciatok // 12:02d}.jpg"), cv2.vconcat(riadky))


def dataset(fotky):
    """Fotky skontrolované okom pridá do trénovacej časti datasetu (obrázok + rámčeky v tvare YOLO)."""
    with open(NAVRHY) as subor:
        vsetky = json.load(subor)
    with open(KONTROLA) as subor:
        kontrola = json.load(subor)
    shutil.rmtree(DATASET, ignore_errors=True)
    shutil.copytree(DATASET_V1, DATASET)                     # snímky z videí a testovacie snímky ostávajú
    with open(os.path.join(DATASET, "data.yaml"), "w") as subor:
        subor.write(f"path: {os.path.abspath(DATASET)}\ntrain: images/train\nval: images/val\nnames:\n  0: prekazka\n")
    pridane = 0
    for meno, stav in kontrola.items():
        ramceky = vsetky[meno] if stav == "ok" else []
        obraz = cv2.imread(os.path.join(fotky, meno))
        vyska, sirka = obraz.shape[:2]
        shutil.copy(os.path.join(fotky, meno), os.path.join(DATASET, "images", "train", meno))
        with open(os.path.join(DATASET, "labels", "train", meno[:-4] + ".txt"), "w") as subor:
            for x1, y1, x2, y2 in ramceky:
                subor.write(f"0 {(x1 + x2) / 2 / sirka:.5f} {(y1 + y2) / 2 / vyska:.5f} "
                            f"{(x2 - x1) / sirka:.5f} {(y2 - y1) / vyska:.5f}\n")
        pridane += 1
    print("Pridané fotky:", pridane)


if __name__ == "__main__":
    if sys.argv[1] == "navrhy":
        navrhy(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == "nahlady":
        nahlady(sys.argv[2])
    else:
        dataset(sys.argv[2])
