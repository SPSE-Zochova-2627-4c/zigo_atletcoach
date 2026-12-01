#!/usr/bin/env python3
"""Vyrobí Word dokumentácie v školskej šablóne zo súboru dokumentacia.md.

Použitie (v priečinku dokumentacia):
    python3 nastroje/zostav.py              celá práca: titulná strana, obsah, zoznamy, text, zdroje
    python3 nastroje/zostav.py --len-text   len text (úvod a kapitoly) a zdroje, napr. na kontrolu 5 strán
Voliteľne: --strany cisla_stran.json (čísla strán do obsahu; inak ich prepočíta Word pri otvorení).
Potrebuje knižnice lxml a Pillow (pip install lxml pillow).
"""
import copy
import datetime
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
import zipfile

from lxml import etree
from PIL import Image

TU = os.path.dirname(os.path.abspath(__file__))  # priečinok nastroje
KOREN = os.path.dirname(TU)  # priečinok dokumentacia
KRATKA = "--len-text" in sys.argv[1:]
STRANY = {}
if "--strany" in sys.argv[1:]:
    STRANY = json.load(open(sys.argv[sys.argv.index("--strany") + 1], encoding="utf-8"))

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC = "http://schemas.openxmlformats.org/drawingml/2006/picture"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"w": W, "r": R, "wp": WP, "a": A, "pic": PIC}
MEDZERA = "{http://www.w3.org/XML/1998/namespace}space"
BEZ_CISLA = ("Úvod", "Záver")  # nadpisy 1. úrovne bez čísla
ZOZNAMY = ("ÚDAJE", "SKRATKY", "ZDROJE")  # časti súboru, ktoré nie sú text práce


# --- čítanie dokumentacia.md --------------------------------------------------------------------
def citaj(subor):
    """Vráti údaje na titulnú stranu, prílohy, skratky, zdroje a bloky textu v poradí."""
    udaje, prilohy, skratky, zdroje, bloky = {}, [], [], {}, []
    rezim, odsek, v_komentari = "text", [], False

    def ukonci():
        if odsek:
            bloky.append(("p", " ".join(odsek)))
            odsek.clear()

    for riadok in open(subor, encoding="utf-8"):
        r = riadok.strip()
        if v_komentari or r.startswith("<!--"):  # <!-- poznámka --> sa do Wordu nedostane
            v_komentari = "-->" not in r
            continue
        nadpis = re.match(r"(#{1,3})\s+(.+)", r)
        if nadpis and len(nadpis.group(1)) == 1 and nadpis.group(2).strip() in ZOZNAMY:
            ukonci()
            rezim = nadpis.group(2).strip()
            continue
        if nadpis:
            rezim = "text"
        if rezim != "text":  # v zoznamoch berieme len riadky '- ...'
            if not r.startswith("- "):
                continue
            polozka = r[2:].strip()
            if rezim == "ÚDAJE":
                kluc, _, hodnota = polozka.partition(":")
                if kluc.strip() == "Elektronická príloha":
                    prilohy.append(hodnota.strip())
                else:
                    udaje[kluc.strip()] = hodnota.strip()
            elif rezim == "SKRATKY" and "–" in polozka:
                skratky.append(tuple(x.strip() for x in polozka.split("–", 1)))
            elif rezim == "ZDROJE":
                m = re.match(r"\[@([\w-]+)\]\s*(.+)", polozka)
                if m:
                    zdroje[m.group(1)] = m.group(2)
            continue
        if not r:
            ukonci()
            continue
        obrazok = re.match(r'!\[(.*?)\]\((\S+?)(?:\s+"([\d.,]+)\s*cm")?\)$', r)
        cislovana = re.match(r"\d+\.\s+(.+)", r)
        odrazka = re.match(r"[-*]\s+(.+)", r)
        if nadpis or obrazok or cislovana or odrazka:
            ukonci()
        if nadpis:
            uroven, text = len(nadpis.group(1)), nadpis.group(2).strip()
            if uroven == 1 and text == text.upper():
                bloky.append(("cast", text))  # TEORETICKÁ ČASŤ, PRAKTICKÁ ČASŤ
            else:
                bloky.append((f"h{uroven}", text, not (uroven == 1 and text in BEZ_CISLA)))
        elif obrazok:
            sirka = float((obrazok.group(3) or "12").replace(",", "."))
            bloky.append(("obr", obrazok.group(2), obrazok.group(1), sirka))
        elif cislovana:
            bloky.append(("li", cislovana.group(1), True))
        elif odrazka:
            bloky.append(("li", odrazka.group(1), False))
        else:
            odsek.append(r)
    ukonci()
    return udaje, prilohy, skratky, zdroje, bloky


