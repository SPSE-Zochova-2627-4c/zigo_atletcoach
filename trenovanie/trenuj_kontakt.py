# Trénovanie modelu „noha na zemi / vo vzduchu“ na laboratórnych dátach FootNet.
#
# Dáta: 5 datasetov z bežeckého pásu so silomerom, 80 bežcov (Rivadulla a kol. 2021, PLOS ONE,
# licencia GNU LGPL 3.0), https://doi.org/10.15125/BATH-00965. Zo zipu stačia súbory *_dataset.npy.
# Spustenie z priečinka projektu:  python trenovanie/trenuj_kontakt.py ~/Downloads/FootNet_data
import os
import pickle
import sys

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

# Názov datasetu a koľko snímok za sekundu mali kamery v laboratóriu
DATASETY = {"FootStrikes": 150, "Inclines": 200, "Speed": 200, "Footwear": 200, "Prolonged": 200}

# Na takých fps budú videá v appke. Každý laboratórny krok prepočítame na všetky (rozšírenie dát).
FPS_VIDEA = [25, 30, 50, 60, 100, 120, 240]

# Súbory .npy obsahujú pickle a ten by pri otvorení mohol spustiť cudzí kód. Povolíme len polia NumPy.
POVOLENE = {("numpy.core.multiarray", "_reconstruct"), ("numpy._core.multiarray", "_reconstruct"),
            ("numpy", "ndarray"), ("numpy", "dtype"), ("_codecs", "encode")}


class BezpecneCitanie(pickle.Unpickler):
    def find_class(self, modul, meno):
        if (modul, meno) in POVOLENE:
            return super().find_class(modul, meno)
        raise pickle.UnpicklingError(f"nepovolené: {modul}.{meno}")


def nacitaj_dataset(cesta):
    """Vráti slovník: X = 4 čísla pre každú snímku, Y = 1 na zemi / 0 vo vzduchu (zo silomera)."""
    with open(cesta, "rb") as subor:
        verzia = np.lib.format.read_magic(subor)
        if verzia == (1, 0):
            np.lib.format.read_array_header_1_0(subor)
        else:
            np.lib.format.read_array_header_2_0(subor)
        return BezpecneCitanie(subor).load().item()


def vyhlad(x, okno):
    """Kĺzavý priemer ako v appke (kroky.py), pri okraji z menšieho počtu snímok."""
    jadro = np.ones(2 * okno + 1)
    return np.convolve(x, jadro, mode="same") / np.convolve(np.ones(len(x)), jadro, mode="same")


def ako_video(X, Y, fps_lab, fps, posun):
    """Laboratórny krok prepočíta tak, ako keby ho natočila kamera s daným fps, a spočíta tie isté
    3 čísla ako appka: rýchlosť chodidla dopredu, členka dopredu a chodidla hore, vydelené rýchlosťou bežca.
    Bežec stojí na páse na mieste, takže rýchlosť v laboratóriu = rýchlosť voči panve."""
    rychlost_bezca = -np.median(X[Y == 1, 3])       # chodidlo na zemi ide s pásom dozadu rýchlosťou bežca
    cas = np.arange(len(Y)) / fps_lab
    polohy = np.cumsum(X[:, [3, 0, 2]], axis=0) / fps_lab        # z rýchlostí späť na polohy
    cas_videa = np.arange(posun, cas[-1], 1 / fps)              # časy snímok kamery
    if len(cas_videa) < 5:
        return None, None
    okno = round(fps / 60)
    rychl = []
    for j in range(3):
        poloha = vyhlad(np.interp(cas_videa, cas, polohy[:, j]), okno)
        rychl.append((poloha[2:] - poloha[:-2]) / 2 * fps)        # rozdiel susedných snímok krát fps
    znacky = np.interp(cas_videa, cas, Y)[1:-1] > 0.5
    return np.column_stack(rychl) / rychlost_bezca, znacky.astype(int)


def udalosti(na_zemi):
    """Dopad a odraz = prvá a posledná snímka najdlhšieho úseku, keď je noha na zemi."""
    najlepsi, zaciatok, dlzka = (None, None), None, 0
    for i, zem in enumerate(list(na_zemi) + [0]):
        if zem and zaciatok is None:
            zaciatok = i
        if not zem and zaciatok is not None:
            if i - zaciatok > dlzka:
                dlzka, najlepsi = i - zaciatok, (zaciatok, i - 1)
            zaciatok = None
    return najlepsi


def pravidlo(f):
    """Pravidlo z fázy 3: na zemi = chodidlo sa voči zemi hýbe pomalšie ako polovica rýchlosti bežca."""
    return (abs(f[:, 0] + 1) < 0.5).astype(int)    # voči zemi = voči panve + rýchlosť bežca


def chyby(kroky, predikcie):
    """Chyba dopadu, odrazu a dĺžky kontaktu v milisekundách pre každý krok."""
    vysledok = []
    for (_, znacky, fps, _), pred in zip(kroky, predikcie):
        skutocne, odhad = udalosti(znacky), udalosti(pred)
        if odhad[0] is None:
            continue
        ms = 1000 / fps
        vysledok.append([(odhad[0] - skutocne[0]) * ms, (odhad[1] - skutocne[1]) * ms,
                         ((odhad[1] - odhad[0]) - (skutocne[1] - skutocne[0])) * ms])
    return np.array(vysledok)


