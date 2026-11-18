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
| 2 | Zverenci, výsledky z pretekov, osobné rekordy, úprava výsledku | #13, #3 | november | hotovo |
| 3 | Analýza videa: kostra bežca, kroky, uhly, hodnotenie techniky | #10 | november | hotovo |
| 4 | Natrénované modely (kontakt so zemou, prekážky), medzičasy a kroky medzi prekážkami | #11 | december – február | |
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
| Profil `/profil` | presmeruje na prihlásenie | áno, aj žiadosť od trénera | áno | áno |
| Zverenci `/zverenci` | presmeruje na prihlásenie | 403 | svoji zverenci a žiadosti | všetci zverenci a ich tréneri |
| Výsledky zverenca `/zverenec/<id>` | presmeruje na prihlásenie | len svoje | len potvrdení zverenci | všetci |
| Analýza videa `/video`, výsledok `/analyza/<id>` | presmeruje na prihlásenie | len svoje | len potvrdení zverenci | všetci |
| Používatelia `/admin` | presmeruje na prihlásenie | 403 | 403 | áno |

Pri registrácii si človek vyberie, či je zverenec alebo tréner. Administrátora si nikto nezaregistruje sám:
úplne prvý zaregistrovaný používateľ je administrátor a ostatným mení rolu na stránke Používatelia.

### Zverenci, výsledky a osobné rekordy

1. Tréner na stránke Zverenci napíše používateľské meno zverenca a pošle mu žiadosť.
2. Zverenec ju v Profile prijme alebo odmietne. Kým ju neprijme, tréner jeho výsledky nevidí.
3. Zverenec aj jeho tréner potom môžu pridávať výsledky z pretekov: disciplína, čas (47.40 alebo 1:52.30),
   dátum a preteky. Výsledok sa dá upraviť aj zmazať.
4. Osobný rekord je najlepší čas v každej disciplíne. Neukladá sa, appka ho vždy vypočíta z výsledkov.
5. Spojenie môže kedykoľvek zrušiť tréner aj zverenec. Výsledky ostanú zverencovi.

### Analýza videa

Na stránke Analýza videa sa vyberie bežec, nahrá sa video behu natočené z boku a zadá sa výška bežca
(a pri spomalenom videe aj skutočné fps). Appka potom ukáže:

- **hodnotenie techniky**: priemerný kontakt so zemou, let, pomer let / kontakt, frekvenciu, dĺžku kroku, rýchlosť
  a uhly pri dopade (koleno, holeň, náklon trupu). Pri každej hodnote je pásmo z literatúry, „v poriadku“ alebo
  „pozor“ a pri „pozor“ aj tip na tréning,
- **dopady s kostrou**: obrázky prvých 8 dopadov s nakreslenou kostrou a uhlami,
- **všetky kroky** v tabuľke.

Video musí byť natočené z boku a kamera sa nesmie hýbať (statív). Analýzy zverenca sú aj na stránke jeho výsledkov.

## 2. Ako to funguje technicky

| Súbor | Čo robí |
|---|---|
| `app.py` | Flask appka: stránky (routy), registrácia, prihlásenie, kontrola rolí, zverenci a výsledky |
| `databaza.py` | funkcia `sql()`, ktorá vykoná SQL príkaz v databáze SQLite, a vytvorenie tabuliek |
| `casy.py` | prevod času medzi textom a sekundami (1:52.30 ↔ 112.3), dátum po slovensky, zoznam disciplín |
| `kostra.py` | číta video (OpenCV), na každej snímke nájde kostru bežca (MediaPipe) a uloží obrázky dopadov |
| `kroky.py` | z bodov kostry nájde dopady a odrazy, vypočíta kroky, rýchlosť a uhly (bez videa, dá sa testovať) |
| `technika.py` | pásma z literatúry a hodnotenie techniky |
| `schema.sql` | návrh databázy (tabuľky) |
| `templates/` | HTML šablóny (Jinja), `base.html` je spoločný rám s menu |
| `static/` | Bootstrap 5.3: štýly a skript pre menu na mobile |
| `test_app.py`, `test_kroky.py` | automatické testy (pytest) |
| `spustit.command` | spustenie dvojklikom na Macu |

