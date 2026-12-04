# Trénovanie detektora prekážok YOLO11n (dáta pripraví priprav_prekazky.py, pre 2. verziu aj oznac_fotky.py).
# Spustenie z priečinka projektu:  python trenovanie/trenuj_prekazky.py                       (1. verzia)
#                                  python trenovanie/trenuj_prekazky.py data/prekazky_v2/data.yaml prekazky_v2
# Na Macu s čipom M trvá pár minút (grafika „mps“), na obyčajnom procesore asi pol hodiny až hodinu.
import os
import shutil
import sys

import torch
from ultralytics import YOLO

DATA = sys.argv[1] if len(sys.argv) > 1 else "data/prekazky/data.yaml"
NAZOV = sys.argv[2] if len(sys.argv) > 2 else "prekazky"
zariadenie = "mps" if torch.backends.mps.is_available() else "cpu"

# Začíname od malého modelu YOLO11n, ktorý už pozná 80 druhov vecí z datasetu COCO (človek, auto, lopta...).
# Prekážka medzi nimi nie je, ale tvary, hrany a farby už vidieť vie. Doučíme ho len na prekážky.
model = YOLO("yolo11n.pt")
model.train(data=DATA, epochs=60, imgsz=640, batch=8, patience=25, seed=42, device=zariadenie,
            project=os.path.abspath("data/behy"), name=NAZOV, exist_ok=True)   # celá cesta, inak to dá do runs/

# Test na videu, ktoré model pri trénovaní nevidel
test = model.val(data=DATA, split="val", device=zariadenie)
shutil.copy(model.trainer.best, "model_prekazky.pt" if NAZOV == "prekazky" else f"data/behy/{NAZOV}.pt")

with open(f"trenovanie/vysledky_{NAZOV}.md", "w", encoding="utf-8") as subor:
    subor.write("# Detektor prekážok YOLO11n: výsledky na testovacích snímkach\n\n")
    subor.write("Test je na snímkach z videa 110 m prek. (Lausanne 2012), ktoré model pri trénovaní nevidel,\n")
    subor.write("a na snímkach s titulkami v TV, kde prekážka nie je.\n\n")
    subor.write("| Miera | Hodnota | Čo znamená |\n|---|---|---|\n")
    subor.write(f"| Presnosť (precision) | {test.box.mp:.2f} | koľko nájdených rámčekov je naozaj prekážka |\n")
    subor.write(f"| Úplnosť (recall) | {test.box.mr:.2f} | koľko prekážok model našiel |\n")
    subor.write(f"| mAP50 | {test.box.map50:.2f} | celková známka, rámček sa počíta pri prekryve aspoň 50 % |\n")
