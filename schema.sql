-- Návrh databázy AtletCoach. Appka tento súbor vykoná pri každom spustení.
-- IF NOT EXISTS znamená: tabuľku vytvor, len keď ešte neexistuje (uložené dáta ostanú).

CREATE TABLE IF NOT EXISTS pouzivatel (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,                -- číslo používateľa, databáza ho dá sama
    meno              TEXT NOT NULL UNIQUE,                             -- prihlasovacie meno, nesmie sa opakovať
    heslo_hash        TEXT NOT NULL,                                    -- heslo neukladáme, len jeho hash
    rola              TEXT NOT NULL,                                    -- zverenec, trener alebo admin
    datum_registracie TEXT NOT NULL DEFAULT (date('now', 'localtime'))  -- napríklad 2026-11-13
);
