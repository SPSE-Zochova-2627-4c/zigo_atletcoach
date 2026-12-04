# Čítanie videa: kostra bežca z MediaPipe Pose (33 bodov tela) a obrázky dopadov s nakreslenou kostrou.
import json
import math
import os
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions, RunningMode

from kroky import NOHY, metre_na_pixel, oprav_zamenu_noh, vypocitaj
from prekazky import DISCIPLINY_PREKAZKY, k_prekazke, najdi_prechody, najdi_prekazky

MODEL = "pose_landmarker_full.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
             "pose_landmarker_full/float16/latest/pose_landmarker_full.task")

# Ktoré body kostry spojiť čiarou pri kreslení (čísla bodov MediaPipe)
SPOJENIA = [(11, 12), (11, 23), (12, 24), (23, 24),             # ramená, trup, panva
            (11, 13), (13, 15), (12, 14), (14, 16),             # ruky
            (23, 25), (25, 27), (27, 29), (29, 31), (27, 31),   # ľavá noha
            (24, 26), (26, 28), (28, 30), (30, 32), (28, 32)]   # pravá noha


def zopakovane_snimky(cesta):
    """Čísla snímok, ktoré sú len kópiou predošlej snímky, a počet všetkých snímok.

    Záznam obrazovky alebo televízny prenos často prevádza 50 fps na 60 fps tak, že niektoré snímky zopakuje.
    Na kópii sa nič nepohne, takže noha by vyzerala ako na zemi a časy by sa rátali so zlým fps.
    Snímky zmenšíme na 160 × 90 a porovnáme. Kópia je snímka, ktorá sa od predošlej líši menej ako desatinou
    bežného rozdielu v tomto videu (pri spomalenom videe zo statívu sú rozdiely malé aj bez kópií).
    """
    video = cv2.VideoCapture(cesta)
    predosla, rozdiely = None, []
    while True:
        ok, snimka = video.read()
        if not ok:
            break
        seda = cv2.resize(cv2.cvtColor(snimka, cv2.COLOR_BGR2GRAY), (160, 90), interpolation=cv2.INTER_AREA)
        seda = seda.astype("float32")
        rozdiely.append(None if predosla is None else float(abs(seda - predosla).mean()))
        predosla = seda
    video.release()
    zname = sorted(r for r in rozdiely if r is not None)
    if not zname:
        return set(), len(rozdiely)
    prah = min(1.0, 0.1 * zname[len(zname) // 2])               # desatina mediánu, najviac 1 (z 255)
    return {i for i, r in enumerate(rozdiely) if r is not None and r < prah}, len(rozdiely)


def snimky_videa(cesta, kopie):
    """Prechádza video a vracia (číslo, snímka) len pre snímky, ktoré nie sú kópiou. Číslo počíta len tieto snímky,
    takže je rovnaké v kostre, v obrázkoch dopadov aj pri prekážkach."""
    video = cv2.VideoCapture(cesta)
    povodne, cislo = 0, 0
    while True:
        ok, snimka = video.read()
        if not ok:
            break
        if povodne not in kopie:
            yield cislo, snimka
            cislo += 1
        povodne += 1
    video.release()


def stred_panvy(body):
    return ((body[23][0] + body[24][0]) / 2, (body[23][1] + body[24][1]) / 2)


def vyska_postavy(body):
    """Výška postavy v pixeloch: od ramien po členky (hlavu MediaPipe niekedy nenájde presne)."""
    ys = [body[i][1] for i in (11, 12, 27, 28)]
    return max(ys) - min(ys)


def vyber_bezca(postavy, vyber=None):
    """Z postáv na každej snímke vyberie stále toho istého bežca.

    postavy = pre každú snímku zoznam postáv (každá má 33 bodov). Na prvej snímke s postavou vyberieme bežca podľa
    `vyber` (vlavo / vpravo / stred, inak najväčšiu postavu). Na ďalších snímkach berieme postavu, ktorej panva je
    najbližšie k panve bežca na predošlej snímke. Ak je ďaleko (viac ako 60 % výšky bežca), bežec sa stratil
    a na snímke je None. Ak chýba viac ako 10 snímok (strih), vyberieme ho znova rovnakým pravidlom.
    MediaPipe tak nepreskočí na iného bežca ani na stĺp.
    """
    vybrane, posledny, strateny = [], None, 0
    for na_snimke in postavy:
        if strateny > 10:                                       # bežec chýba viac ako 10 snímok (napríklad strih):
            posledny, strateny = None, 0                        # vyberieme ho znova
        if not na_snimke:
            vybrane.append(None)
            strateny += 1
            continue
        if posledny is None:
            if vyber == "vlavo":
                bezec = min(na_snimke, key=lambda b: stred_panvy(b)[0])
            elif vyber == "vpravo":
                bezec = max(na_snimke, key=lambda b: stred_panvy(b)[0])
            elif vyber == "stred":
                stred_x = sum(stred_panvy(b)[0] for b in na_snimke) / len(na_snimke)
                bezec = min(na_snimke, key=lambda b: abs(stred_panvy(b)[0] - stred_x))
            else:
                bezec = max(na_snimke, key=vyska_postavy)
        else:
            bezec = min(na_snimke, key=lambda b: math.dist(stred_panvy(b), stred_panvy(posledny)))
            if math.dist(stred_panvy(bezec), stred_panvy(posledny)) > 0.6 * max(vyska_postavy(posledny), 1):
                vybrane.append(None)                            # bežec sa stratil (strih, zakryl ho iný bežec)
                strateny += 1
                continue
        vybrane.append(bezec)
        posledny, strateny = bezec, 0
    return vybrane


def kostra_z_videa(cesta, vyber=None):
    """Prejde video snímku po snímke (bez zopakovaných snímok). Vráti fps videa, pre každú snímku 33 bodov kostry
    vybraného bežca v pixeloch (alebo None) a čísla vynechaných kópií.

    Bez `vyber` hľadá MediaPipe jednu postavu a sleduje ju plynulo zo snímky na snímku (presnejšie body).
    S `vyber` hľadá až 6 postáv a bežca vyberie vyber_bezca. Body sú vtedy zašumenejšie (na videu zo statívu
    chyba dopadu a odrazu 47 ms namiesto 19 ms), ale appka analyzuje správneho bežca."""
    if not os.path.exists(MODEL):                       # model (asi 9 MB) sa stiahne len pri prvej analýze
        urllib.request.urlretrieve(MODEL_URL, MODEL)
    video = cv2.VideoCapture(cesta)
    fps = video.get(cv2.CAP_PROP_FPS) or 30             # ak video fps nepovie, rátame s 30
    video.release()
    kopie, vsetkych = zopakovane_snimky(cesta)
    if vsetkych > len(kopie):
        fps = fps * (vsetkych - len(kopie)) / vsetkych  # kópie nie sú skutočný čas, napríklad 60 → 50 fps
    moznosti = PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=MODEL),
                                     running_mode=RunningMode.VIDEO,
                                     num_poses=6 if vyber else 1)   # viac postáv len pri výbere bežca
    postavy = []
    with PoseLandmarker.create_from_options(moznosti) as detektor:
        for cislo, snimka in snimky_videa(cesta, kopie):
            vyska, sirka = snimka.shape[:2]
            rgb = cv2.cvtColor(snimka, cv2.COLOR_BGR2RGB)          # OpenCV má farby v poradí BGR, MediaPipe chce RGB
            obraz = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            vysledok = detektor.detect_for_video(obraz, int(cislo * 1000 / fps))   # čas snímky od začiatku
            postavy.append([[(round(b.x * sirka, 1), round(b.y * vyska, 1)) for b in body]   # z 0–1 na pixely
                            for body in vysledok.pose_landmarks])
    return fps, vyber_bezca(postavy, vyber), kopie


