# Beh cez prekážky: z dopadov a odrazov nájde prechody cez prekážky, medzičasy a kroky medzi prekážkami.
import statistics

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
                             "let_ms": krok["let_ms"], "dlzka_m": krok.get("dlzka_m"),
                             "odraz": krok["odraz"], "dopad": dopad["dopad"]})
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