### Databáza

| Tabuľka | Stĺpce | Na čo je |
|---|---|---|
| `pouzivatel` | `id`, `meno`, `heslo_hash`, `rola`, `datum_registracie` | používatelia a ich roly |
| `trener_zverenec` | `id`, `trener_id`, `zverenec_id`, `potvrdene` | ktorý tréner trénuje ktorého zverenca (0 = žiadosť čaká, 1 = potvrdené) |
| `vysledok` | `id`, `zverenec_id`, `disciplina`, `cas`, `datum`, `preteky` | výsledky z pretekov, čas v sekundách |
| `analyza` | `id`, `zverenec_id`, `kod`, `nazov`, `datum`, `vysledok` | analýzy videa, výsledky ako JSON text |

`trener_id`, `zverenec_id` sú cudzie kľúče: číslo, ktoré ukazuje na riadok v tabuľke `pouzivatel`. Zverenec má
najviac jedného trénera (`zverenec_id` je `UNIQUE`). Čas je uložený v sekundách, aby sa dal porovnať. Osobné rekordy
vypočíta jeden SQL príkaz:

```sql
SELECT disciplina, MIN(cas) AS najlepsi FROM vysledok WHERE zverenec_id = ? GROUP BY disciplina ORDER BY najlepsi
```

`GROUP BY` rozdelí výsledky podľa disciplíny a `MIN` z každej skupiny vyberie najmenší čas. Hodnoty idú do SQL
príkazov cez `?`, takže nikto nemôže cez formulár podstrčiť vlastný SQL príkaz (SQL injection).

### Analýza videa krok za krokom

1. **Kostra.** OpenCV číta video snímku po snímke. MediaPipe Pose (model `pose_landmarker_full`, stiahne sa sám pri
   prvej analýze) na každej snímke nájde 33 bodov tela, napríklad bedrá, kolená, členky, päty a špičky.
2. **Dopad a odraz.** Kamera stojí, takže chodidlo na zemi sa v obraze nehýbe, kým bežec beží ďalej. Appka
   vyhladí pohyb bodov (kĺzavý priemer) a pre každú snímku porovná rýchlosť chodidla s rýchlosťou panvy. Chodidlo,
   ktoré je pomalšie ako polovica rýchlosti bežca, je na zemi. Prvá snímka na zemi je dopad, posledná je odraz.
3. **Časy.** Kontakt = počet snímok na zemi / fps. Let = čas od odrazu po dopad druhej nohy. Frekvencia =
   1 / čas od dopadu po dopad druhej nohy.
4. **Dĺžky.** Mierka obrazu sa vypočíta z výšky bežca: stehno a holeň majú spolu asi 49 % výšky človeka
   (antropometrické tabuľky Drillisa a Continiho) a pri zábere z boku sa ich dĺžka takmer nemení. Dĺžka kroku =
   vzdialenosť miest, kde stáli chodidlá pri dvoch dopadoch po sebe. Rýchlosť = dĺžka kroku / čas kroku.
5. **Uhly** pri dopade: koleno (bedro–koleno–členok, 180° = vystreté), holeň a trup ako odklon od zvislice
   (+ znamená dopredu).
6. **Hodnotenie** porovná priemery s pásmami pre beh v plnej rýchlosti (Mann; Haugen a kol. 2019;
   Weyand a kol. 2000).

Body kostry z každej analýzy sa uložia do `data/analyzy`, lebo budú vstupom na trénovanie modelu vo fáze 4.
Nahraté videá sú v `data/videa`. Priečinok `data/` sa do Gitu neukladá.

### Prihlásenie

1. Pri registrácii appka zmení heslo na hash (`generate_password_hash`) a do databázy uloží len hash.
2. Pri prihlásení nájde používateľa podľa mena a `check_password_hash` overí, či zadané heslo patrí k hashu.
3. Ak áno, uloží jeho `id` do session. Session je cookie podpísaná tajným kľúčom, prehliadač ju nemôže zmeniť.
4. Každá chránená stránka zavolá `len_pre(...)` s rolami, ktoré ju smú vidieť. Neprihláseného presmeruje
   na prihlásenie, používateľovi s inou rolou vráti chybu 403.
