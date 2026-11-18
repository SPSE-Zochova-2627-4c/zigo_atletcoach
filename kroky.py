# Z bodov kostry nájde dopady a odrazy chodidiel, kroky, rýchlosť a uhly v kĺboch.
# Nepotrebuje video ani MediaPipe, preto sa dá otestovať na umelých dátach.
import math
import statistics

# Čísla bodov kostry v MediaPipe (spolu 33 bodov, napríklad 0 = nos, 11 a 12 = ramená)
NOHY = {
    "ľavá": {"bedro": 23, "koleno": 25, "clenok": 27, "pata": 29, "spicka": 31},
    "pravá": {"bedro": 24, "koleno": 26, "clenok": 28, "pata": 30, "spicka": 32},
}


def stred(a, b):
    """Bod presne v strede medzi bodmi a a b."""
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def vyhlad(hodnoty, okno):
    """Kĺzavý priemer: každú hodnotu nahradí priemerom zo susedných snímok, aby sa body nechveli."""
    vysledok = []
    for i in range(len(hodnoty)):
        susedia = [h for h in hodnoty[max(0, i - okno):i + okno + 1] if h is not None]
        if hodnoty[i] is None or not susedia:
            vysledok.append(None)
        else:
            vysledok.append(sum(susedia) / len(susedia))
    return vysledok


def rychlosti(hodnoty, fps):
    """Rýchlosť v pixeloch za sekundu: o koľko sa bod posunul medzi susednými snímkami, krát fps."""
    vysledok = [None] * len(hodnoty)
    for i in range(1, len(hodnoty) - 1):
        if hodnoty[i - 1] is not None and hodnoty[i + 1] is not None:
            vysledok[i] = (hodnoty[i + 1] - hodnoty[i - 1]) / 2 * fps
    return vysledok


def najdi_kontakty(snimky, fps):
    """Nájde, kedy bolo ktoré chodidlo na zemi.

    Pravidlo: kamera stojí, takže chodidlo na zemi sa v obraze takmer nehýbe, kým bežec (panva)
    beží ďalej. Na zemi je chodidlo, ktoré je pomalšie ako polovica rýchlosti bežca.
    Vráti zoznam kontaktov {noha, dopad, odraz} (čísla snímok) a smer behu (+1 doprava, -1 doľava).
    """
    okno = round(fps / 60)                                     # pri 240 fps vyhladí ±4 snímky
    panva = [stred(s[23], s[24])[0] if s else None for s in snimky]
    rychlost_panvy = [v for v in rychlosti(vyhlad(panva, okno), fps) if v is not None]
    rychlost_bezca = abs(statistics.median(rychlost_panvy))
    smer = 1 if statistics.median(rychlost_panvy) > 0 else -1
    najmenej = max(2, round(0.04 * fps))                       # kontakt trvá aspoň 40 ms
    najviac = round(0.4 * fps)                                 # a najviac 400 ms
    kontakty = []
    for noha, body in NOHY.items():
        chodidlo = [stred(s[body["pata"]], s[body["spicka"]])[0] if s else None for s in snimky]
        rychlost = rychlosti(vyhlad(chodidlo, okno), fps)
        na_zemi = [v is not None and abs(v) < 0.5 * rychlost_bezca for v in rychlost]
        zaciatok = None
        for i, zem in enumerate(na_zemi + [False]):             # False na konci uzavrie posledný kontakt
            if zem and zaciatok is None:
                zaciatok = i                                   # dopad = prvá snímka na zemi
            elif not zem and zaciatok is not None:
                if najmenej <= i - zaciatok <= najviac:        # odraz = posledná snímka na zemi
                    kontakty.append({"noha": noha, "dopad": zaciatok, "odraz": i - 1})
                zaciatok = None
    kontakty.sort(key=lambda k: k["dopad"])                    # zoraď podľa času dopadu
    return kontakty, smer


def uhol(a, b, c):
    """Uhol v bode b medzi čiarami b–a a b–c, v stupňoch (180° = rovná čiara)."""
    u = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]) - math.atan2(c[1] - b[1], c[0] - b[0]))
    u = abs(u) % 360
    return 360 - u if u > 180 else u


