# Z bodov kostry nájde dopady a odrazy chodidiel, kroky, rýchlosť a uhly v kĺboch.
# Nepotrebuje video ani MediaPipe, preto sa dá otestovať na umelých dátach.
import math
import os
import statistics

import joblib

# Natrénovaný model „noha na zemi / vo vzduchu“ (trenovanie/trenuj_kontakt.py). Ak chýba, použije sa pravidlo.
MODEL_KONTAKTU = "model_kontakt.joblib"
model_kontaktu = joblib.load(MODEL_KONTAKTU) if os.path.exists(MODEL_KONTAKTU) else None

# Čísla bodov kostry v MediaPipe (spolu 33 bodov, napríklad 0 = nos, 11 a 12 = ramená)
NOHY = {
    "ľavá": {"bedro": 23, "koleno": 25, "clenok": 27, "pata": 29, "spicka": 31},
    "pravá": {"bedro": 24, "koleno": 26, "clenok": 28, "pata": 30, "spicka": 32},
}


# Body jednej nohy (koleno, členok, päta, špička). Pri zámene nôh sa vymenia celé tieto skupiny.
BODY_NOHY = {"ľavá": [25, 27, 29, 31], "pravá": [26, 28, 30, 32]}


def oprav_zamenu_noh(snimky):
    """MediaPipe pri zábere z boku občas zamení ľavú a pravú nohu, na jednu snímku aj na dlhší úsek.

    Nohy preto sledujeme zo snímky na snímku: z posledných dvoch snímok odhadneme, kde má byť každá noha
    (poloha + rýchlosť), a ak sú body MediaPipe bližšie pri odhade s vymenenými nohami, vymeníme ich.
    Nakoniec skontrolujeme, či názvy nôh súhlasia s MediaPipe na väčšine snímok, inak ich prehodíme všade.
    Vráti nový zoznam snímok a počet snímok, kde sme nohy vymenili.
    """
    lava, prava = BODY_NOHY["ľavá"], BODY_NOHY["pravá"]

    def vymen(body):
        nove = list(body)
        for a, b in zip(lava, prava):
            nove[a], nove[b] = body[b], body[a]
        return nove

    def vzdialenost(body, odhad):
        return sum(math.dist(body[i], odhad[i]) for i in lava + prava)

    opravene, vymenene = [], []
    predosle = []                                              # posledné dve opravené snímky (bez None)
    for body in snimky:
        if body is None:
            opravene.append(None)
            vymenene.append(False)
            continue
        if predosle:
            if len(predosle) == 2:                             # odhad: poloha + posun z predošlej snímky
                p1, p2 = predosle
                odhad = {i: (2 * p2[i][0] - p1[i][0], 2 * p2[i][1] - p1[i][1]) for i in lava + prava}
            else:
                odhad = {i: predosle[-1][i] for i in lava + prava}
            vymenit = vzdialenost(vymen(body), odhad) < vzdialenost(body, odhad)
        else:
            vymenit = False
        nove = vymen(body) if vymenit else list(body)
        opravene.append(nove)
        vymenene.append(vymenit)
        predosle = (predosle + [nove])[-2:]
    if sum(vymenene) > sum(1 for s in snimky if s) / 2:        # väčšinu času mal MediaPipe nohy pomenované naopak
        opravene = [vymen(s) if s else None for s in opravene]
        vymenene = [not v if s else False for v, s in zip(vymenene, snimky)]
    return opravene, sum(vymenene)


def odstran_skoky(snimky, fps):
    """Kĺzavý medián bodov nôh a panvy: krátky skok bodu (MediaPipe na pár snímok položí obe nohy
    na jedno miesto) zmizne, plynulý pohyb ostane takmer bez zmeny. Okno je asi ±25 ms (pri 30 fps ±1 snímka)."""
    okno = max(1, round(0.025 * fps))
    body_nohy = [23, 24] + BODY_NOHY["ľavá"] + BODY_NOHY["pravá"]
    nove = [list(s) if s else None for s in snimky]
    for i in range(len(snimky)):
        if not snimky[i]:
            continue
        susedia = [s for s in snimky[max(0, i - okno):i + okno + 1] if s]
        for b in body_nohy:
            nove[i][b] = (statistics.median(s[b][0] for s in susedia), statistics.median(s[b][1] for s in susedia))
    return nove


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


def rychlost_bodu(snimky, cislo_bodu, os_xy, okno, fps):
    """Rýchlosť jedného bodu kostry v pixeloch za sekundu (os_xy = 0 vodorovne, 1 zvislo), po vyhladení."""
    poloha = [s[cislo_bodu][os_xy] if s else None for s in snimky]
    return rychlosti(vyhlad(poloha, okno), fps)


