# Časy a dátumy z pretekov: prevod textu na sekundy a späť, dátum po slovensky.

MESIACE = ["", "január", "február", "marec", "apríl", "máj", "jún", "júl", "august", "september", "október",
           "november", "december"]                # MESIACE[11] = november, na mieste 0 nič nie je

DISCIPLINY = ["60 m", "100 m", "200 m", "300 m", "400 m", "800 m", "1500 m", "3000 m",
              "60 m prek.", "100 m prek.", "110 m prek.", "400 m prek."]


def cas_na_sekundy(text):
    """'47.40' → 47.4, '1:52.30' → 112.3. Keď sa text nedá prečítať ako čas, vráti None."""
    text = text.strip().replace(",", ".")        # povolíme aj 47,40 s čiarkou
    try:
        if ":" in text:                           # minúty:sekundy
            minuty, sekundy = text.split(":")
            vysledok = int(minuty) * 60 + float(sekundy)
        else:                                     # len sekundy
            vysledok = float(text)
    except ValueError:                            # napríklad „rýchlo“ alebo „1:2:3“ nie je čas
        return None
    if vysledok <= 0:
        return None
    return round(vysledok, 2)                     # na stotiny, ako na stopkách


def sekundy_na_cas(sekundy):
    """47.4 → '47.40', 112.3 → '1:52.30'."""
    minuty = int(sekundy // 60)                   # celé minúty (// je delenie bez zvyšku)
    zvysok = sekundy - minuty * 60                # zvyšné sekundy
    if minuty == 0:
        return f"{zvysok:.2f}"                    # .2f = dve desatinné miesta
    return f"{minuty}:{zvysok:05.2f}"             # 05 = aspoň 5 znakov, spredu doplní nulu: 02.30


def datum_sk(datum):
    """'2026-06-14' → '14. 6. 2026'."""
    rok, mesiac, den = datum.split("-")           # rozdeľ text podľa pomlčiek
    return f"{int(den)}. {int(mesiac)}. {rok}"    # int() odstráni nulu na začiatku: 06 → 6
