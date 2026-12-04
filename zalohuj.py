# Záloha databázy a nahratých súborov (videá, obrázky a body kostry z analýz).
#
#   python zalohuj.py                 vytvorí zalohy/atletcoach_2026-12-04_0300.zip (necháva posledných 14 záloh)
#   python zalohuj.py --bez-videi     to isté bez videí (malý súbor, napríklad na každý deň)
#   python zalohuj.py --obnov SUBOR   obnoví databázu a súbory zo zálohy (aktuálne dáta najprv zálohuje)
#
# Na serveri ju spúšťa cron každú noc (pozri README, kapitola Nasadenie).
import datetime
import os
import sqlite3
import sys
import zipfile

import databaza

PRIECINOK = os.environ.get("ATLETCOACH_ZALOHY", "zalohy")   # kam sa ukladajú zálohy
DATA = os.environ.get("ATLETCOACH_DATA", "data")             # nahraté súbory (rovnaký priečinok ako v app.py)
KOLKO = 14                                                   # koľko najnovších záloh nechať


def kopia_databazy(ciel):
    """Kópia databázy cez zálohovanie priamo v SQLite: je správna, aj keď appka práve zapisuje.
    Obyčajné skopírovanie súboru by mohlo zachytiť databázu v polovici zápisu."""
    zdroj = sqlite3.connect(databaza.SUBOR)
    kopia = sqlite3.connect(ciel)
    zdroj.backup(kopia)
    kopia.close()
    zdroj.close()


def zalohuj(priecinok=PRIECINOK, data=DATA, s_videami=True):
    """Vytvorí zip s databázou a súbormi z priečinka data a vráti jeho cestu. Staré zálohy nad 14 zmaže."""
    os.makedirs(priecinok, exist_ok=True)
    cas = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    cesta = os.path.join(priecinok, f"atletcoach_{cas}.zip")
    docasna = os.path.join(priecinok, "atletcoach.db")
    kopia_databazy(docasna)
    with zipfile.ZipFile(cesta, "w", zipfile.ZIP_DEFLATED) as archiv:
        archiv.write(docasna, "atletcoach.db")
        for koren, _, subory in os.walk(data):              # všetky súbory v data/ aj v podpriečinkoch
            if not s_videami and os.path.basename(koren) == "videa":
                continue
            for subor in subory:
                plna = os.path.join(koren, subor)
                archiv.write(plna, os.path.join("data", os.path.relpath(plna, data)))
    os.remove(docasna)
    zalohy = sorted(z for z in os.listdir(priecinok) if z.startswith("atletcoach_") and z.endswith(".zip"))
    for stara in zalohy[:-KOLKO]:                            # názvy obsahujú dátum, takže najstaršie sú prvé
        os.remove(os.path.join(priecinok, stara))
    return cesta


def obnov(cesta, data=DATA):
    """Obnoví databázu a súbory zo zálohy. Súčasný stav najprv zálohuje, aby sa nič nestratilo."""
    zalohuj(os.path.join(PRIECINOK, "pred_obnovou"), data)
    with zipfile.ZipFile(cesta) as archiv:
        with archiv.open("atletcoach.db") as zo_zalohy, open(databaza.SUBOR, "wb") as subor:
            subor.write(zo_zalohy.read())
        for nazov in archiv.namelist():
            if nazov.startswith("data/") and not nazov.endswith("/") and ".." not in nazov:   # nič mimo data/
                ciel = os.path.join(data, os.path.relpath(nazov, "data"))
                os.makedirs(os.path.dirname(ciel), exist_ok=True)
                with archiv.open(nazov) as zo_zalohy, open(ciel, "wb") as subor:
                    subor.write(zo_zalohy.read())


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--obnov":
        obnov(sys.argv[2])
        print("Obnovené zo zálohy", sys.argv[2])
    else:
        print("Záloha:", zalohuj(s_videami="--bez-videi" not in sys.argv))
