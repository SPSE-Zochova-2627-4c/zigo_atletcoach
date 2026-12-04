# Práca s databázou. Celá databáza je jeden súbor atletcoach.db v priečinku projektu.
import os
import sqlite3

SUBOR = os.environ.get("ATLETCOACH_DB", "atletcoach.db")   # na serveri sa dá nastaviť iná cesta (premenná prostredia)


def sql(prikaz, parametre=()):
    """Vykoná jeden SQL príkaz a vráti riadky výsledku (pri SELECT, inak prázdny zoznam)."""
    spojenie = sqlite3.connect(SUBOR)                        # otvor databázu
    spojenie.row_factory = sqlite3.Row                       # riadok bude ako slovník: riadok["meno"]
    riadky = spojenie.execute(prikaz, parametre).fetchall()  # vykonaj príkaz a vezmi všetky riadky
    spojenie.commit()                                        # ulož zmeny (pri INSERT, UPDATE, DELETE)
    spojenie.close()                                         # zavri databázu
    return riadky


def vytvor_tabulky():
    """Vytvorí tabuľky zo súboru schema.sql. Tabuľky, ktoré už sú, nechá tak."""
    with open("schema.sql", encoding="utf-8") as subor:
        prikazy = subor.read()
    spojenie = sqlite3.connect(SUBOR)
    spojenie.executescript(prikazy)                          # vykonaj všetky príkazy zo súboru
    spojenie.close()