5. Stránky so zverencom navyše zavolajú `moze_vidiet(...)`: administrátor smie všetko, zverenec len seba
   a tréner len zverenca, ktorý jeho žiadosť potvrdil.
6. Odhlásenie session vymaže.

## 3. Spustenie

Na Macu stačí dvakrát kliknúť na `spustit.command`. Ručne:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    python app.py

Potom otvor http://127.0.0.1:5001. Databáza `atletcoach.db` sa vytvorí sama pri prvom spustení
a nové tabuľky sa do nej doplnia pri ďalšom spustení. Prvá inštalácia knižníc trvá dlhšie (MediaPipe a OpenCV
majú spolu okolo 200 MB).

## 4. Nasadenie

Pribudne vo fáze 7.

## 5. Bezpečnosť a známe obmedzenia

- Heslá sú uložené len ako hash, hodnoty idú do SQL cez `?` a každá stránka kontroluje rolu na serveri.
- Tréner vidí výsledky zverenca až po jeho súhlase. Zverenec nevidí výsledky iných zverencov.
- Zatiaľ chýba zmena hesla, ochrana formulárov pred CSRF a obmedzenie počtu pokusov o prihlásenie (fáza 7).
- Na serveri treba nastaviť vlastný tajný kľúč v premennej prostredia `SECRET_KEY`.
- Obrázky dopadov sa posielajú len cez stránku, ktorá kontroluje prístup, nie ako verejné súbory.
- Analýza beží priamo počas odoslania formulára, takže stránka sa načítava, kým analýza neskončí (pri spomalenom
  videe desiatky sekúnd).
- Pravidlo pre dopad a odraz potrebuje kameru na statíve. Pri kamere, ktorá sleduje bežca, nefunguje.
- Na umelom behu so známym kontaktom 100 ms pravidlo namerá okolo 90 ms (240 fps) a okolo 80 ms (30 fps):
  vyhladenie posúva hranice kontaktu. Pri 30 fps trvá jedna snímka 33 ms, preto je meranie len orientačné.
  Toto má zlepšiť natrénovaný model vo fáze 4.

## 6. Testy

    pytest

V `test_app.py` a `test_kroky.py` je 23 testov:

- **Fáza 1:** domovská stránka, prvý používateľ je administrátor, zverenec a tréner nevidia stránky pre iné roly,
  neprihláseného presmeruje na prihlásenie, zlé heslo, heslo sa neukladá priamo a nikto sa nezaregistruje ako
  administrátor.
- **Fáza 2:** prevod časov a dátumov, tréner vidí zverenca až po potvrdení, zverenec môže trénera odmietnuť,
  zverenec nevidí iného zverenca, administrátor vidí všetkých, osobný rekord je najlepší čas, zlý čas sa neuloží,
  úprava a zmazanie výsledku a cudzí výsledok sa nedá zmazať.
- **Fáza 3:** na umelom behu (známy kontakt 100 ms, let 120 ms, krok 220 ms) appka nájde dopady, nohy sa striedajú,
  sedí kontakt, let, frekvencia a dĺžka kroku; uhol, hodnotenie techniky, nahratie videa (skutočná analýza je
  v teste nahradená falošnou) a odmietnutie súboru, ktorý nie je video.

Každý test má vlastnú prázdnu databázu.

## 7. Technické parametre

| Oblasť | Technológia |
|---|---|
| Jazyk a server | Python 3.13, Flask 3.1, šablóny Jinja |
| Databáza | SQLite cez modul `sqlite3`, ktorý je priamo v Pythone |
| Vzhľad | Bootstrap 5.3, uložený v `static/` (funguje aj bez internetu) |
| Počítačové videnie | MediaPipe 1.2.3 (Pose Landmarker, 33 bodov kostry), OpenCV (čítanie videa, kreslenie kostry) |
| Testy | pytest |
| Nástroje | Git a GitHub, VS Code |
