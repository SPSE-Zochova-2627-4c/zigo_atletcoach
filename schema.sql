-- Návrh databázy AthleteCoach. Appka tento súbor vykoná pri každom spustení.
-- IF NOT EXISTS znamená: tabuľku vytvor, len keď ešte neexistuje (uložené dáta ostanú).

CREATE TABLE IF NOT EXISTS pouzivatel (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,                -- číslo používateľa, databáza ho dá sama
    meno              TEXT NOT NULL UNIQUE,                             -- prihlasovacie meno, nesmie sa opakovať
    heslo_hash        TEXT NOT NULL,                                    -- heslo neukladáme, len jeho hash
    rola              TEXT NOT NULL,                                    -- zverenec, trener alebo admin
    datum_registracie TEXT NOT NULL DEFAULT (date('now', 'localtime'))  -- napríklad 2026-11-13
);

-- Ktorý tréner trénuje ktorého zverenca. Zverenec má najviac jedného trénera (UNIQUE).
CREATE TABLE IF NOT EXISTS trener_zverenec (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    trener_id   INTEGER NOT NULL REFERENCES pouzivatel(id),         -- kto trénuje
    zverenec_id INTEGER NOT NULL UNIQUE REFERENCES pouzivatel(id),  -- koho trénuje
    potvrdene   INTEGER NOT NULL DEFAULT 0                          -- 0 = čaká na potvrdenie zverenca, 1 = potvrdené
);

-- Výsledky z pretekov. Čas je v sekundách (1:52.30 = 112.3), aby sa dal porovnávať a hľadať najlepší.
CREATE TABLE IF NOT EXISTS vysledok (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    zverenec_id INTEGER NOT NULL REFERENCES pouzivatel(id),  -- komu výsledok patrí
    disciplina  TEXT NOT NULL,                               -- napríklad 400 m
    cas         REAL NOT NULL,                               -- v sekundách, napríklad 47.4
    datum       TEXT NOT NULL,                               -- napríklad 2026-06-14
    preteky     TEXT                                         -- názov pretekov, nepovinné
);

-- Analýzy videa. Číselné výsledky sú uložené ako JSON text, obrázky a body kostry v priečinku data/analyzy.
CREATE TABLE IF NOT EXISTS analyza (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    zverenec_id INTEGER NOT NULL REFERENCES pouzivatel(id),         -- koho beh je na videu
    kod         TEXT NOT NULL UNIQUE,                               -- náhodný názov súborov tejto analýzy
    nazov       TEXT NOT NULL,                                      -- pôvodný názov videa
    datum       TEXT NOT NULL DEFAULT (date('now', 'localtime')),
    vysledok    TEXT NOT NULL                                       -- výsledky (kroky, priemery) ako JSON
);

-- Tréningy v kalendári. Tréner tréning naplánuje, zverenec potom zapíše, či ho splnil a ako sa cítil.
-- Zverenec si môže zapísať aj tréning, ktorý nikto neplánoval (vtedy je plán prázdny).
CREATE TABLE IF NOT EXISTS trening (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    zverenec_id INTEGER NOT NULL REFERENCES pouzivatel(id),  -- koho tréning
    zadal_id    INTEGER NOT NULL REFERENCES pouzivatel(id),  -- kto ho dal do kalendára (tréner alebo zverenec)
    datum       TEXT NOT NULL,                               -- napríklad 2026-11-24
    plan        TEXT NOT NULL DEFAULT '',                    -- čo má odbehať, napríklad 6 × 200 m, pauza 3 min
    splnene     INTEGER,                                     -- prázdne = zatiaľ nevyplnené, 1 = splnil, 0 = nesplnil
    zapis       TEXT NOT NULL DEFAULT ''                     -- čo naozaj odbehal a ako sa cítil
);

-- Merania stopkami s virtuálnou fotobunkou (živé stopky s kamerou alebo meranie z nahraného videa).
CREATE TABLE IF NOT EXISTS meranie (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    zverenec_id INTEGER NOT NULL REFERENCES pouzivatel(id),         -- koho beh sa meral
    datum       TEXT NOT NULL DEFAULT (date('now', 'localtime')),
    usek        TEXT NOT NULL,                                      -- napríklad 30 m z polovysokého štartu
    cas         REAL NOT NULL,                                      -- v sekundách, napríklad 3.95
    sposob      TEXT NOT NULL                                       -- kamera (živé stopky) alebo video
);