def najdi_kontakty(snimky, fps):
    """Nájde, kedy bolo ktoré chodidlo na zemi.

    Všetko meriame voči panve, preto to funguje aj pri kamere, ktorá sleduje bežca. Chodidlo na zemi
    stojí, takže voči panve ide dozadu rýchlosťou bežca. Pre každú snímku vypočítame 3 čísla: rýchlosť
    chodidla a členka dopredu voči panve a rýchlosť chodidla hore, všetko vydelené rýchlosťou bežca.
    Či je noha na zemi, rozhodne natrénovaný model (trenovanie/trenuj_kontakt.py). Ak model chýba,
    použije sa pravidlo: noha je na zemi, keď sa voči zemi hýbe pomalšie ako polovica rýchlosti bežca.
    Vráti kontakty {noha, dopad, odraz} (čísla snímok), smer behu (+1 doprava, -1 doľava) a metódu.
    """
    okno = round(fps / 60)                                     # pri 240 fps vyhladí ±4 snímky
    # smer behu: špička je pred pätou
    rozdiely = [s[n["spicka"]][0] - s[n["pata"]][0] for s in snimky if s for n in NOHY.values()]
    smer = 1 if statistics.median(rozdiely) > 0 else -1
    panva = rychlosti(vyhlad([stred(s[23], s[24])[0] if s else None for s in snimky], okno), fps)
    rychlosti_noh = {}                                         # pre každú nohu: chodidlo dopredu, členok dopredu, chodidlo hore
    for noha, body in NOHY.items():
        stopa = [[stred(s[body["pata"]], s[body["spicka"]])] if s else None for s in snimky]   # chodidlo = stred päty a špičky
        chodidlo_x = rychlost_bodu(stopa, 0, 0, okno, fps)
        chodidlo_y = rychlost_bodu(stopa, 0, 1, okno, fps)
        clenok_x = rychlost_bodu(snimky, body["clenok"], 0, okno, fps)
        rychlosti_noh[noha] = []
        for i in range(len(snimky)):
            if None in (panva[i], chodidlo_x[i], chodidlo_y[i], clenok_x[i]):
                rychlosti_noh[noha].append(None)
            else:
                rychlosti_noh[noha].append((smer * (chodidlo_x[i] - panva[i]), smer * (clenok_x[i] - panva[i]),
                                            -chodidlo_y[i]))            # y v obraze rastie smerom dole
    # rýchlosť bežca: chodidlo na zemi ide voči panve dozadu rýchlosťou bežca (10. percentil, overené na dátach)
    dopredu = sorted(r[0] for hodnoty in rychlosti_noh.values() for r in hodnoty if r)
    rychlost_bezca = -dopredu[len(dopredu) // 10]
    metoda = "pravidlo" if model_kontaktu is None else "model"
    najmenej = max(1, round(0.04 * fps))                       # kontakt trvá aspoň 40 ms (pri 25 fps aj 1 snímka)
    najviac = round(0.4 * fps)                                 # a najviac 400 ms
    kontakty = []
    for noha, hodnoty in rychlosti_noh.items():
        cisla = [i for i, r in enumerate(hodnoty) if r]        # snímky, kde poznáme všetky rýchlosti
        priznaky = [[x / rychlost_bezca for x in hodnoty[i]] for i in cisla]
        na_zemi = [False] * len(snimky)
        if metoda == "model" and priznaky:
            for i, zem in zip(cisla, model_kontaktu.predict(priznaky)):
                na_zemi[i] = bool(zem)                         # 1 = na zemi, 0 = vo vzduchu
        else:
            for i, f in zip(cisla, priznaky):
                na_zemi[i] = abs(f[0] + 1) < 0.5               # voči zemi = voči panve + rýchlosť bežca
        zaciatok = None
        for i, zem in enumerate(na_zemi + [False]):             # False na konci uzavrie posledný kontakt
            if zem and zaciatok is None:
                zaciatok = i                                   # dopad = prvá snímka na zemi
            elif not zem and zaciatok is not None:
                if najmenej <= i - zaciatok <= najviac:        # odraz = posledná snímka na zemi
                    kontakty.append({"noha": noha, "dopad": zaciatok, "odraz": i - 1})
                zaciatok = None
    kontakty = spoj_kusky(kontakty, fps)
    kontakty.sort(key=lambda k: k["dopad"])                    # zoraď podľa času dopadu
    return kontakty, smer, metoda


def spoj_kusky(kontakty, fps):
    """Spojí kontakty tej istej nohy, medzi ktorými je menej ako 100 ms.

    Tá istá noha dopadne znova až po celom kroku druhej nohy (pri šprinte asi o 0,4 s), takže krátka
    medzera znamená, že jeden kontakt sa rozpadol na kúsky (napríklad MediaPipe na chvíľu stratil nohu).
    """
    spojene = []
    for k in sorted(kontakty, key=lambda k: (k["noha"], k["dopad"])):
        posledny = spojene[-1] if spojene else None
        if posledny and posledny["noha"] == k["noha"] and k["dopad"] - posledny["odraz"] <= 0.1 * fps:
            posledny["odraz"] = k["odraz"]
        else:
            spojene.append(dict(k))
    najviac = round(0.4 * fps)                                 # spojený kontakt nesmie byť dlhší ako 400 ms
    return [k for k in spojene if k["odraz"] - k["dopad"] + 1 <= najviac]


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
    snimky, _ = oprav_zamenu_noh(snimky)                       # najprv oprav zámenu ľavej a pravej nohy
    snimky = odstran_skoky(snimky, fps)                        # a krátke skoky bodov
    kontakty, smer, metoda = najdi_kontakty(snimky, fps)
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
    return {"kroky": kroky, "priemer": priemery, "smer": smer, "metoda": metoda}