def bod(b):
    """OpenCV kreslí len na celé pixely."""
    return (int(b[0]), int(b[1]))


def nakresli_kostru(snimka, body):
    """Nakreslí do snímky čiary kostry a body kĺbov."""
    for a, b in SPOJENIA:                                           # čiary kostry
        cv2.line(snimka, bod(body[a]), bod(body[b]), (60, 220, 60), 3)
    for b in body[11:]:                                             # body kĺbov (bez tváre)
        cv2.circle(snimka, bod(b), 5, (40, 40, 230), -1)


def uloz_dopady(cesta, snimky, cisla, priecinok, kod, kopie=frozenset()):
    """Uloží vybrané snímky videa (dopady) s nakreslenou kostrou ako obrázky JPG, orezané okolo bežca."""
    os.makedirs(priecinok, exist_ok=True)
    for cislo, snimka in snimky_videa(cesta, kopie):
        body = snimky[cislo] if cislo < len(snimky) else None
        if cislo in cisla and body:
            nakresli_kostru(snimka, body)
            xs = [b[0] for b in body]
            ys = [b[1] for b in body]
            okraj = (max(ys) - min(ys)) * 0.3                       # okolo bežca necháme trochu miesta
            vyska, sirka = snimka.shape[:2]
            x1, x2 = int(max(0, min(xs) - okraj)), int(min(sirka, max(xs) + okraj))
            y1, y2 = int(max(0, min(ys) - okraj)), int(min(vyska, max(ys) + okraj))
            cv2.imwrite(os.path.join(priecinok, f"{kod}_{cislo}.jpg"), snimka[y1:y2, x1:x2])  # výrez obrázka


