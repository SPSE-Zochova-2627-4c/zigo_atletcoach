# Import výsledkov zo stránky World Athletics (worldathletics.org).
#
# Profil atléta je verejná stránka, napríklad https://worldathletics.org/athletes/slovak-republic/tomas-zigo-15197600.
# Stránka je postavená na frameworku Next.js, ktorý všetky údaje stránky vloží do HTML aj ako text vo formáte JSON,
# v značke <script id="__NEXT_DATA__">. Appka stiahne HTML, z tejto značky prečíta JSON a nájde v ňom osobné rekordy
# (personalBests) a výsledky z posledného roka (resultsByYear).
import json
import re
import urllib.request

from casy import DISCIPLINY

ADRESA = "https://worldathletics.org/athletes/_/_-{}"     # profil sa otvorí aj bez krajiny a mena, stačí číslo

MESIACE = {"JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
           "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12}

# Názov disciplíny na World Athletics → názov v appke. Iné disciplíny (štafety, skoky, vrhy) appka nepozná.
DISCIPLINY_WA = {
    "60 Metres": "60 m", "100 Metres": "100 m", "200 Metres": "200 m", "300 Metres": "300 m",
    "400 Metres": "400 m", "800 Metres": "800 m", "1500 Metres": "1500 m", "3000 Metres": "3000 m",
    "60 Metres Hurdles": "60 m prek.", "100 Metres Hurdles": "100 m prek.", "110 Metres Hurdles": "110 m prek.",
    "400 Metres Hurdles": "400 m prek.",
}


class ChybaWA(Exception):
    """Import z World Athletics sa nepodaril. Text chyby je pre používateľa."""


def cislo_atleta(text):
    """Z adresy profilu alebo zo samotného čísla vyberie číslo atléta.
    'https://worldathletics.org/athletes/slovak-republic/tomas-zigo-15197600' → '15197600', inak None."""
    text = text.strip()
    if text.isdigit():
        return text
    najdene = re.search(r"worldathletics\.org/athletes/\S*?(\d{5,12})/?$", text)
    return najdene.group(1) if najdene else None


def stiahni_html(cislo):
    """Stiahne stránku profilu. Jediné miesto, ktoré ide na internet (testy ho nahradia)."""
    poziadavka = urllib.request.Request(ADRESA.format(cislo), headers={"User-Agent": "AthleteCoach/1.0 (maturitny projekt)"})
    try:
        with urllib.request.urlopen(poziadavka, timeout=15) as odpoved:
            return odpoved.read().decode("utf-8")
    except Exception:                                      # bez internetu, stránka neodpovedá, chyba 403 alebo 404
        raise ChybaWA("Stránku World Athletics sa nepodarilo načítať. Skontroluj adresu profilu "
                      "alebo to skús neskôr. Výsledky sa dajú zadať aj ručne.")


def udaje_atleta(cislo):
    """Stiahne profil atléta a vráti jeho údaje."""
    return udaje_zo_stranky(stiahni_html(cislo))


def udaje_zo_stranky(html):
    """Údaje o atlétovi zo značky __NEXT_DATA__ v HTML stránky profilu (časť competitor).
    HTML môže byť stiahnuté appkou alebo uložené v prehliadači (Súbor → Uložiť stránku ako)."""
    najdene = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    try:
        atlet = json.loads(najdene.group(1))["props"]["pageProps"]["competitor"]
    except (AttributeError, ValueError, KeyError, TypeError):  # značka chýba alebo má iný tvar
        raise ChybaWA("World Athletics zmenilo stránku, import teraz nefunguje. Výsledky zadaj ručne.")
    if not atlet:
        raise ChybaWA("Atlét s týmto číslom na World Athletics nie je.")
    return atlet


def datum_wa(text):
    """'11 JUL 2026' → '2026-07-11'. Neúplný dátum (napríklad len '2019') → None."""
    najdene = re.fullmatch(r"(\d{1,2}) ([A-Z]{3}) (\d{4})", (text or "").strip())
    if not najdene or najdene.group(2) not in MESIACE:
        return None
    return f"{najdene.group(3)}-{MESIACE[najdene.group(2)]:02d}-{int(najdene.group(1)):02d}"


def cas_wa(vykon):
    """Výkon ako text → sekundy. '47.40' → 47.4, '1:52.30' → 112.3, '10.13=' (vyrovnaný) → 10.13,
    'DNF', 'DQ' → None. Znaky za číslom (=, h ručne meraný čas, A nadmorská výška) sa vynechajú."""
    najdene = re.match(r"(\d+):(\d{2}(?:\.\d+)?)|(\d+(?:\.\d+)?)", (vykon or "").strip())
    if not najdene:
        return None
    if najdene.group(1):                                   # minúty:sekundy
        return round(int(najdene.group(1)) * 60 + float(najdene.group(2)), 2)
    return round(float(najdene.group(3)), 2)


def prevod(disciplina, vykon, datum, preteky, nelegalny, poznamka=""):
    """Jeden výsledok z World Athletics → (výsledok pre appku, None) alebo (None, dôvod, prečo ho vynecháme)."""
    halova = disciplina.endswith(" Short Track") or "(i)" in (preteky or "")
    nazov = DISCIPLINY_WA.get(disciplina.removesuffix(" Short Track"))
    if nazov is None:
        return None, "disciplínu appka nepozná (štafeta, skok, vrh…)"
    if nelegalny:
        return None, "nelegálny vietor (viac ako 2 m/s)"
    if poznamka == "ST":
        return None, "medzičas (split), nie výsledok behu"
    cas = cas_wa(vykon)
    if cas is None:
        return None, "výkon nie je čas (napríklad DNF, DQ)"
    datum_iso = datum_wa(datum)
    if datum_iso is None:
        return None, "chýba celý dátum"
    preteky = re.sub(r"\s*\(i\)", "", preteky or "").strip()   # (i) = indoor, po slovensky napíšeme (hala)
    if halova:
        preteky += " (hala)"
    return {"disciplina": nazov, "cas": cas, "datum": datum_iso, "preteky": preteky[:150]}, None


def vysledky(atlet):
    """Osobné rekordy a výsledky z posledného roka na profile. Vráti meno atléta, výsledky na import
    a vynechané riadky (s dôvodom). Ten istý výsledok (osobný rekord je často aj výsledok roka) je len raz."""
    zaklad = atlet.get("basicData") or {}
    meno = f"{zaklad.get('givenName', '')} {zaklad.get('familyName', '')}".strip()
    riadky = []                                            # (zdroj, disciplína, výkon, dátum, preteky, nelegálny, poznámka)
    roky = atlet.get("resultsByYear") or {}
    rok = (roky.get("parameters") or {}).get("resultsByYear", "")
    for udalost in roky.get("resultsByEvent") or []:      # výsledky roka sú prvé, lebo majú aj názov pretekov
        for r in udalost.get("results") or []:
            riadky.append((f"výsledok {rok}", udalost.get("discipline") or "", r.get("mark"), r.get("date"),
                           r.get("competition") or r.get("venue"), r.get("notLegal"), r.get("remark") or ""))
    for r in (atlet.get("personalBests") or {}).get("results") or []:
        riadky.append(("osobný rekord", r.get("discipline") or "", r.get("mark"), r.get("date"),
                       r.get("eventName") or r.get("venue"), r.get("notLegal"), ""))
    na_import, vynechane = {}, {}                          # kľúč (disciplína, čas, dátum) → výsledok
    for zdroj, disciplina, vykon, datum, preteky, nelegalny, poznamka in riadky:
        vysledok, dovod = prevod(disciplina, vykon, datum, preteky, nelegalny, poznamka)
        if vysledok is None:
            vynechane[(disciplina, vykon, datum)] = {"disciplina": disciplina, "vykon": vykon, "datum": datum,
                                                    "dovod": dovod}
            continue
        kluc = (vysledok["disciplina"], vysledok["cas"], vysledok["datum"])
        if kluc in na_import:                              # ten istý výsledok je aj osobný rekord
            na_import[kluc]["zdroj"] = zdroj if zdroj == "osobný rekord" else na_import[kluc]["zdroj"]
        else:
            vysledok["zdroj"] = zdroj
            na_import[kluc] = vysledok
    zoradene = sorted(na_import.values(), key=lambda v: (DISCIPLINY.index(v["disciplina"]), v["datum"]))
    return meno, zoradene, list(vynechane.values())