UDAJE, PRILOHY, SKRATKY, ZDROJE, BLOKY = citaj(os.path.join(KOREN, "dokumentacia.md"))
if KRATKA:  # bez zoznamu príloh nemá zmysel odkaz na prílohu
    BLOKY = [(b[0], re.sub(r"\s*\(elektronická príloha č\.\s*\d+\)", "", b[1]), *b[2:]) if b[0] == "p" else b
             for b in BLOKY]


# --- pomocné funkcie na XML ---------------------------------------------------------------------
def q(znacka):
    predpona, meno = znacka.split(":")
    return "{%s}%s" % (NS[predpona], meno)


def prvok(znacka, atributy=None, deti=(), text=None):
    e = etree.Element(q(znacka))
    for k, v in (atributy or {}).items():
        e.set(q(k), v)
    for d in deti:
        e.append(d)
    if text is not None:
        e.text = text
    return e


def t(text):
    e = prvok("w:t", text=text)
    e.set(MEDZERA, "preserve")
    return e


def beh(text, *vlastnosti):
    r = prvok("w:r")
    if vlastnosti:
        r.append(prvok("w:rPr", deti=vlastnosti))
    r.append(t(text))
    return r


def beh_bez_zlomu_datumu(text, *vlastnosti):
    """Dátum 2026-11-26 dostane nezlomiteľné spojovníky (riadok sa v ňom nezalomí)."""
    r = beh("", *vlastnosti)
    r.remove(r.find("w:t", NS))
    for i, kus in enumerate(re.split(r"(?<=\d)-(?=\d)", text)):
        if i:
            r.append(prvok("w:noBreakHyphen"))
        if kus:
            r.append(t(kus))
    return r


def behy_textu(text, rpr=None, datumy=False):
    """**tučné**, *kurzíva* a `kód` -> úseky textu (kód sa píše obyčajným písmom)."""
    behy = []
    for kus in re.split(r"(\*\*.+?\*\*|\*.+?\*|`.+?`)", text):
        if not kus:
            continue
        vlastnosti = [copy.deepcopy(x) for x in (rpr if rpr is not None else [])]
        if kus.startswith("**") and len(kus) > 4:
            kus, vlastnosti = kus[2:-2], vlastnosti + [prvok("w:b"), prvok("w:bCs")]
        elif kus.startswith("*") and len(kus) > 2:
            kus, vlastnosti = kus[1:-1], vlastnosti + [prvok("w:i"), prvok("w:iCs")]
        elif kus.startswith("`") and len(kus) > 2:
            kus = kus[1:-1]
        behy.append((beh_bez_zlomu_datumu if datumy else beh)(kus, *vlastnosti))
    return behy


def zlom_strany():
    return prvok("w:r", deti=[prvok("w:br", {"w:type": "page"})])


def odsek(vzor, behy):
    p = prvok("w:p")
    ppr = vzor.find("w:pPr", NS)
    if ppr is not None:
        p.append(copy.deepcopy(ppr))
    for b in behy:
        p.append(b)
    return p


def vymen_behy(p, behy):
    for d in list(p):
        if d.tag != q("w:pPr"):
            p.remove(d)
    for b in behy:
        p.append(b)


def za_styl(p, *prvky):
    """Vloží prvky do w:pPr hneď za w:pStyle (napr. keepNext, pageBreakBefore)."""
    styl = p.find("w:pPr/w:pStyle", NS)
    for e in reversed(prvky):
        styl.addnext(e)


