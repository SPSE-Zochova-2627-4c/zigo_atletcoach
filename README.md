# AtletCoach

Webová aplikácia pre trénera a jeho bežcov.

Maturitný projekt, SPŠE Zochova 9, Bratislava, 2026/2027, Tomáš Žigo

## Zadanie

> Cieľom projektu je navrhnúť, naprogramovať a nasadiť webovú aplikáciu, ktorá pomôže vyhodnocovať a sledovať výkony
> atlétov, špeciálne bežcov. Aplikácia pracuje so štyrmi úrovňami prístupu, neprihláseným používateľom, prihláseným
> zverencom (atlétom), prihláseným trénerom a prihláseným administrátorom. Tréner v nej spravuje zverencov, ich výsledky
> z pretekov a osobné rekordy, ktoré sa dajú automaticky načítať aj zo stránky World Athletics. V kalendári plánuje
> tréningy a sleduje, ako ich zverenci splnili, vývoj výkonnosti zobrazujú grafy. Zverenec má vlastné prihlásenie,
> zapisuje si tréningy a vidí len svoje údaje. Jadrom aplikácie je analýza behu z videa, v ktorom softvér rozpozná
> postavu bežca, sleduje pohyb chodidiel voči zemi a vyhodnotí parametre techniky. Pri behu cez prekážky odmeria
> medzičasy a počet krokov medzi prekážkami. Súčasťou sú aj stopky s kamerou a virtuálnou fotobunkou, ktorá zastaví
> čas keď bežec pretne čiaru v obraze.

## Postup po fázach

Projekt vzniká znova od nuly, po fázach. Každá fáza patrí k issues na GitHube.
Predchádzajúca verzia projektu je vo vetve `stara-verzia`.

| Fáza | Čo pribudne | Issues | Kedy | Stav |
|---|---|---|---|---|
| 0 | Prvá stránka vo Flasku, Git, spúšťač | – | november | hotovo |
| 1 | Registrácia, prihlásenie, 4 úrovne prístupu, databáza | #8, #9 | november | hotovo |
| 2 | Zverenci, výsledky z pretekov, osobné rekordy, úprava výsledku | #13, #3 | november – december | |
| 3 | Analýza videa: kostra bežca, kroky, uhly, hodnotenie techniky | #10 | december | |
| 4 | Prekážky: medzičasy a kroky, vlastné natrénované modely | #11 | január – február | |
| 5 | Plán tréningov v kalendári, zápis tréningov, grafy | #15, #16 | marec | |
| 6 | Stopky s virtuálnou fotobunkou, import z World Athletics | #12, #14 | marec | |
| 7 | Automatické testy na GitHube, nasadenie s HTTPS, zálohy | #18, #1, #2 | apríl | |
| 8 | Skúška s trénerom a na pretekoch, dokumentácia, prezentácia | #6, #4, #7, #5 | apríl – máj | |

Prepojenie so Stravou (#17) nie je v zadaní, pribudne len ak ostane čas.

## Obsah

1. [Čo appka robí](#1-čo-appka-robí)
2. [Ako to funguje technicky](#2-ako-to-funguje-technicky)
3. [Spustenie](#3-spustenie)
4. [Nasadenie](#4-nasadenie)
5. [Bezpečnosť a známe obmedzenia](#5-bezpečnosť-a-známe-obmedzenia)
6. [Testy](#6-testy)
7. [Technické parametre](#7-technické-parametre)

## 1. Čo appka robí

### Úrovne prístupu

| Stránka | neprihlásený | zverenec | tréner | administrátor |
|---|---|---|---|---|
| Domov `/` | áno | áno | áno | áno |
| Registrácia `/registracia`, prihlásenie `/prihlasenie` | áno | áno | áno | áno |
| Profil `/profil` | presmeruje na prihlásenie | áno | áno | áno |
| Zverenci `/zverenci` | presmeruje na prihlásenie | 403 | áno | áno |
| Používatelia `/admin` | presmeruje na prihlásenie | 403 | 403 | áno |

Pri registrácii si človek vyberie, či je zverenec alebo tréner. Administrátora si nikto nezaregistruje sám:
úplne prvý zaregistrovaný používateľ je administrátor a ostatným mení rolu na stránke Používatelia.

## 2. Ako to funguje technicky

| Súbor | Čo robí |
|---|---|
| `app.py` | Flask appka: stránky (routy), registrácia, prihlásenie, kontrola rolí |
| `databaza.py` | funkcia `sql()`, ktorá vykoná SQL príkaz v databáze SQLite, a vytvorenie tabuliek |
| `schema.sql` | návrh databázy (tabuľky) |
| `templates/` | HTML šablóny (Jinja), `base.html` je spoločný rám s menu |
| `static/` | Bootstrap 5.3: štýly a skript pre menu na mobile |
| `test_app.py` | automatické testy (pytest) |
| `spustit.command` | spustenie dvojklikom na Macu |

### Databáza

Tabuľka `pouzivatel`: `id`, `meno` (nesmie sa opakovať), `heslo_hash`, `rola` (zverenec, trener alebo admin)
a `datum_registracie`. Hodnoty idú do SQL príkazov cez `?`, takže nikto nemôže cez formulár podstrčiť vlastný
SQL príkaz (SQL injection).

### Prihlásenie

1. Pri registrácii appka zmení heslo na hash (`generate_password_hash`) a do databázy uloží len hash.
2. Pri prihlásení nájde používateľa podľa mena a `check_password_hash` overí, či zadané heslo patrí k hashu.
3. Ak áno, uloží jeho `id` do session. Session je cookie podpísaná tajným kľúčom, prehliadač ju nemôže zmeniť.
4. Každá chránená stránka zavolá `len_pre(...)` s rolami, ktoré ju smú vidieť. Neprihláseného presmeruje
   na prihlásenie, používateľovi s inou rolou vráti chybu 403.
5. Odhlásenie session vymaže.

## 3. Spustenie

Na Macu stačí dvakrát kliknúť na `spustit.command`. Ručne:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python app.py

Potom otvor http://127.0.0.1:5001. Databáza `atletcoach.db` sa vytvorí sama pri prvom spustení.

## 4. Nasadenie

Pribudne vo fáze 7.

## 5. Bezpečnosť a známe obmedzenia

- Heslá sú uložené len ako hash, hodnoty idú do SQL cez `?` a každá stránka kontroluje rolu na serveri.
- Zatiaľ chýba zmena hesla, ochrana formulárov pred CSRF a obmedzenie počtu pokusov o prihlásenie (fáza 7).
- Na serveri treba nastaviť vlastný tajný kľúč v premennej prostredia `SECRET_KEY`.

## 6. Testy

    pytest

V `test_app.py` je 8 testov: domovská stránka, prvý používateľ je administrátor, zverenec a tréner nevidia
stránky pre iné roly, neprihláseného presmeruje na prihlásenie, zlé heslo, heslo sa neukladá priamo a nikto sa
nezaregistruje ako administrátor. Každý test má vlastnú prázdnu databázu.

## 7. Technické parametre

| Oblasť | Technológia |
|---|---|
| Jazyk a server | Python 3.13, Flask 3.1, šablóny Jinja |
| Databáza | SQLite cez modul `sqlite3`, ktorý je priamo v Pythone |
| Vzhľad | Bootstrap 5.3, uložený v `static/` (funguje aj bez internetu) |
| Testy | pytest |
| Nástroje | Git a GitHub, VS Code |
