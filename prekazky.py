# Beh cez prekážky: z dopadov a odrazov nájde prechody cez prekážky, medzičasy a kroky medzi prekážkami.
# Natrénovaný model YOLO nájde prekážku na snímke, takže vieme zmerať, kde sa bežec odrazil a kde dopadol.
import os
import statistics

from ultralytics import YOLO

# Výška prekážky a vzdialenosť medzi prekážkami v metroch (pravidlá World Athletics)
DISCIPLINY_PREKAZKY = {
    "100 m prek. ženy": {"vyska": 0.838, "medzi": 8.5},
    "100 m prek. dorastenky U18": {"vyska": 0.762, "medzi": 8.5},
    "110 m prek. muži": {"vyska": 1.067, "medzi": 9.14},
    "110 m prek. juniori U20": {"vyska": 0.991, "medzi": 9.14},
    "110 m prek. dorastenci U18": {"vyska": 0.914, "medzi": 9.14},
    "400 m prek. muži": {"vyska": 0.914, "medzi": 35.0},
    "400 m prek. ženy": {"vyska": 0.762, "medzi": 35.0},
}

# Detektor prekážok natrénovaný v trenovanie/trenuj_prekazky.py. Ak súbor chýba, vzdialenosti sa nemerajú.
MODEL_PREKAZOK = "model_prekazky.pt"
model_prekazok = YOLO(MODEL_PREKAZOK) if os.path.exists(MODEL_PREKAZOK) else None


def najdi_prechody(kroky_behu, fps, disciplina):
    """Prechod cez prekážku = let oveľa dlhší ako bežný krok (pri prekážke 0,3 až 0,4 s, inak okolo 0,12 s).

    kroky_behu sú kroky z kroky.vypocitaj(). Vráti zoznam prechodov s odrazovou nohou, letom,
    medzičasom (dopad za prekážkou → dopad za ďalšou) a počtom krokov medzi prekážkami.
    """
    lety = [k["let_ms"] for k in kroky_behu if "let_ms" in k]
    if not lety:
        return {"prechody": [], "zhrnutie": {}}
    bezny_let = statistics.median(lety)
    prechody = []
    for i, krok in enumerate(kroky_behu):
        if "let_ms" in krok and krok["let_ms"] > max(200, 1.8 * bezny_let):
            dopad = kroky_behu[i + 1]                    # prvý dopad za prekážkou
            prechody.append({"odraz_krok": i, "dopad_krok": i + 1, "odrazova_noha": krok["noha"],
                             "dopadova_noha": dopad["noha"], "let_ms": krok["let_ms"],
                             "dlzka_m": krok.get("dlzka_m"), "odraz": krok["odraz"], "dopad": dopad["dopad"]})
    medzi = DISCIPLINY_PREKAZKY[disciplina]["medzi"]
    for prechod, dalsi in zip(prechody, prechody[1:]):
        medzicas = (dalsi["dopad"] - prechod["dopad"]) / fps            # ako na stopkách: dopad → dopad
        prechod["medzicas_s"] = round(medzicas, 2)
        prechod["kroky"] = dalsi["odraz_krok"] - prechod["dopad_krok"]   # kroky po dopade až po odraz
        prechod["rychlost"] = round(medzi / medzicas, 2)                # vzdialenosť je daná pravidlami
    return {"prechody": prechody, "zhrnutie": zhrn(prechody)}


def zhrn(prechody):
    """Rytmus (počet krokov), priemerný medzičas a o koľko sa beh ku koncu spomalil."""
    s_medzicasom = [p for p in prechody if "medzicas_s" in p]
    if not s_medzicasom:
        return {}
    kroky = [p["kroky"] for p in s_medzicasom]
    medzicasy = [p["medzicas_s"] for p in s_medzicasom]
    nohy = {p["odrazova_noha"] for p in prechody}
    return {
        "rytmus": kroky[0] if len(set(kroky)) == 1 else None,          # None = počet krokov sa menil
        "kroky": kroky,
        "priemerny_medzicas": round(sum(medzicasy) / len(medzicasy), 2),
        "spomalenie_percent": round((medzicasy[-1] - medzicasy[0]) / medzicasy[0] * 100, 1),
        "odrazova_noha": nohy.pop() if len(nohy) == 1 else "striedavo",
    }


def najdi_prekazky(snimka):
    """Rámčeky prekážok [x1, y1, x2, y2] v pixeloch na jednej snímke videa (model YOLO)."""
    if model_prekazok is None:
        return []
    vysledok = model_prekazok(snimka, conf=0.4, verbose=False)[0]     # conf = aspoň 40 % istota
    return vysledok.boxes.xyxy.tolist()


def k_prekazke(ramceky, spicka, smer, pred_bezcom):
    """Vzdialenosť špičky od prekážky v pixeloch (alebo None, ak prekážku nenašiel).

    Prekážka stojí tam, kde je jej priečka. Nožičky prekážky smerujú k bežcovi, takže priečka je
    na tej hrane rámčeka, ktorá je ďalej v smere behu. Pri odraze hľadáme najbližšiu prekážku
    pred bežcom, pri dopade najbližšiu za ním. Spodok prekážky musí byť zhruba tam, kde má bežec
    nohy, inak je to prekážka z inej dráhy.
    """
    najblizsia = None
    for x1, y1, x2, y2 in ramceky:
        priecka = x2 if smer > 0 else x1
        vzdialenost = (priecka - spicka[0]) * smer          # kladná = prekážka je pred špičkou
        if not pred_bezcom:
            vzdialenost = -vzdialenost                      # pri dopade má byť prekážka za špičkou
        v_mojej_drahe = abs(y2 - spicka[1]) < (y2 - y1) / 2
        if vzdialenost > 0 and v_mojej_drahe and (najblizsia is None or vzdialenost < najblizsia):
            najblizsia = vzdialenost
    return najblizsia