# --- úprava textu -----------------------------------------------------------------------------
PORADIE = {}  # kľúč zdroja -> číslo v zozname literatúry (podľa prvej citácie)


def cituj(text):
    def nahrad(m):
        cisla = []
        for kluc in re.findall(r"@([\w-]+)", m.group(1)):
            if kluc not in ZDROJE:
                print(f"POZOR: zdroj [@{kluc}] nie je v zdroje.md")
                cisla.append("?")
                continue
            PORADIE.setdefault(kluc, len(PORADIE) + 1)
            cisla.append(str(PORADIE[kluc]))
        return "\u00a0[" + ", ".join(cisla) + "]"
    return re.sub(r"\s?\[(@[\w-]+(?:\s*;\s*@[\w-]+)*)\]", nahrad, text)


def nbsp(text):
    """Slovenská typografia: jednopísmenové predložky a spojky, číslo a jednotka, 'obrázok 1'."""
    text = re.sub(r"(?<![\w\-])([aikosuvzAIKOSUVZ]) ", "\\1\u00a0", text)
    text = re.sub(r"(\d) (s|ms|Hz|cm|m|kg|km|%)(?!\w)", "\\1\u00a0\\2", text)
    text = re.sub(r"\b([Oo]brázk\w*|[Kk]apitol\w*|príloha č\.) (\d)", "\\1\u00a0\\2", text)
    return text


def uprav(text):
    return nbsp(cituj(text))


def pocet(n, jeden, dva, pat):
    return f"{n} {jeden if n == 1 else dva if 2 <= n <= 4 else pat}"


# --- šablóna -------------------------------------------------------------------------------------
PRACOVNY = tempfile.mkdtemp()
with zipfile.ZipFile(os.path.join(TU, "sablona.docx")) as z:
    z.extractall(PRACOVNY)
strom = etree.parse(os.path.join(PRACOVNY, "word", "document.xml"))
telo = strom.getroot().find("w:body", NS)
el = list(telo)  # prvky šablóny podľa poradia (indexy platia pre školskú šablónu)
assert "".join(el[119].itertext()) == "Úvod" and "BIBLIOGRAFICKÝCH" in "".join(el[179].itertext()), \
    "sablona.docx nie je školská šablóna, s ktorou zostav.py počíta"

ZALOZKA = [1000]


def zalozka(p, meno):
    cislo = str(ZALOZKA[0])
    ZALOZKA[0] += 1
    for stara in p.findall("w:bookmarkStart", NS) + p.findall("w:bookmarkEnd", NS):
        p.remove(stara)
    miesto = 1 if p.find("w:pPr", NS) is not None else 0
    p.insert(miesto, prvok("w:bookmarkStart", {"w:id": cislo, "w:name": meno}))
    p.insert(miesto + 1, prvok("w:bookmarkEnd", {"w:id": cislo}))


zmazat = set()
NAZOV, MENO = UDAJE.get("Názov", ""), UDAJE.get("Meno", "")

# titulná strana a obálka
el[8].findall("w:r", NS)[0].find("w:t", NS).text = NAZOV
el[22].find("w:r/w:t", NS).text = NAZOV


def riadok_s_tabulatorom(p, vlavo_popis, vlavo_hodnota, vpravo_popis, vpravo_hodnota, pozicia=6237):
    """'Meno kandidáta: X <tab> Trieda: Y' – jeden tabulátor na pevnej pozícii."""
    ppr = p.find("w:pPr", NS)
    for stare in ppr.findall("w:tabs", NS):
        ppr.remove(stare)
    ppr.find("w:pStyle", NS).addnext(prvok("w:tabs", deti=[prvok("w:tab", {"w:val": "left", "w:pos": str(pozicia)})]))
    tucne = lambda: (prvok("w:b"), prvok("w:lang", {"w:val": "sk-SK"}))  # noqa: E731
    behy = [beh(vlavo_popis, *tucne())]
    if vlavo_hodnota:
        behy.append(beh(" " + vlavo_hodnota, prvok("w:lang", {"w:val": "sk-SK"})))
    behy += [prvok("w:r", deti=[prvok("w:rPr", deti=tucne()), prvok("w:tab")]), beh(vpravo_popis, *tucne())]
    if vpravo_hodnota:
        behy.append(beh(" " + vpravo_hodnota, prvok("w:lang", {"w:val": "sk-SK"})))
    zlom = p.find("w:r/w:br[@w:type='page']", NS)
    vymen_behy(p, behy)
    if zlom is not None:
        p.append(zlom_strany())