def uhly(body, noha, smer):
    """Koleno, holeň a trup na jednej snímke. Holeň a trup sú odklon od zvislice, + znamená dopredu."""
    n = NOHY[noha]
    bedro, koleno, clenok = body[n["bedro"]], body[n["koleno"]], body[n["clenok"]]
    ramena = stred(body[11], body[12])
    panva = stred(body[23], body[24])
    return {
        "koleno": round(uhol(bedro, koleno, clenok)),
        # členok pred kolenom = holeň naklonená dopredu (y v obraze rastie smerom dole)
        "holen": round(math.degrees(math.atan2(smer * (clenok[0] - koleno[0]), clenok[1] - koleno[1]))),
        # ramená pred panvou = trup naklonený dopredu
        "trup": round(math.degrees(math.atan2(smer * (ramena[0] - panva[0]), panva[1] - ramena[1]))),
    }


def metre_na_pixel(snimky, vyska_cm):
    """Mierka obrazu z výšky bežca. Stehno a holeň majú spolu asi 49 % výšky človeka
    (antropometrické tabuľky Drillisa a Continiho) a pri zábere z boku sa ich dĺžka takmer nemení."""
    dlzky = []
    for s in snimky:
        if s:
            for n in NOHY.values():
                dlzky.append(math.dist(s[n["bedro"]], s[n["koleno"]]) + math.dist(s[n["koleno"]], s[n["clenok"]]))
    return vyska_cm / 100 * 0.49 / statistics.median(dlzky)


def priemer(kroky, kluc, miesta):
    """Priemer jednej hodnoty zo všetkých krokov, zaokrúhlený na daný počet desatinných miest."""
    hodnoty = [k[kluc] for k in kroky if kluc in k]
    if not hodnoty:
        return None
    hodnota = sum(hodnoty) / len(hodnoty)
    return round(hodnota) if miesta == 0 else round(hodnota, miesta)


def vypocitaj(snimky, fps, vyska_cm):
    """Celý výpočet: kontakty, kroky (kontakt, let, dĺžka, rýchlosť, uhly pri dopade) a priemery."""
    kontakty, smer = najdi_kontakty(snimky, fps)
    mierka = metre_na_pixel(snimky, vyska_cm)
    kroky = []
    for k in kontakty:
        n = NOHY[k["noha"]]
        stopa = [stred(snimky[i][n["pata"]], snimky[i][n["spicka"]])[0] for i in range(k["dopad"], k["odraz"] + 1)]
        krok = {"noha": k["noha"], "dopad": k["dopad"], "odraz": k["odraz"],
                "kontakt_ms": round((k["odraz"] - k["dopad"] + 1) / fps * 1000),
                "miesto": round(sum(stopa) / len(stopa), 1)}     # kde chodidlo stálo (x v pixeloch)
        krok.update(uhly(snimky[k["dopad"]], k["noha"], smer))
        kroky.append(krok)
    for krok, dalsi in zip(kroky, kroky[1:]):                   # dvojice susedných krokov
        if dalsi["noha"] != krok["noha"]:                       # nohy sa musia striedať, inak kontakt chýba
            cas_kroku = (dalsi["dopad"] - krok["dopad"]) / fps  # od dopadu po dopad druhej nohy
            krok["let_ms"] = round((dalsi["dopad"] - krok["odraz"] - 1) / fps * 1000)
            krok["dlzka_m"] = round(abs(dalsi["miesto"] - krok["miesto"]) * mierka, 2)
            krok["rychlost"] = round(krok["dlzka_m"] / cas_kroku, 2)
            krok["frekvencia"] = round(1 / cas_kroku, 2)
    priemery = {}
    for kluc, miesta in [("kontakt_ms", 0), ("let_ms", 0), ("frekvencia", 2), ("dlzka_m", 2),
                         ("rychlost", 2), ("koleno", 0), ("holen", 0), ("trup", 0)]:
        priemery[kluc] = priemer(kroky, kluc, miesta)
    if priemery["let_ms"] and priemery["kontakt_ms"]:
        priemery["let_kontakt"] = round(priemery["let_ms"] / priemery["kontakt_ms"], 2)
    if priemery["dlzka_m"]:
        priemery["krok_vyska"] = round(priemery["dlzka_m"] / (vyska_cm / 100), 2)
    return {"kroky": kroky, "priemer": priemery, "smer": smer}