def riadok(nazov, ch):
    rmse = np.sqrt((ch ** 2).mean(axis=0))
    return (f"| {nazov} | {ch[:, 0].mean():+.1f} / {rmse[0]:.1f} | {ch[:, 1].mean():+.1f} / {rmse[1]:.1f} "
            f"| {ch[:, 2].mean():+.1f} / {rmse[2]:.1f} |")


def main(priecinok):
    nahoda = np.random.default_rng(42)
    kroky = []                                        # (príznaky, značky, fps, bežec) pre každý krok a fps
    for nazov, fps_lab in DATASETY.items():
        data = nacitaj_dataset(os.path.join(priecinok, f"{nazov}_dataset.npy"))
        for cislo_bezca, (pokusy_x, pokusy_y) in enumerate(zip(data["X"], data["Y"])):
            for kroky_x, kroky_y in zip(pokusy_x, pokusy_y):
                for X, Y in zip(kroky_x, kroky_y):
                    X, Y = np.asarray(X, float)[0], np.asarray(Y)[0, :, 0].astype(int)
                    if Y.sum() < 3 or not 1.5 < -np.median(X[Y == 1, 3]) < 7:
                        continue                      # krok bez kontaktu alebo s chybnou rýchlosťou preskočíme
                    for fps in FPS_VIDEA:
                        f, znacky = ako_video(X, Y, fps_lab, fps, nahoda.uniform(0, 1 / fps))
                        if f is not None and znacky.sum() >= 1:
                            kroky.append((f, znacky, fps, f"{nazov}-{cislo_bezca}"))
        print(nazov, "načítaný", flush=True)

    # 30 % bežcov z každého datasetu na test: model ich počas učenia nikdy neuvidí
    testovaci = set()
    for nazov in DATASETY:
        bezci = sorted({k[3] for k in kroky if k[3].startswith(nazov + "-")})
        nahoda.shuffle(bezci)
        testovaci |= set(bezci[:round(0.3 * len(bezci))])
    trening = [k for k in kroky if k[3] not in testovaci]
    test = [k for k in kroky if k[3] in testovaci]
    print(f"bežcov: učenie {len({k[3] for k in trening})}, test {len(testovaci)}")

    X = np.vstack([k[0] for k in trening])
    y = np.concatenate([k[1] for k in trening])
    vyber = nahoda.choice(len(y), size=min(1_000_000, len(y)), replace=False)   # na učenie stačí výber snímok
    model = RandomForestClassifier(n_estimators=60, max_depth=14, min_samples_leaf=20, n_jobs=-1, random_state=0)
    model.fit(X[vyber], y[vyber])

    # vyhodnotenie na testovacích bežcoch pri každom fps: model aj pravidlo
    tabulka = ["| fps | Metóda | Dopad: priemer / RMSE (ms) | Odraz: priemer / RMSE (ms) | Kontakt: priemer / RMSE (ms) |",
               "|---|---|---|---|---|"]
    for fps in FPS_VIDEA:
        test_fps = [k for k in test if k[2] == fps]
        vsetky = model.predict(np.vstack([k[0] for k in test_fps]))
        hranice = np.cumsum([0] + [len(k[1]) for k in test_fps])
        pred_model = [vsetky[hranice[i]:hranice[i + 1]] for i in range(len(test_fps))]
        tabulka.append(riadok(f"{fps} | Pravidlo", chyby(test_fps, [pravidlo(k[0]) for k in test_fps])))
        tabulka.append(riadok(f"{fps} | Model", chyby(test_fps, pred_model)))
        print(tabulka[-2], "\n" + tabulka[-1], flush=True)

    joblib.dump(model, "model_kontakt.joblib", compress=3)

    # malá vzorka testovacích krokov (240 a 30 fps), aby pytest overil model na skutočných dátach
    vzorka = [k for fps in (240, 30) for k in [k for k in test if k[2] == fps][::200]]
    np.savez_compressed(os.path.join("trenovanie", "testovacie_kroky.npz"),
                        priznaky=np.vstack([k[0] for k in vzorka]), znacky=np.concatenate([k[1] for k in vzorka]),
                        dlzky=np.array([len(k[1]) for k in vzorka]), fps=np.array([k[2] for k in vzorka]))
    with open(os.path.join("trenovanie", "vysledky.md"), "w", encoding="utf-8") as subor:
        subor.write("# Model kontaktu so zemou – výsledky na testovacích bežcoch\n\n")
        subor.write(f"Učenie: {len({k[3] for k in trening})} bežcov. Test: {len(testovaci)} iných bežcov, "
                    f"{len([k for k in test if k[2] == FPS_VIDEA[0]])} krokov pri každom fps. "
                    "Pravda = silomer (sila nad 50 N). Laboratórne kroky (150–200 Hz) sú prepočítané tak, "
                    "ako keby ich natočila kamera s daným fps.\n\n")
        subor.write("\n".join(tabulka) + "\n\n")
        subor.write("Priemer ukazuje, či metóda systematicky meria skôr (−) alebo neskôr (+). "
                    "RMSE je typická veľkosť chyby.\n\n")
        subor.write("Dôležitosť príznakov: chodidlo dopredu {:.2f}, členok dopredu {:.2f}, chodidlo hore {:.2f}.\n"
                    .format(*model.feature_importances_))
    print("uložené: model_kontakt.joblib a trenovanie/vysledky.md")


if __name__ == "__main__":
    main(sys.argv[1])