riadok_s_tabulatorom(el[15], "Meno kandidáta:", MENO, "Trieda:", UDAJE.get("Trieda", ""))
riadok_s_tabulatorom(el[16], "Vedúci práce:", UDAJE.get("Vedúci práce", ""), "Šk. rok:", UDAJE.get("Školský rok", ""))
riadok_s_tabulatorom(el[30], "Meno kandidáta:", MENO, "Trieda:", UDAJE.get("Trieda", ""))
if UDAJE.get("Vedúci práce"):
    el[31].append(beh(" " + UDAJE["Vedúci práce"]))

# zadanie, prehlásenie, poďakovanie (nepovinné, vynechané)
behy_zadania = el[46].findall("w:r", NS)
behy_zadania[0].find("w:t", NS).text = "Sem sa vloží originál zadania maturitného projektu."
for b in behy_zadania[1:]:
    el[46].remove(b)
el[61].find("w:r", NS).findall("w:t", NS)[-1].text = MENO
zmazat.update(range(62, 83))
zmazat.update(range(85, 88))  # pokyny šablóny k obsahu


# obsah a zoznam obrázkov
def rpr_odkaz():
    return prvok("w:rPr", deti=[prvok("w:rStyle", {"w:val": "IndexLink"})])


def pole(typ):
    return prvok("w:r", deti=[rpr_odkaz(), prvok("w:fldChar", {"w:fldCharType": typ})])


def zaciatok_pola(prikaz):
    instr = prvok("w:instrText", text=prikaz)
    instr.set(MEDZERA, "preserve")
    return [prvok("w:r", deti=[prvok("w:fldChar", {"w:fldCharType": "begin"})]),
            prvok("w:r", deti=[rpr_odkaz(), instr]), pole("separate")]


def polozka_zoznamu(ppr, cislo, nazov, cislo_strany, kotva):
    p = prvok("w:p", deti=[copy.deepcopy(ppr)])
    odkaz = prvok("w:hyperlink", {"w:anchor": kotva})
    if cislo:
        odkaz.append(prvok("w:r", deti=[rpr_odkaz(), t(cislo)]))
        odkaz.append(prvok("w:r", deti=[rpr_odkaz(), prvok("w:tab")]))
    odkaz.append(prvok("w:r", deti=[rpr_odkaz(), t(nazov), prvok("w:tab"), t(cislo_strany)]))
    p.append(odkaz)
    return p


toc_sablona = el[88].findall("w:sdtContent/w:p", NS)
PPR_TOC = {0: toc_sablona[0].find("w:pPr", NS), 1: toc_sablona[1].find("w:pPr", NS),
           2: toc_sablona[2].find("w:pPr", NS), 3: toc_sablona[4].find("w:pPr", NS)}

# zoznam skratiek
zmazat.update([94, 95, 96, 98, 99, 101, 102, 103, 104, 105, 106, 107])  # tabuľky (nemáme), pokyny šablóny
if SKRATKY:
    vymen_behy(el[97], [beh("ZOZNAM SKRATIEK", prvok("w:b"))])
    el[97].replace(el[97].find("w:pPr", NS), copy.deepcopy(el[91].find("w:pPr", NS)))
    riadky = el[100].findall("w:tr", NS)
    for r in riadky[1:]:
        el[100].remove(r)
    for skratka, popis in SKRATKY:
        r = copy.deepcopy(riadky[1])
        for bunka, text in zip(r.findall("w:tc", NS), (skratka, popis)):
            vymen_behy(bunka.find("w:p", NS), [beh(text)])
        el[100].append(r)
