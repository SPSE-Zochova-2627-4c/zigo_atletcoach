# Hodnotenie techniky pri behu v plnej rýchlosti (letmý úsek, nie štart).
# Pásma podľa literatúry: Mann (The Mechanics of Sprinting and Hurdling), Haugen a kol. 2019, Weyand a kol. 2000.

# (názov, kľúč v priemeroch, jednotka, od, do, tip na tréning). Ak od je None, veličinu len ukážeme.
# Jednotka má pred sebou medzeru (47 ms), len stupne nie (4°).
VELICINY = [
    ("Kontakt so zemou", "kontakt_ms", " ms", 70, 125,
     "Reaktívna sila: švihadlo, poskoky na jednej nohe, nízke drop jumpy."),
    ("Let", "let_ms", " ms", None, None, ""),
    ("Let / kontakt", "let_kontakt", "", 1.1, 1.5,
     "Tlač panvu dopredu, nie hore: behy s rýchlym dopadom pod telo."),
    ("Frekvencia", "frekvencia", " kroky/s", 4.0, 5.2,
     "Skipping s vysokou frekvenciou, behy z mierneho kopca."),
    ("Dĺžka kroku", "dlzka_m", " m", None, None, ""),
    ("Dĺžka kroku / výška", "krok_vyska", " ×", 1.15, 1.35,
     "Krok predlžuj silnejším odrazom, nie natiahnutím nohy: odrazy, výbehy do kopca."),
    ("Rýchlosť", "rychlost", " m/s", None, None, ""),
    ("Holeň pri dopade", "holen", "°", -10, 12,
     "Dopadaj pod telo: béčka, ťahavé skipy, behy cez nízke prekážky."),
    ("Koleno pri dopade", "koleno", "°", 145, 168,
     "Aktívny dopad s mierne pokrčeným kolenom: áčka, béčka."),
    ("Náklon trupu", "trup", "°", 0, 12,
     "Spevni stred tela: plank, vzpory, hollow hold."),
]


def ohodnot(priemer):
    """Ku každej nameranej veličine pridá pásmo z literatúry, či je v ňom (ok) a tip na tréning."""
    riadky = []
    for nazov, kluc, jednotka, od, do, tip in VELICINY:
        if priemer.get(kluc) is None:
            continue                                   # túto veličinu sa nepodarilo zmerať
        riadok = {"nazov": nazov, "hodnota": priemer[kluc], "jednotka": jednotka, "pasmo": "", "ok": None, "tip": ""}
        if od is not None:
            riadok["pasmo"] = f"{od} až {do}{jednotka}"
            riadok["ok"] = od <= priemer[kluc] <= do
            if not riadok["ok"]:
                riadok["tip"] = tip
        riadky.append(riadok)
    return riadky
