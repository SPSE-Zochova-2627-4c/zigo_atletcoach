# Stopky s virtuálnou fotobunkou: kedy bežec pretne čiaru v obraze.
#
# Fotobunka na štadióne je lúč svetla. Keď ho bežec preruší, čas sa zastaví. My namiesto lúča sledujeme úzky
# zvislý pásik obrazu (čiaru). Kým cez čiaru nikto nebeží, pásik vyzerá stále rovnako (pozadie). Keď ju bežec
# pretne, veľká časť pásika sa zmení. Rovnako funguje aj cieľová kamera (fotofiniš): sníma len úzky pásik
# na cieľovej čiare a pásiky z jednotlivých okamihov poskladá vedľa seba do jedného obrázka.
import cv2
import numpy as np

from kostra import snimky_videa, zopakovane_snimky

SIRKA_PASIKA = 2          # pásik je čiara ± 2 pixely, spolu 5 pixelov
PRAH_JASU = 30            # bod sa zmenil, keď sa jeho jas líši od pozadia o viac ako 30 (z 255)


def pasik(snimka, x):
    """Sivý zvislý pásik obrazu okolo čiary x (v pixeloch)."""
    seda = cv2.cvtColor(snimka, cv2.COLOR_BGR2GRAY)
    return seda[:, max(0, x - SIRKA_PASIKA):x + SIRKA_PASIKA + 1].astype(np.int16)   # int16: rozdiel môže byť záporný


def zakrytie(pasiky, fps):
    """Pre každú snímku vráti, aká časť čiary je zakrytá (0 = nič, 1 = celá).

    Pozadie je medián pásikov z okolitých 2 sekúnd (±1 s): bežec je na čiare len chvíľu, takže v okolí je väčšinu
    času pozadie. Pomalé zmeny, napríklad mraky alebo svetlo, sa tak započítajú do pozadia a fotobunku nespustia.
    Pozadie stačí vypočítať raz za štvrť sekundy.
    """
    vsetky = np.stack(pasiky)                                     # všetky pásiky naraz: snímky × výška × šírka
    okno = max(3, round(fps))                                     # ±1 s
    krok = max(1, round(fps / 4))
    pozadia = {}
    vysledok = []
    for cislo in range(len(pasiky)):
        stred = cislo // krok * krok
        if stred not in pozadia:
            pozadia[stred] = np.median(vsetky[max(0, stred - okno):stred + okno + 1], axis=0)
        zmenene = np.abs(vsetky[cislo] - pozadia[stred]) > PRAH_JASU
        vysledok.append(float(zmenene.mean()))                    # podiel zmenených bodov
    return vysledok


def prechody(zakrytia, prah, fps):
    """Snímky, na ktorých niekto pretne čiaru: zakrytie stúpne nad prah.

    Prechod platí, len keď sa čiara do 2 sekúnd znova uvoľní (zakrytie klesne pod tretinu prahu), teda bežec ju
    prebehol. Keď ostane zakrytá až do konca videa, nebol to bežec, ale napríklad pohyb kamery na konci nahrávania.
    Ďalší prechod (ďalší bežec) sa začne počítať až po uvoľnení čiary, takže jeden bežec nespustí fotobunku dvakrát.
    """
    najdene, zaciatok = [], None                     # zaciatok = snímka, odkedy je čiara zakrytá
    for cislo, z in enumerate(zakrytia):
        if zaciatok is None and z >= prah:
            zaciatok = cislo
        elif zaciatok is not None and z < prah / 3:
            if cislo - zaciatok <= 2 * fps:
                najdene.append(zaciatok)
            zaciatok = None
    return najdene