def zmeraj_prekazky(cesta, snimky, vysledok, vyska_cm, priecinok, kod, kopie=frozenset()):
    """Na snímke odrazu a dopadu nájde prekážky (model YOLO) a zmeria, ako ďaleko pred prekážkou
    sa bežec odrazil a ako ďaleko za ňou dopadol. Snímku odrazu s prekážkami uloží ako obrázok."""
    prechody = vysledok["prekazky"]["prechody"]
    odrazy = {p["odraz"] for p in prechody}
    dopady = {p["dopad"] for p in prechody}
    ramceky = {}                                            # číslo snímky → rámčeky prekážok
    for cislo, snimka in snimky_videa(cesta, kopie):
        if cislo in odrazy or cislo in dopady:
            ramceky[cislo] = najdi_prekazky(snimka)
        if cislo in odrazy and snimky[cislo]:               # obrázok odrazu: kostra a nájdené prekážky
            nakresli_kostru(snimka, snimky[cislo])
            for x1, y1, x2, y2 in ramceky[cislo]:
                cv2.rectangle(snimka, (int(x1), int(y1)), (int(x2), int(y2)), (0, 200, 255), 3)
            cv2.imwrite(os.path.join(priecinok, f"{kod}_{cislo}.jpg"), snimka)
    mierka = metre_na_pixel(snimky, vyska_cm)               # koľko metrov má jeden pixel
    for p in prechody:
        for kedy, noha, pred_bezcom, kluc in ((p["odraz"], p["odrazova_noha"], True, "odraz_m"),
                                              (p["dopad"], p["dopadova_noha"], False, "dopad_m")):
            p[kluc] = None
            if snimky[kedy] and ramceky.get(kedy):
                spicka = snimky[kedy][NOHY[noha]["spicka"]]
                pixely = k_prekazke(ramceky[kedy], spicka, vysledok["smer"], pred_bezcom)
                if pixely:
                    p[kluc] = round(pixely * mierka, 2)


def analyzuj_video(cesta, fps_zadane, vyska_cm, priecinok, kod, disciplina, vyber=None):
    """Celá analýza jedného videa. Vráti výsledok ako slovník, pri probléme vyhodí chybu so správou.
    vyber = ktorého bežca sledovať, keď je ich v zábere viac (vlavo / vpravo / stred, inak najväčšieho)."""
    fps_videa, snimky, kopie = kostra_z_videa(cesta, vyber)
    if sum(1 for s in snimky if s) < 10:
        raise ValueError("Na videu sa nepodarilo nájsť bežca. V zábere má byť celé telo.")
    podiel = len(snimky) / (len(snimky) + len(kopie))   # časť snímok, ktoré nie sú kópiou
    fps = fps_zadane * podiel if fps_zadane else fps_videa   # pri spomalenom videe zadá používateľ skutočné fps
    snimky, _ = oprav_zamenu_noh(snimky)                # MediaPipe občas zamení ľavú a pravú nohu
    vysledok = vypocitaj(snimky, fps, vyska_cm)
    if not vysledok["kroky"]:
        raise ValueError("Nenašiel som žiadny dopad. Natoč beh z boku, mobil na statíve.")
    os.makedirs(priecinok, exist_ok=True)
    with open(os.path.join(priecinok, f"{kod}_kostra.json"), "w") as subor:
        json.dump(snimky, subor)                        # body kostry si uložíme: budú dáta na trénovanie
    uloz_dopady(cesta, snimky, [k["dopad"] for k in vysledok["kroky"][:8]], priecinok, kod, kopie)
    vysledok.update({"fps": round(fps, 2), "fps_videa": round(fps_videa, 2), "snimok": len(snimky),
                     "zopakovanych": len(kopie),
                     "vyska_cm": vyska_cm, "disciplina": disciplina})
    if disciplina in DISCIPLINY_PREKAZKY:                # beh cez prekážky: prechody, medzičasy, kroky
        vysledok["prekazky"] = najdi_prechody(vysledok["kroky"], fps, disciplina)
        zmeraj_prekazky(cesta, snimky, vysledok, vyska_cm, priecinok, kod, kopie)
    return vysledok