else:
    zmazat.update([93, 97, 100])  # bez zoznamu skratiek končí predná časť zoznamom obrázkov

# zoznam príloh
if PRILOHY:
    el[109].addprevious(odsek(el[91], [beh("ZOZNAM PRÍLOH", prvok("w:b"))]))
    for i, priloha in enumerate(PRILOHY, 1):
        p = copy.deepcopy(el[115])
        vymen_behy(p, [beh(nbsp(f"Elektronická príloha č. {i}: {priloha}"))])
        p.find("w:pPr/w:rPr", NS).addprevious(prvok("w:jc", {"w:val": "left"}))  # dlhá adresa by roztiahla riadok
        el[115].addprevious(p)
    zmazat.update([109, 110, 111, 112, 113, 114, 115, 116, 118])
else:
    zmazat.update(range(109, 119))

# --- text práce -------------------------------------------------------------------------------------
zmazat.update(range(119, 178))  # ukážkový text šablóny
VZOR_TEXT, VZOR_CAST = el[120], el[121]
VZOR_H = {1: el[122], 2: el[131], 3: el[137]}
VZOR_LI, VZOR_OBR, VZOR_POPIS = el[125], el[159], el[160]
RPR_LI = list(VZOR_LI.find("w:r/w:rPr", NS))
KONIEC_TEXTU = el[178]  # odsek s nastavením sekcie (číslovanie strán od 1)
KONIEC_TEXTU.find("w:pPr/w:sectPr/w:pgNumType", NS).set(q("w:start"), "1")