def fotofinis(stlpce, znacky, fps, popisy):
    """Obrázok ako z cieľovej kamery: stĺpce obrazu z čiary poskladané vedľa seba, čas ide zľava doprava.

    Červená čiara a popis označia snímky, na ktorých fotobunka zastavila čas. Obrázok je len výrez okolo prechodov
    (0,3 s pred prvým a 0,3 s po poslednom), aby nebol zbytočne dlhý."""
    okraj = round(0.3 * fps)
    od = max(0, min(znacky) - okraj) if znacky else 0
    do = min(len(stlpce), max(znacky) + okraj + 1) if znacky else len(stlpce)
    obraz = np.hstack(stlpce[od:do])                              # stĺpce vedľa seba: výška × počet snímok
    sirka = max(400, obraz.shape[1])                              # pri obyčajnom videe (30 fps) obrázok roztiahneme
    obraz = cv2.resize(obraz, (sirka, obraz.shape[0]), interpolation=cv2.INTER_NEAREST)
    nasobok = sirka / (do - od)                                   # koľko pixelov má jedna snímka
    for znacka, popis in zip(znacky, popisy):
        x = int((znacka - od + 0.5) * nasobok)
        cv2.line(obraz, (x, 0), (x, obraz.shape[0]), (0, 0, 255), 2)
        cv2.putText(obraz, popis, (x + 4, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    return obraz


def zmeraj_video(cesta, ciary, fps_zadane=None, s_obrazkami=False):
    """Zmeria, kedy niekto pretne čiary v obraze. ciary = poloha čiar ako časť šírky obrazu, napríklad (0.5,)
    pre jednu čiaru v strede alebo (0.2, 0.8) pre štart a cieľ letmého úseku. fps_zadane = skutočné fps pri
    natáčaní spomaleného videa (telefón ho často uloží ako obyčajných 30 fps).

    Vráti fps a pre každú čiaru zoznam časov prechodov v sekundách od začiatku videa. So s_obrazkami=True pridá
    ku každej čiare obrázok fotofinišu vo formáte JPEG (bajty, stránka ho ukáže priamo, neukladá sa na disk)."""
    video = cv2.VideoCapture(cesta)
    fps = fps_zadane or video.get(cv2.CAP_PROP_FPS) or 30
    video.release()
    kopie, vsetkych = zopakovane_snimky(cesta)                   # zopakované snímky (záznam obrazovky) vynecháme
    if vsetkych > len(kopie):
        fps = fps * (vsetkych - len(kopie)) / vsetkych            # kópie nie sú skutočný čas
    pasiky = [[] for _ in ciary]
    stlpce = [[] for _ in ciary]
    for _, snimka in snimky_videa(cesta, kopie):
        sirka = snimka.shape[1]
        for i, ciara in enumerate(ciary):
            x = min(sirka - 1, max(0, round(ciara * sirka)))
            pasiky[i].append(pasik(snimka, x))
            stlpce[i].append(snimka[:, x:x + 1])                  # farebný stĺpec na fotofiniš
    if not pasiky[0] or len(pasiky[0]) < 3:
        raise ValueError("Video je príliš krátke alebo sa nedá prečítať.")
    vysledok = {"fps": round(fps, 2), "snimok": len(pasiky[0]), "ciary": []}
    for i, ciara in enumerate(ciary):
        zakrytia = zakrytie(pasiky[i], fps)
        zaklad = float(np.median(zakrytia))                      # zakrytie, keď cez čiaru nikto nebeží (šum)
        prah = zaklad + max(0.04, 0.4 * (max(zakrytia) - zaklad))   # 40 % cesty od šumu k najväčšiemu zakrytiu
        najdene = prechody(zakrytia, prah, fps)
        casy = [round(c / fps, 3) for c in najdene]
        vysledok["ciary"].append({"poloha": ciara, "snimky": najdene, "casy": casy})
        if s_obrazkami and najdene:
            popisy = [f"{c - casy[0]:+.2f} s" if j else f"{c:.2f} s" for j, c in enumerate(casy)]
            obraz = fotofinis(stlpce[i], najdene, fps, popisy)
            vysledok["ciary"][-1]["obrazok"] = cv2.imencode(".jpg", obraz)[1].tobytes()   # JPEG v pamäti
    return vysledok


def cas_useku(vysledok):
    """Pri dvoch čiarach (štart a cieľ v zábere) čas od prvého prechodu štartovej po prvý prechod cieľovej čiary
    po ňom. Vráti sekundy alebo None, keď bežec niektorú čiaru nepretol."""
    if len(vysledok["ciary"]) < 2 or not vysledok["ciary"][0]["casy"]:
        return None
    start = vysledok["ciary"][0]["casy"][0]
    ciel = [c for c in vysledok["ciary"][1]["casy"] if c > start]
    return round(ciel[0] - start, 3) if ciel else None
