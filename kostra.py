# Čítanie videa: kostra bežca z MediaPipe Pose (33 bodov tela) a obrázky dopadov s nakreslenou kostrou.
import json
import os
import urllib.request

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions, RunningMode

from kroky import vypocitaj
from prekazky import DISCIPLINY_PREKAZKY, najdi_prechody

MODEL = "pose_landmarker_full.task"
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
             "pose_landmarker_full/float16/latest/pose_landmarker_full.task")

# Ktoré body kostry spojiť čiarou pri kreslení (čísla bodov MediaPipe)
SPOJENIA = [(11, 12), (11, 23), (12, 24), (23, 24),             # ramená, trup, panva
            (11, 13), (13, 15), (12, 14), (14, 16),             # ruky
            (23, 25), (25, 27), (27, 29), (29, 31), (27, 31),   # ľavá noha
            (24, 26), (26, 28), (28, 30), (30, 32), (28, 32)]   # pravá noha


def kostra_z_videa(cesta):
    """Prejde video snímku po snímke. Vráti fps videa a pre každú snímku 33 bodov kostry v pixeloch (alebo None)."""
    if not os.path.exists(MODEL):                       # model (asi 9 MB) sa stiahne len pri prvej analýze
        urllib.request.urlretrieve(MODEL_URL, MODEL)
    video = cv2.VideoCapture(cesta)
    fps = video.get(cv2.CAP_PROP_FPS) or 30             # ak video fps nepovie, rátame s 30
    moznosti = PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=MODEL),
                                     running_mode=RunningMode.VIDEO)
    snimky = []
    with PoseLandmarker.create_from_options(moznosti) as detektor:
        while True:
            ok, snimka = video.read()                    # ďalšia snímka, na konci videa je ok = False
            if not ok:
                break
            vyska, sirka = snimka.shape[:2]
            rgb = cv2.cvtColor(snimka, cv2.COLOR_BGR2RGB)          # OpenCV má farby v poradí BGR, MediaPipe chce RGB
            obraz = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            cas_ms = int(len(snimky) * 1000 / fps)                 # čas snímky od začiatku videa
            vysledok = detektor.detect_for_video(obraz, cas_ms)
            if vysledok.pose_landmarks:                            # bežca našiel
                body = vysledok.pose_landmarks[0]
                snimky.append([(round(b.x * sirka, 1), round(b.y * vyska, 1)) for b in body])  # z 0–1 na pixely
            else:
                snimky.append(None)
    video.release()
    return fps, snimky


def bod(b):
    """OpenCV kreslí len na celé pixely."""
    return (int(b[0]), int(b[1]))


def uloz_dopady(cesta, snimky, cisla, priecinok, kod):
    """Uloží vybrané snímky videa (dopady) s nakreslenou kostrou ako obrázky JPG, orezané okolo bežca."""
    os.makedirs(priecinok, exist_ok=True)
    video = cv2.VideoCapture(cesta)
    cislo = 0
    while True:
        ok, snimka = video.read()
        if not ok:
            break
        body = snimky[cislo] if cislo < len(snimky) else None
        if cislo in cisla and body:
            for a, b in SPOJENIA:                                   # čiary kostry
                cv2.line(snimka, bod(body[a]), bod(body[b]), (60, 220, 60), 3)
            for b in body[11:]:                                     # body kĺbov (bez tváre)
                cv2.circle(snimka, bod(b), 5, (40, 40, 230), -1)
            xs = [b[0] for b in body]
            ys = [b[1] for b in body]
            okraj = (max(ys) - min(ys)) * 0.3                       # okolo bežca necháme trochu miesta
            vyska, sirka = snimka.shape[:2]
            x1, x2 = int(max(0, min(xs) - okraj)), int(min(sirka, max(xs) + okraj))
            y1, y2 = int(max(0, min(ys) - okraj)), int(min(vyska, max(ys) + okraj))
            cv2.imwrite(os.path.join(priecinok, f"{kod}_{cislo}.jpg"), snimka[y1:y2, x1:x2])  # výrez obrázka
        cislo += 1
    video.release()


def analyzuj_video(cesta, fps_zadane, vyska_cm, priecinok, kod, disciplina):
    """Celá analýza jedného videa. Vráti výsledok ako slovník, pri probléme vyhodí chybu so správou."""
    fps_videa, snimky = kostra_z_videa(cesta)
    if sum(1 for s in snimky if s) < 10:
        raise ValueError("Na videu sa nepodarilo nájsť bežca. V zábere má byť celé telo.")
    fps = fps_zadane or fps_videa                       # pri spomalenom videe zadá používateľ skutočné fps
    vysledok = vypocitaj(snimky, fps, vyska_cm)
    if not vysledok["kroky"]:
        raise ValueError("Nenašiel som žiadny dopad. Natoč beh z boku, mobil na statíve.")
    os.makedirs(priecinok, exist_ok=True)
    with open(os.path.join(priecinok, f"{kod}_kostra.json"), "w") as subor:
        json.dump(snimky, subor)                        # body kostry si uložíme: budú dáta na trénovanie
    uloz_dopady(cesta, snimky, [k["dopad"] for k in vysledok["kroky"][:8]], priecinok, kod)
    vysledok.update({"fps": round(fps, 2), "fps_videa": round(fps_videa, 2), "snimok": len(snimky),
                     "vyska_cm": vyska_cm, "disciplina": disciplina})
    if disciplina in DISCIPLINY_PREKAZKY:                # beh cez prekážky: prechody, medzičasy, kroky
        vysledok["prekazky"] = najdi_prechody(vysledok["kroky"], fps, disciplina)
    return vysledok