cisla_nadpisov = [0, 0, 0]
polozky_obsahu = []  # (úroveň alebo 0 pre nečíslovaný, číslo, názov, kotva)
obrazky = []  # (číslo, rId, súbor, text popisu, kotva)
cislovanie = {"posledny": None, "nove_cisla": []}  # číslované zoznamy začínajú vždy od 1
predosly_typ = None
for blok in BLOKY:
    typ = blok[0]
    if typ == "cast":
        p = odsek(VZOR_CAST, [beh(blok[1], prvok("w:b"), prvok("w:sz", {"w:val": "32"}),
                                  prvok("w:szCs", {"w:val": "32"}))])
        za_styl(p, prvok("w:keepNext"), prvok("w:pageBreakBefore"))
    elif typ in ("h1", "h2", "h3"):
        uroven, nazov, cislovany = int(typ[1]), blok[1], blok[2]
        if cislovany:
            cisla_nadpisov[uroven - 1] += 1
            cisla_nadpisov[uroven:] = [0] * (3 - uroven)
            cislo = ".".join(str(c) for c in cisla_nadpisov[:uroven])
            p = odsek(VZOR_H[uroven], [beh(nazov)])
        else:
            cislo = ""
            p = odsek(el[119], [beh(nazov)])
            p.find("w:pPr/w:numPr/w:numId", NS).set(q("w:val"), "0")
            p.find("w:pPr/w:ind", NS).set(q("w:start"), "0")
            if predosly_typ is not None:  # Záver začína na novej strane
                za_styl(p, prvok("w:pageBreakBefore"))
        kotva = f"_Toc_atl{len(polozky_obsahu) + 1}"
        zalozka(p, kotva)
        polozky_obsahu.append((uroven if cislovany else 0, cislo, nazov, kotva))
    elif typ == "p":
        p = odsek(VZOR_TEXT, behy_textu(uprav(blok[1])))
    elif typ == "li":
        p = odsek(VZOR_LI, behy_textu(uprav(blok[1]), RPR_LI))
        num_id = p.find("w:pPr/w:numPr/w:numId", NS)
        if not blok[2]:
            num_id.set(q("w:val"), "5")  # odrážky
        else:
            if predosly_typ != "li_cislo":  # nový číslovaný zoznam
                cislovanie["posledny"] = "3" if not cislovanie["nove_cisla"] and cislovanie["posledny"] is None \
                    else str(100 + len(cislovanie["nove_cisla"]))
                if cislovanie["posledny"] != "3":
                    cislovanie["nove_cisla"].append(cislovanie["posledny"])
            num_id.set(q("w:val"), cislovanie["posledny"])
    elif typ == "obr":
        _, subor, popis, sirka_cm = blok
        cesta = os.path.join(KOREN, subor)
        obrazok = Image.open(cesta)
        pripona = {"PNG": "png", "JPEG": "jpeg"}[obrazok.format]
        cislo_obr = len(obrazky) + 1
        rid = f"rId{100 + cislo_obr}"
        cx = int(sirka_cm * 360000)
        cy = int(cx * obrazok.size[1] / obrazok.size[0])
        p = copy.deepcopy(VZOR_OBR)
        za_styl(p, prvok("w:keepNext"))  # obrázok ostane na strane s popisom
        p.find(".//a:blip", NS).set(q("r:embed"), rid)
        orez = p.find(".//a:srcRect", NS)
        orez.getparent().remove(orez)
        for e in (p.find(".//wp:extent", NS), p.find(".//a:xfrm/a:ext", NS)):
            e.set("cx", str(cx))
            e.set("cy", str(cy))
        for e in (p.find(".//wp:docPr", NS), p.find(".//pic:cNvPr", NS)):
            e.set("id", str(100 + cislo_obr))
            e.set("name", f"Obrázok {cislo_obr}")
            e.set("descr", popis)
        KONIEC_TEXTU.addprevious(p)
        p = copy.deepcopy(VZOR_POPIS)  # popis: Obrázok <SEQ> – text
        behy = p.findall("w:r", NS)
        behy[-1].find("w:t", NS).text = f" – {popis}"
        [r for r in behy if r.find("w:t", NS) is not None and r.find("w:t", NS).text == "1"][0] \
            .find("w:t", NS).text = str(cislo_obr)
        kotva = f"_Toc_obr{cislo_obr}"
        zalozka(p, kotva)
        obrazky.append((cislo_obr, rid, cesta, pripona, f"Obrázok {cislo_obr} – {popis}", kotva))
    KONIEC_TEXTU.addprevious(p)
    predosly_typ = "li_cislo" if typ == "li" and blok[2] else typ

# --- zoznam literatúry (len citované zdroje, v poradí citácie) ---------------------------------
for kluc in sorted(set(ZDROJE) - set(PORADIE)):
    print(f"Poznámka: zdroj [@{kluc}] sa v texte necituje, do zoznamu sa nedostane.")
zmazat.update(range(180, 194))
predchadzajuci = el[179]
for kluc, cislo in sorted(PORADIE.items(), key=lambda x: x[1]):
    p = prvok("w:p", deti=[prvok("w:pPr", deti=[prvok("w:pStyle", {"w:val": "text"}),
                                                  prvok("w:jc", {"w:val": "left"})])])
    text = ZDROJE[kluc].replace("[cit. ", "[cit.\u00a0")
    for b in [beh(f"[{cislo}] ")] + behy_textu(text, datumy=True):
        p.append(b)
    predchadzajuci.addnext(p)
    predchadzajuci = p

# --- obsah, zoznam obrázkov, rozsah ---------------------------------------------------------------
sdt_obsah = el[88].find("w:sdtContent", NS)
for p in list(sdt_obsah):
    sdt_obsah.remove(p)
for i, (uroven, cislo, nazov, kotva) in enumerate(polozky_obsahu):
    p = polozka_zoznamu(PPR_TOC[uroven], cislo, nazov, str(STRANY.get(nazov, 1)), kotva)
    if i == 0:
        for j, r in enumerate(zaciatok_pola(' TOC \\o "1-3" \\h \\z \\u ')):
            p.insert(1 + j, r)
    if i == len(polozky_obsahu) - 1:
        p.append(pole("end"))
    sdt_obsah.append(p)

