#!/bin/bash
# Spustí AthleteCoach. Stačí dvakrát kliknúť na tento súbor vo Finderi.

cd "$(dirname "$0")"                        # prejdi do priečinka projektu (tam, kde je tento súbor)

if [ ! -d .venv ]; then                     # ak ešte nie je virtuálne prostredie,
    python3 -m venv .venv                   # vytvor ho
fi

source .venv/bin/activate                   # zapni virtuálne prostredie
pip install -q -r requirements.txt          # nainštaluj knižnice zo zoznamu (ak už sú, nič sa nestane)

(sleep 2 && open http://127.0.0.1:5001) &   # o 2 sekundy otvor stránku v prehliadači
python app.py                               # spusti appku (zastavíš ju Ctrl+C alebo zavretím okna)