if obrazky:
    ppr_obr = copy.deepcopy(el[92].find("w:pPr", NS))
    for tab in ppr_obr.findall("w:tabs/w:tab", NS):
        if tab.get(q("w:val")) == "right":
            tab.set(q("w:pos"), "8487")  # číslo strany na rovnakom mieste ako v obsahu
    for i, (cislo_obr, _, _, _, text, kotva) in enumerate(obrazky):
        p = polozka_zoznamu(ppr_obr, "", text, str(STRANY.get(f"__obrazok{cislo_obr}", 1)), kotva)
        if i == 0:
            for j, r in enumerate(zaciatok_pola(' TOC \\h \\z \\c "Obrázok" ')):
                p.insert(1 + j, r)
        if i == len(obrazky) - 1:
            p.append(pole("end"))
        el[92].addprevious(p)
else:
    zmazat.update([90, 91, 93])  # bez obrázkov nie je zoznam obrázkov
zmazat.add(92)

# Rozsah: počet strán doplní Word (pole NUMPAGES), ak ho nepoznáme z vykresleného PDF
rozsah = el[32].findall("w:r", NS)[1]
el[32].remove(rozsah)
el[32].append(beh(" "))
if "__spolu" in STRANY:
    el[32].append(beh(str(STRANY["__spolu"])))
else:
    instr = prvok("w:instrText", text=" NUMPAGES ")
    instr.set(MEDZERA, "preserve")
    el[32].append(prvok("w:r", deti=[prvok("w:fldChar", {"w:fldCharType": "begin"})]))
    el[32].append(prvok("w:r", deti=[instr]))
    el[32].append(prvok("w:r", deti=[prvok("w:fldChar", {"w:fldCharType": "separate"})]))
    el[32].append(beh("??"))
    el[32].append(prvok("w:r", deti=[prvok("w:fldChar", {"w:fldCharType": "end"})]))
casti = [" strán"]
if obrazky:
    casti.append(pocet(len(obrazky), "obrázok", "obrázky", "obrázkov"))
if PRILOHY:
    casti.append(pocet(len(PRILOHY), "elektronická príloha", "elektronické prílohy", "elektronických príloh"))
el[32].append(beh(casti[0] + "".join(", " + c for c in casti[1:])))

for i in sorted(zmazat):
    if el[i].getparent() is not None:
        telo.remove(el[i])
if KRATKA:  # dokument začne prvým nadpisom textu (Úvod = strana 1)
    for e in list(telo):
        if e.find("w:pPr/w:pStyle", NS) is not None and e.find("w:pPr/w:pStyle", NS).get(q("w:val")) == "Heading1":
            break
        telo.remove(e)

koren = strom.getroot()
etree.cleanup_namespaces(koren, keep_ns_prefixes=[k for k in koren.nsmap if k])  # mc:Ignorable ich potrebuje
strom.write(os.path.join(PRACOVNY, "word", "document.xml"), xml_declaration=True, encoding="UTF-8", standalone=True)

# --- číslovanie zoznamov, obrázky, nastavenia, vlastnosti --------------------------------------
if cislovanie["nove_cisla"]:
    cesta = os.path.join(PRACOVNY, "word", "numbering.xml")
    cislovanie_xml = open(cesta, encoding="utf-8").read()
    nove = "".join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="3"/><w:lvlOverride w:ilvl="0">'
                   f'<w:startOverride w:val="1"/></w:lvlOverride></w:num>' for n in cislovanie["nove_cisla"])
    open(cesta, "w", encoding="utf-8").write(cislovanie_xml.replace("</w:numbering>", nove + "</w:numbering>"))

rels_cesta = os.path.join(PRACOVNY, "word", "_rels", "document.xml.rels")
rels = etree.parse(rels_cesta)
for cislo_obr, rid, cesta, pripona, _, _ in obrazky:
    ciel = f"media/obrazok{cislo_obr}.{pripona}"
    shutil.copy(cesta, os.path.join(PRACOVNY, "word", ciel))
    rels.getroot().append(etree.Element(f"{{{PR}}}Relationship", Id=rid, Target=ciel, Type=f"{R}/image"))
dokument_text = open(os.path.join(PRACOVNY, "word", "document.xml"), encoding="utf-8").read()
pouzite = set(re.findall(r'r:(?:id|embed)="(rId\d+)"', dokument_text))
typy_cesta = os.path.join(PRACOVNY, "[Content_Types].xml")
typy = open(typy_cesta, encoding="utf-8").read()
for vztah in list(rels.getroot()):
    druh = vztah.get("Type").rsplit("/", 1)[-1]
    if druh in ("image", "hyperlink") and vztah.get("Id") not in pouzite:
        rels.getroot().remove(vztah)
        if druh == "image":
            os.remove(os.path.join(PRACOVNY, "word", vztah.get("Target")))
            typy = re.sub(r'<Override PartName="/word/%s"[^>]*/>' % re.escape(vztah.get("Target")), "", typy)
rels.write(rels_cesta, xml_declaration=True, encoding="UTF-8", standalone=True)
open(typy_cesta, "w", encoding="utf-8").write(typy)

if not KRATKA:  # obsah, zoznam obrázkov a počet strán prepočíta Word pri otvorení
    cesta = os.path.join(PRACOVNY, "word", "settings.xml")
    nastavenia = open(cesta, encoding="utf-8").read()
    open(cesta, "w", encoding="utf-8").write(
        nastavenia.replace("<w:compat>", '<w:updateFields w:val="true"/><w:compat>'))

cesta = os.path.join(PRACOVNY, "docProps", "core.xml")
core = open(cesta, encoding="utf-8").read()
teraz = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
for vzor, nove in [(r"<dc:title>.*?</dc:title>|<dc:title/>", f"<dc:title>{NAZOV}</dc:title>"),
                   (r"<dc:creator>.*?</dc:creator>", f"<dc:creator>{MENO}</dc:creator>"),
                   (r"<cp:lastModifiedBy>.*?</cp:lastModifiedBy>", f"<cp:lastModifiedBy>{MENO}</cp:lastModifiedBy>"),
                   (r"<dc:language>.*?</dc:language>", "<dc:language>sk-SK</dc:language>"),
                   (r"(<dcterms:created [^>]*>).*?(</dcterms:created>)", rf"\g<1>{teraz}\g<2>"),
                   (r"(<dcterms:modified [^>]*>).*?(</dcterms:modified>)", rf"\g<1>{teraz}\g<2>"),
                   (r"<cp:revision>.*?</cp:revision>", "<cp:revision>1</cp:revision>"),
                   (r"<cp:lastPrinted>.*?</cp:lastPrinted>", "")]:
    core = re.sub(vzor, nove, core)
open(cesta, "w", encoding="utf-8").write(core)

# --- zbalenie -------------------------------------------------------------------------------------
priezvisko = unicodedata.normalize("NFKD", MENO.split()[-1] if MENO else "praca").encode("ascii", "ignore").decode()
os.makedirs(os.path.join(KOREN, "vystup"), exist_ok=True)
docx = os.path.join(KOREN, "vystup", f"{priezvisko}_AtletCoach_{'5_stran' if KRATKA else 'dokumentacia'}.docx")
with zipfile.ZipFile(docx, "w", zipfile.ZIP_DEFLATED) as z:
    subory = ["[Content_Types].xml"]
    for koren_dir, _, mena in os.walk(PRACOVNY):
        for meno in mena:
            rel = os.path.relpath(os.path.join(koren_dir, meno), PRACOVNY)
            if rel not in subory:
                subory.append(rel)
    for rel in subory:
        z.write(os.path.join(PRACOVNY, rel), rel)
shutil.rmtree(PRACOVNY)
slova = sum(len(b[1].split()) for b in BLOKY if b[0] in ("p", "li"))
print(f"Hotovo: {os.path.relpath(docx, KOREN)} | slov textu: {slova} | zdrojov: {len(PORADIE)} | obrázkov: {len(obrazky)}")
