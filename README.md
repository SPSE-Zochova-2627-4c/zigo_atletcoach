# AthleteCoach

[![Testy](https://github.com/SPSE-Zochova-2627-4c/zigo_atletcoach/actions/workflows/testy.yml/badge.svg)](https://github.com/SPSE-Zochova-2627-4c/zigo_atletcoach/actions/workflows/testy.yml)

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
| 4 | Natrénované modely (kontakt so zemou, prekážky), medzičasy a kroky medzi prekážkami | #11 | november – február | model kontaktu, medzičasy a prvá verzia detektora prekážok hotové |
| 5 | Plán tréningov v kalendári, zápis tréningov, grafy | #15, #16 | november | hotovo |
| 6 | Stopky s virtuálnou fotobunkou, import z World Athletics | #12, #14 | december | hotovo |
| 7 | Automatické testy na GitHube, nasadenie s HTTPS, zálohy, zmena hesla | #18, #1, #2 | december | hotovo, chýba len server s doménou |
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
| Kalendár `/kalendar/<id>`, tréning `/trening/<id>` | presmeruje na prihlásenie | len svoj, zapisuje | len potvrdení zverenci, plánuje | všetci |
| Graf výsledkov `/graf/<id>` | presmeruje na prihlásenie | len svoj | len potvrdení zverenci | všetci |
| Analýza videa `/video`, výsledok `/analyza/<id>` | presmeruje na prihlásenie | len svoje | len potvrdení zverenci | všetci |
| Stopky `/stopky`, stopky z videa `/stopky/video` | presmeruje na prihlásenie | áno, ukladá len sebe | áno, ukladá potvrdeným zverencom | áno |
| Import z World Athletics `/zverenec/<id>/world-athletics` | presmeruje na prihlásenie | len sebe | len potvrdeným zverencom | všetkým |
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
6. **Vývoj výkonnosti:** v každej disciplíne s aspoň dvoma výsledkami je graf časov podľa dátumu. Rýchlejší čas
   je hore a prerušovaná čiara ukazuje osobný rekord.

### Kalendár tréningov

1. Tréner otvorí kalendár zverenca (Zverenci → Kalendár) a do dňa naplánuje tréning, napríklad
   „6 × 200 m, pauza 3 min“.
2. Zverenec ho vidí vo svojom kalendári (menu Kalendár). Po tréningu ho otvorí, označí „splnil som“ alebo
   „nesplnil som“ a napíše, čo naozaj odbehal a ako sa cítil.
3. Zverenec si môže zapísať aj tréning, ktorý nikto neplánoval (napríklad výbeh). Ten je hneď splnený.
4. Farby: sivá = naplánovaný, zelená = splnený, červená = nesplnený. Nad kalendárom je, koľko naplánovaných
   tréningov zverenec v mesiaci splnil, a pod ním zoznam tréningov s celým textom.
5. Plán mení tréner, zápis o splnení len zverenec. Zmazať tréning môže ten, kto ho zapísal, a administrátor.

### Analýza videa

Na stránke Analýza videa sa vyberie bežec, nahrá sa video behu natočené z boku a zadá sa výška bežca
(a pri spomalenom videe aj skutočné fps). Appka potom ukáže:

- **hodnotenie techniky**: priemerný kontakt so zemou, let, pomer let / kontakt, frekvenciu, dĺžku kroku, rýchlosť
  a uhly pri dopade (koleno, holeň, náklon trupu). Pri každej hodnote je pásmo z literatúry, „v poriadku“ alebo
  „pozor“ a pri „pozor“ aj tip na tréning,
- **dopady s kostrou**: obrázky prvých 8 dopadov s nakreslenou kostrou a uhlami,
- **všetky kroky** v tabuľke.

Video musí byť natočené z boku a kamera sa nesmie hýbať (statív). Analýzy zverenca sú aj na stránke jeho výsledkov.

### Beh cez prekážky

Vo formulári sa namiesto „Šprint po rovine“ vyberie prekážková disciplína (100 m prek., 110 m prek. aj
v kategóriách U18 a U20, 400 m prek.). Appka potom ukáže pre každú prekážku na videu:

- **odrazovú nohu** a **let nad prekážkou** (od odrazu po dopad),
- **prekážkový krok**: vzdialenosť od odrazu pred prekážkou po dopad za ňou (pri kamere na statíve),
- **medzičas** od dopadu za prekážkou po dopad za ďalšou, ako keď ho tréner stopuje,
- **počet krokov medzi prekážkami** (rytmus, napríklad 3 pri 110 m prek.) a **rýchlosť** medzi prekážkami,
  ktorá sa dá vypočítať bez kalibrácie, lebo vzdialenosť prekážok určujú pravidlá (8,5 m, 9,14 m, 35 m),
- **odraz pred prekážkou** a **dopad za prekážkou** v metroch: prekážku na snímke nájde natrénovaný model YOLO.
  Kliknutím na číslo prekážky sa ukáže snímka odrazu s nájdenými prekážkami.

Pod tabuľkou je zhrnutie: priemerný medzičas, rytmus, odrazová noha (alebo „striedavo“) a o koľko percent sa
medzičas od prvej po poslednú prekážku zmenil.

### Stopky s virtuálnou fotobunkou

**Živé stopky** (menu Stopky): mobil alebo notebook na statíve sníma dráhu z boku. V obraze je červená cieľová
čiara, ktorú posunieme na cieľ na dráhe. Keď ju bežec pretne, stopky sa zastavia ako pri fotobunke. Štart:

- **tlačidlom Štart** (tréner stlačí pri štarte),
- **zvukom**: tlesknutie alebo píšťalka. Stopky odpočítajú čas, za ktorý zvuk doletel od štartu k mobilu
  (343 m/s, na 30 m je to 0,09 s),
- **štartovou čiarou**: zelená čiara v obraze, napríklad pri letmom úseku, keď je v zábere štart aj cieľ.

Pod stopkami je **cieľová fotografia**: stĺpce obrazu z cieľovej čiary poskladané vedľa seba, ako pri cieľovej kamere
na pretekoch. Čas sa dá uložiť k zverencovi (úsek, napríklad „30 m z polovysokého štartu“, a čas). Merania sú
na stránke zverenca v časti Merania stopkami. Meria sa priamo v prehliadači, video sa nikam neposiela.

**Stopky z videa** (`/stopky/video`): nahrá sa video a appka nájde snímku, na ktorej bežec pretne čiaru. Pri
spomalenom videe (240 snímok za sekundu) je to presné na 0,004 s. Dá sa merať:

- prechod cieľovou čiarou: čas od začiatku videa, a pri viacerých bežcoch poradie a rozdiely,
- úsek medzi dvoma čiarami: čas a pri zadanej vzdialenosti aj priemerná rýchlosť.

Ku každej čiare ukáže cieľovú fotografiu s vyznačeným okamihom, keď sa čas zastavil.

### Import z World Athletics

Na stránke zverenca je tlačidlo **Načítať z World Athletics**. Vloží sa adresa profilu atléta
(napríklad `https://worldathletics.org/athletes/slovak-republic/tomas-zigo-15197600`) alebo len jeho číslo. Appka
ukáže osobné rekordy a výsledky z posledného roka v disciplínach, ktoré pozná, a uloží len tie, ktoré zaškrtneme.
Výsledky, ktoré už v appke sú, sa druhýkrát nepridajú. Štafety, prekážky s inou výškou, skoky, výsledky
s nelegálnym vetrom a medzičasy (split) vynechá a povie prečo. Ak sa stránka World Athletics nedá načítať, dá sa
profil uložiť v prehliadači ako súbor HTML a nahrať ho.

## 2. Ako to funguje technicky

| Súbor | Čo robí |
|---|---|
| `app.py` | Flask appka: stránky (routy), registrácia, prihlásenie, kontrola rolí, zverenci a výsledky |
| `databaza.py` | funkcia `sql()`, ktorá vykoná SQL príkaz v databáze SQLite, a vytvorenie tabuliek |
| `casy.py` | prevod času medzi textom a sekundami (1:52.30 ↔ 112.3), dátum po slovensky, názvy mesiacov, zoznam disciplín |
| `kostra.py` | číta video (OpenCV), na každej snímke nájde kostru bežca (MediaPipe) a uloží obrázky dopadov |
| `kroky.py` | z bodov kostry nájde dopady a odrazy, vypočíta kroky, rýchlosť a uhly (bez videa, dá sa testovať) |
| `technika.py` | pásma z literatúry a hodnotenie techniky |
| `prekazky.py` | prechody cez prekážky, medzičasy, kroky medzi prekážkami, výšky a vzdialenosti prekážok |
| `model_kontakt.joblib` | natrénovaný model „noha na zemi / vo vzduchu“ |
| `model_prekazky.pt` | natrénovaný detektor prekážok YOLO11n |
| `trenovanie/` | trénovacie skripty, výsledky, kontrola označení a malé testovacie dáta |
| `stopky.py` | virtuálna fotobunka pre nahrané video (OpenCV): kedy bežec pretne čiaru, cieľová fotografia |
| `world_athletics.py` | import z World Athletics: stiahne profil, prečíta údaje zo stránky a prevedie disciplíny a časy |
| `static/stopky.js` | živé stopky v prehliadači (JavaScript): kamera, fotobunka, štart zvukom, cieľová fotografia |
| `testovacie_data/` | údaje z profilu na World Athletics na testy importu |
| `zalohuj.py` | záloha databázy a nahratých súborov, obnova zo zálohy |
| `wsgi.py` | spustenie na serveri cez gunicorn za reverznou proxy (ProxyFix) |
| `Dockerfile`, `docker-compose.yml`, `nasadenie/Caddyfile` | nasadenie na server: kontajner s appkou a Caddy s HTTPS |
| `.github/workflows/testy.yml` | automatické testy na GitHube (GitHub Actions) |
| `schema.sql` | návrh databázy (tabuľky) |
| `templates/` | HTML šablóny (Jinja), `base.html` je spoločný rám s menu |
| `static/` | Bootstrap 5.3 (štýly a skript pre menu na mobile), `vzhlad.css` (náš vzhľad), `stopky.js`, písma v `pisma/` a fotky z Eugene v `fotky/` |
| `test_*.py` | automatické testy (pytest) |
| `spustit.command` | spustenie dvojklikom na Macu |

### Databáza

| Tabuľka | Stĺpce | Na čo je |
|---|---|---|
| `pouzivatel` | `id`, `meno`, `heslo_hash`, `rola`, `datum_registracie` | používatelia a ich roly |
| `trener_zverenec` | `id`, `trener_id`, `zverenec_id`, `potvrdene` | ktorý tréner trénuje ktorého zverenca (0 = žiadosť čaká, 1 = potvrdené) |
| `vysledok` | `id`, `zverenec_id`, `disciplina`, `cas`, `datum`, `preteky` | výsledky z pretekov, čas v sekundách |
| `analyza` | `id`, `zverenec_id`, `kod`, `nazov`, `datum`, `vysledok` | analýzy videa, výsledky ako JSON text |
| `trening` | `id`, `zverenec_id`, `zadal_id`, `datum`, `plan`, `splnene`, `zapis` | tréningy v kalendári: plán od trénera a zápis zverenca (`splnene` prázdne / 1 / 0) |
| `meranie` | `id`, `zverenec_id`, `datum`, `usek`, `cas`, `sposob` | merania stopkami (`sposob` = kamera alebo video) |

`trener_id`, `zverenec_id` sú cudzie kľúče: číslo, ktoré ukazuje na riadok v tabuľke `pouzivatel`. Zverenec má
najviac jedného trénera (`zverenec_id` je `UNIQUE`). Čas je uložený v sekundách, aby sa dal porovnať. Osobné rekordy
vypočíta jeden SQL príkaz:

```sql
SELECT disciplina, MIN(cas) AS najlepsi FROM vysledok WHERE zverenec_id = ? GROUP BY disciplina ORDER BY najlepsi
```

`GROUP BY` rozdelí výsledky podľa disciplíny a `MIN` z každej skupiny vyberie najmenší čas. Hodnoty idú do SQL
príkazov cez `?`, takže nikto nemôže cez formulár podstrčiť vlastný SQL príkaz (SQL injection).

### Kalendár a grafy krok za krokom

- **Mesiac v kalendári:** modul `calendar`, ktorý je priamo v Pythone, vráti týždne mesiaca od pondelka po nedeľu
  (`calendar.Calendar().monthdatescalendar(2026, 11)`). Šablóna z nich nakreslí tabuľku 7 stĺpcov. Rok a mesiac sú
  v adrese (`/kalendar/3?rok=2026&mesiac=12`), takže šípky sú obyčajné odkazy bez JavaScriptu.
- **Tréningy mesiaca** načíta jeden SQL príkaz s `datum BETWEEN prvý_deň AND posledný_deň` a Python ich roztriedi
  do slovníka dátum → tréningy.
- **Graf** kreslí knižnica matplotlib priamo na serveri: `Figure` → `plot(dátumy, časy)` → `savefig` do pamäte →
  stránka `/graf/<id>` vráti obrázok PNG. Na stránke zverenca je to obyčajný `<img>`. Os časov je otočená
  (rýchlejší čas hore) a popisy osí používajú tie isté funkcie ako zvyšok appky (1:52.30, 14. 6. 2026).

### Analýza videa krok za krokom

1. **Kostra.** OpenCV číta video snímku po snímke. MediaPipe Pose (model `pose_landmarker_full`, stiahne sa sám pri
   prvej analýze) na každej snímke nájde 33 bodov tela, napríklad bedrá, kolená, členky, päty a špičky.
   Snímky, ktoré sú len kópiou predošlej (záznam obrazovky alebo televízny prenos prevedený z 50 na 60 fps), appka
   vynechá a fps prepočíta. Kópia je snímka, ktorá sa od predošlej líši menej ako desatinou bežného rozdielu
   v danom videu.
2. **Oprava bodov.** MediaPipe pri zábere z boku občas zamení ľavú a pravú nohu. Appka preto sleduje nohy zo snímky
   na snímku (`oprav_zamenu_noh`: poloha odhadnutá z dvoch predošlých snímok), krátke skoky bodov odstráni kĺzavým
   mediánom (`odstran_skoky`) a kúsky jedného kontaktu tej istej nohy s medzerou pod 100 ms spojí (`spoj_kusky`).
   Na videu z boku pri 240 fps s ručne označenými dopadmi tým klesla priemerná chyba dopadu a odrazu zo 40 na 19 ms.
3. **Dopad a odraz.** Chodidlo na zemi stojí, takže voči panve ide dozadu rýchlosťou bežca. Appka vyhladí pohyb
   bodov (kĺzavý priemer) a pre každú snímku spočíta 3 čísla: rýchlosť chodidla a členka dopredu voči panve
   a rýchlosť chodidla hore, vydelené rýchlosťou bežca. Či je noha na zemi, rozhodne natrénovaný model
   (pozri nižšie). Prvá snímka na zemi je dopad, posledná je odraz. Keďže sa všetko meria voči panve, dopady
   nájde aj vtedy, keď kamera sleduje bežca.
4. **Časy.** Kontakt = počet snímok na zemi / fps. Let = čas od odrazu po dopad druhej nohy. Frekvencia =
   1 / čas od dopadu po dopad druhej nohy.
5. **Dĺžky.** Mierka obrazu sa vypočíta z výšky bežca: stehno a holeň majú spolu asi 49 % výšky človeka
   (antropometrické tabuľky Drillisa a Continiho) a pri zábere z boku sa ich dĺžka takmer nemení. Dĺžka kroku =
   vzdialenosť miest, kde stáli chodidlá pri dvoch dopadoch po sebe. Rýchlosť = dĺžka kroku / čas kroku.
6. **Uhly** pri dopade: koleno (bedro–koleno–členok, 180° = vystreté), holeň a trup ako odklon od zvislice
   (+ znamená dopredu).
7. **Hodnotenie** porovná priemery s pásmami pre beh v plnej rýchlosti (Mann; Haugen a kol. 2019;
   Weyand a kol. 2000).

Body kostry z každej analýzy sa uložia do `data/analyzy`, aby sa model dal neskôr doučiť aj na vlastných videách.
Nahraté videá sú v `data/videa`. Priečinok `data/` sa do Gitu neukladá.

### Prekážky krok za krokom

1. Dopady a odrazy nájde model kontaktu (rovnako ako pri šprinte).
2. **Prechod cez prekážku** je krok, ktorého let je oveľa dlhší ako bežný (dlhší ako 0,2 s a zároveň
   1,8-krát dlhší ako typický let na videu). Pri bežnom kroku trvá let okolo 0,12 s, nad prekážkou 0,3 až 0,4 s.
3. **Medzičas** = čas od dopadu za prekážkou po dopad za ďalšou prekážkou.
4. **Kroky medzi prekážkami** = počet dopadov po dopade za prekážkou až po odraz pred ďalšou (vrátane).
   Pri rytme 3 kroky je odrazová noha stále rovnaká, pri párnom počte sa strieda.
5. **Rýchlosť medzi prekážkami** = vzdialenosť prekážok podľa pravidiel / medzičas.
6. **Odraz a dopad:** na snímke odrazu a na snímke dopadu nájde detektor YOLO prekážky. Priečka prekážky je na
   hrane rámčeka, ktorá je ďalej v smere behu, lebo nožičky prekážky smerujú k bežcovi. Pri odraze sa berie
   najbližšia prekážka pred špičkou, pri dopade najbližšia za ňou, a len taká, ktorej spodok je vo výške nôh
   bežca (inak je to prekážka z inej dráhy). Pixely sa prepočítajú na metre rovnakou mierkou ako dĺžka kroku.
   Pre porovnanie: dvaja medailisti v 110 m prek. sa v štúdii z konferencie ISBS odrazili 2,24 a 2,32 m pred
   prekážkou a dopadli 1,65 a 1,79 m za ňou (https://ojs.ub.uni-konstanz.de/cpa/article/view/1640).

### Model kontaktu so zemou (trénovanie na dátach)

Prvá verzia appky (fáza 3) určovala dopad a odraz pravidlom „chodidlo je pomalšie ako polovica rýchlosti bežca“.
Prah 0,5 bol odhad. Teraz to rozhoduje model, ktorý sa to naučil z laboratórnych meraní:

- **Dáta:** FootNet (Rivadulla a kol., PLOS ONE 2021, licencia GNU LGPL 3.0, https://doi.org/10.15125/BATH-00965).
  80 bežcov na bežeckom páse, 33 704 krokov, 2,5 až 5 m/s, rôzne sklony a topánky. Kinematika z kamier
  150 až 200 Hz a silomer v páse. Pri každej snímke je známe, či je noha na zemi (sila nad 50 N).
- **Príznaky:** tie isté 3 čísla, aké appka počíta z kostry. Bežec stojí na páse na mieste, takže rýchlosť
  v laboratóriu = rýchlosť voči panve. Rýchlosť bežca je rýchlosť pásu.
- **Rozšírenie dát:** každý laboratórny krok je prepočítaný tak, ako keby ho natočila kamera s 25, 30, 50, 60,
  100, 120 a 240 fps, aby model fungoval pri spomalenom aj obyčajnom videe.
- **Model:** Random Forest (scikit-learn): 60 rozhodovacích stromov, každý sa pýta otázky typu „je rýchlosť
  chodidla menšia ako −0,8?“ a výsledok je väčšinové hlasovanie stromov.
- **Poctivý test:** 30 % bežcov (23) je odložených. Model ich pri učení nevidel, na nich sa meria chyba.

| fps | Metóda | Dopad: priemer / RMSE | Odraz: priemer / RMSE | Kontakt: priemer / RMSE |
|---|---|---|---|---|
| 240 | Pravidlo z fázy 3 | −12 / 15 ms | +54 / 58 ms | +66 / 70 ms |
| 240 | **Model** | **−2 / 7 ms** | **−1 / 9 ms** | **+1 / 10 ms** |
| 30 | Pravidlo z fázy 3 | −10 / 19 ms | +51 / 58 ms | +62 / 69 ms |
| 30 | **Model** | **0 / 12 ms** | **0 / 16 ms** | **0 / 19 ms** |

Pravidlo meria odraz systematicky o vyše 50 ms neskôr, lebo chodidlo po odraze ešte chvíľu ide dozadu. Model nemá
systematickú chybu a jeho typická chyba je menšia ako jedna snímka videa. Pôvodná neurónová sieť FootNet mala
5 ms pri dopade a 6 ms pri odraze, takže jednoduchý Random Forest je blízko. Všetky čísla sú v `trenovanie/vysledky.md`.

Model sa natrénuje znova príkazom (trvá asi minútu):

    python trenovanie/trenuj_kontakt.py ~/Downloads/FootNet_data

Súbory `*_dataset.npy` obsahujú pickle, ktorý by pri otvorení mohol spustiť cudzí kód. Skript ich preto číta
obmedzeným čítačom, ktorý pustí len polia NumPy.

### Detektor prekážok (trénovanie na videách)

Aby appka zmerala odraz pred prekážkou a dopad za ňou, musí na snímke nájsť samotnú prekážku. Na to je detektor
objektov **YOLO11n** (`model_prekazky.pt`). Dostane obrázok a vráti rámčeky okolo prekážok s istotou 0 až 1.

- **Dáta:** 7 videí prekážok z Wikimedia Commons (100 m prek. a 110 m prek. z Lausanne 2012, Kazane 2013,
  Montreuil 2013, 400 m prek. z Bislett Games 2024 a dva zábery štartu). Z každého videa každá 12. snímka,
  spolu 237 snímok. Názvy súborov sú v `trenovanie/kontrola_prekazok.json`, autor a licencia každého videa sú na
  jeho stránke na commons.wikimedia.org.
- **Učiteľ a žiak:** ručne označiť stovky prekážok by trvalo hodiny. Najprv ich preto označil veľký model
  **D-FINE**, ktorý sa učil na datasete Objects365 (365 druhov vecí, medzi nimi „Hurdle“ = prekážka). Je presný,
  ale veľký (31 miliónov parametrov) a pomalý, preto v appke beží malý žiak YOLO11n (2,6 milióna parametrov).
  Modely, ktorým sa prekážka len opíše slovom (YOLOE s textom „hurdle“) alebo ukáže jedným rámčekom, prekážky
  nenašli vôbec. Váhy D-FINE z Objects365 sú určené na výskum, v appke sa nepoužívajú.
- **Kontrola okom:** učiteľ sa mýli. Titulky v TV považoval za prekážku, červeno-biele prekážky z Kazane často
  vynechal a z hustých radov prekážok (8 dráh × 10 prekážok) označil len časť. Každá snímka bola skontrolovaná
  (`trenovanie/kontrola_prekazok.json`): 17 snímok s dobrými rámčekmi (pri 7 z nich sú vzdialené neoznačené rady
  zakryté sivou), 25 snímok bez prekážky (štartové bloky, oslavy, titulky v TV). Ostatné snímky sú vyradené.
- **Druhá verzia:** k snímkam z videí pribudlo 67 fotografií z Wikimedia Commons z rôznych pretekov, uhlov
  a rokov: 30 s prekážkami a 37 bez prekážky (`trenovanie/oznac_fotky.py`). Rámčeky nakreslil učiteľ D-FINE
  a každú fotku som skontroloval okom (`trenovanie/kontrola_fotiek.json`). Autor a licencia každej fotky sú
  v `trenovanie/fotky_zdroje.md`.
- **Trénovanie:** YOLO11n predtrénovaný na datasete COCO (80 druhov vecí, prekážka medzi nimi nie je) sa doučil
  len na prekážky: najviac 60 epoch, obrázky 640 px (`trenovanie/trenuj_prekazky.py`).
- **Poctivý test:** celé video 110 m prek. mužov z Lausanne (46 prekážok) a 5 snímok s titulkami v TV model pri
  učení nevidel. Obe verzie sú otestované na tých istých snímkach.

| Miera | 1. verzia (32 snímok) | 2. verzia (+ 67 fotiek) | Čo znamená |
|---|---|---|---|
| Presnosť (precision) | 0,58 | 0,73 | koľko nájdených rámčekov je naozaj prekážka |
| Úplnosť (recall) | 0,62 | 0,65 | koľko prekážok model našiel |
| mAP50 | 0,63 | 0,74 | celková známka, rámček sa počíta pri prekryve aspoň 50 % |

Druhá verzia je lepšia vo všetkých mierach, najviac v presnosti, lebo fotky bez prekážky ju naučili, čo prekážka
nie je. Appka preto používa druhú verziu. Na testovacích snímkach sa vyberala aj najlepšia epocha, takže čísla sú
skôr optimistické. Podrobnosti sú v `trenovanie/vysledky_prekazky.md` a `trenovanie/vysledky_prekazky_v2.md`.

Dáta sa pripravia skriptami `trenovanie/priprav_prekazky.py` a `trenovanie/oznac_fotky.py` a model sa natrénuje
znova príkazom (na Macu s čipom M pár minút, na procesore asi pol hodiny):

    python trenovanie/trenuj_prekazky.py                                   (1. verzia)
    python trenovanie/trenuj_prekazky.py data/prekazky_v2/data.yaml prekazky_v2   (2. verzia)

### Fotobunka krok za krokom

Skutočná fotobunka je lúč svetla: keď ho bežec preruší, čas sa zastaví. Cieľová kamera na pretekoch sníma len úzky
pásik obrazu na cieľovej čiare. Naša virtuálna fotobunka robí to isté s obyčajným videom:

1. **Pásik.** Z každej snímky vezmeme zvislý pásik obrazu široký 5 bodov na mieste čiary a prevedieme ho na sivý
   (jas 0 až 255).
2. **Pozadie.** Pásik porovnáme s tým, ako vyzerá, keď cez čiaru nikto nebeží. V nahranom videe je pozadie medián
   pásikov z okolitých 2 sekúnd: bežec je na čiare len chvíľu, takže väčšinu času je tam pozadie. Pomalé zmeny
   (mraky, svetlo) sa tak započítajú do pozadia. V živých stopkách sa pozadie pomaly prispôsobuje, kým je čiara voľná.
3. **Zakrytie.** Bod sa zmenil, keď sa jeho jas líši od pozadia o viac ako 30. Zakrytie = podiel zmenených bodov
   pásika (0 až 1).
4. **Prechod.** Čas sa zastaví na prvej snímke, keď zakrytie prekročí prah. Vo videe je prah 40 % cesty od šumu
   (zakrytie bez bežca) k najväčšiemu zakrytiu, v živých stopkách si ho nastavíme (predvolene 35 % čiary). Ruka,
   ktorá ide pred telom, zakryje len malú časť čiary, preto sa čas zastaví až pri trupe, ako podľa pravidiel.
   Prechod platí, len keď sa čiara do 2 sekúnd znova uvoľní. Pohyb kamery na konci nahrávania tak fotobunku
   nespustí. Ďalší bežec sa počíta až po uvoľnení čiary.
5. **Čas** = číslo snímky / fps. Jedna snímka trvá 1 / fps (pri 30 fps 0,033 s, pri 240 fps 0,004 s), to je aj
   presnosť merania. Zopakované snímky (záznam obrazovky) sa vynechajú ako pri analýze behu.
6. **Cieľová fotografia** = stĺpce obrazu z čiary poskladané vedľa seba, čas ide zľava doprava.

Živé stopky robia to isté v JavaScripte: snímku z kamery nakreslia do zmenšeného `canvas` (šírka 320 bodov), jas
bodov prečítajú cez `getImageData` a čas snímky berú z `requestVideoFrameCallback` (kedy kamera snímku zachytila).
Štart zvukom: Web Audio API (`AnalyserNode`) každých 5 ms pozrie posledných 2048 vzoriek z mikrofónu a vypočíta,
kedy zaznel hlasný zvuk. Overenie v prehliadači Chrome s falošnou kamerou (bežec ide 200 bodov za sekundu, čiary sú
192 bodov od seba, teda 0,96 s): stopky so štartom čiarou namerali 0,97 s. Na skutočnom spomalenom videe behu
sa čas zastavil, keď bol na čiare hrudník bežca.

### Import z World Athletics krok za krokom

1. Z adresy profilu vyberieme číslo atléta (`15197600`) a stiahneme stránku
   `https://worldathletics.org/athletes/_/_-15197600` (modul `urllib` z Pythonu).
2. Stránka je postavená na frameworku Next.js, ktorý všetky jej údaje vloží do HTML ako JSON v značke
   `<script id="__NEXT_DATA__">`. Nájdeme ju regulárnym výrazom a JSON prečítame modulom `json`.
3. V údajoch atléta (`props.pageProps.competitor`) sú osobné rekordy (`personalBests`) a výsledky z posledného
   roka (`resultsByYear`). Výsledky roka berieme prvé, lebo majú aj názov pretekov.
4. Disciplínu prevedieme na názov v appke („400 Metres“ → „400 m“, „110 Metres Hurdles“ → „110 m prek.“,
   halová „Short Track“ → tá istá disciplína s poznámkou „(hala)“), výkon na sekundy („1:56.14“ → 116.14,
   „10.13=“ → 10.13) a dátum „11 JUL 2026“ na „2026-07-11“.
5. Ten istý výsledok (osobný rekord je často aj výsledok roka) je v zozname len raz.
6. Uloží sa len to, čo používateľ zaškrtne, a rovnakou kontrolou ako pri ručnom zadaní.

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
a nové tabuľky sa do nej doplnia pri ďalšom spustení. Prvá inštalácia knižníc trvá dlhšie (MediaPipe, OpenCV
a PyTorch pre model YOLO majú spolu niekoľko stoviek MB).

## 4. Nasadenie

### Na serveri s HTTPS

Na serveri bežia dva programy v kontajneroch Docker (`docker-compose.yml`):

- **app**: AthleteCoach v serveri **gunicorn** (`wsgi.py`), nie vo vývojovom serveri Flasku. Obraz postaví
  `Dockerfile`: Python 3.13, knižnice z `requirements.txt` a PyTorch len pre procesor.
- **caddy**: reverzná proxy. Prijíma požiadavky z internetu na portoch 80 a 443, sama si vybaví certifikát
  Let's Encrypt pre doménu a požiadavky pošle appke. Prehliadač tak komunikuje cez **HTTPS** (šifrovane), čo
  potrebuje aj kamera pre stopky na mobile. Nastavenie je v `nasadenie/Caddyfile`.

Postup (server s Linuxom a Dockerom, doména nasmerovaná na jeho IP adresu):

    git clone https://github.com/SPSE-Zochova-2627-4c/zigo_atletcoach.git
    cd zigo_atletcoach
    cp .env.priklad .env              # doplň DOMENA a SECRET_KEY
    docker compose up -d --build      # appka beží na https://DOMENA

- `SECRET_KEY` je náhodný kľúč, ktorým sa podpisuje cookie s prihlásením. Bez neho sa server nespustí, lebo
  predvolený kľúč je verejne na GitHube a dalo by sa s ním sfalšovať prihlásenie.
- Databáza a nahraté súbory sú v priečinku `data/` na serveri (v kontajneri `/app/data`, premenné `ATLETCOACH_DB`
  a `ATLETCOACH_DATA`), takže prežijú novú verziu appky. Nová verzia: `git pull` a `docker compose up -d --build`.
- `wsgi.py` pridá `ProxyFix`: appka za proxy vidí, že pôvodná požiadavka prišla cez https. Cookie s prihlásením sa
  vtedy posiela len cez šifrované spojenie (`HTTPS=1` v `Dockerfile`).
- Analýza videa beží na procesore a pri spomalenom videe trvá desiatky sekúnd. Server by mal mať aspoň 2 jadrá
  a 4 GB RAM (MediaPipe, OpenCV a PyTorch).

### Zálohy

`zalohuj.py` vytvorí zip s databázou a priečinkom `data/` (videá, obrázky dopadov, body kostry) a nechá
posledných 14 záloh. Databázu kopíruje cez zálohovanie priamo v SQLite, takže kópia je správna, aj keď appka
práve zapisuje.

    python zalohuj.py                  # celá záloha do zalohy/atletcoach_DÁTUM_ČAS.zip
    python zalohuj.py --bez-videi      # bez videí (menší súbor)
    python zalohuj.py --obnov zalohy/atletcoach_2026-12-04_030000.zip

Obnova najprv zálohuje súčasný stav do `zalohy/pred_obnovou`. Na serveri zálohu každú noc o 3:00 spustí cron
(`crontab -e`):

    0 3 * * * cd /cesta/k/zigo_atletcoach && docker compose exec -T app python zalohuj.py

Zálohy treba občas skopírovať aj mimo servera (ak by sa pokazil disk servera). Administrátor si navyše môže
stiahnuť kópiu databázy na stránke Používatelia (tlačidlo Stiahnuť zálohu databázy).

### Automatické testy na GitHube

Pri každom pushe spustí GitHub Actions všetky testy na čistom počítači s Linuxom (`.github/workflows/testy.yml`).
Výsledok je v záložke Actions na GitHube a v odznaku Testy na začiatku tohto README (zelený = testy prešli).

### Rýchla skúška na mobile cez HTTPS (bez servera)

Kamera v prehliadači mobilu potrebuje HTTPS. Na skúšku sa dá appka na Macu dočasne sprístupniť cez bezplatný
tunel Cloudflare (adresa `https://…trycloudflare.com` platí, kým beží príkaz; netreba účet):

    brew install cloudflared                                     # raz
    export SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_hex(32))")
    python -m gunicorn --bind 127.0.0.1:5001 wsgi:app            # appka bez ladiaceho režimu
    cloudflared tunnel --url http://127.0.0.1:5001               # v druhom okne terminálu, vypíše adresu

Kým tunel beží, appka je dostupná z internetu, preto ho po skúške zastav (Ctrl+C).

## 5. Bezpečnosť a známe obmedzenia

- Heslá sú uložené len ako hash, hodnoty idú do SQL cez `?` a každá stránka kontroluje rolu na serveri.
- Tréner vidí výsledky zverenca až po jeho súhlase. Zverenec nevidí výsledky iných zverencov.
- Heslo si každý zmení v Profile (treba zadať aj súčasné heslo).
- Po 5 zlých heslách za 10 minút sa na dané meno 10 minút nedá prihlásiť, aby sa heslo nedalo uhádnuť skúšaním.
  Pokusy si appka pamätá v pamäti, po reštarte sa vymažú.
- **CSRF** (stránka útočníka odošle formulár do našej appky v mene prihláseného používateľa): cookie s prihlásením
  má nastavené `SameSite=Lax`, takže ju prehliadač s formulárom z cudzej stránky nepošle. Všetky zmeny idú cez
  POST, aj odhlásenie. Ochrana tokenom vo formulároch (napríklad Flask-WTF) by bola ďalší krok.
- Na serveri sa bez vlastného tajného kľúča `SECRET_KEY` appka nespustí a cookie ide len cez HTTPS.
- Obrázky dopadov sa posielajú len cez stránku, ktorá kontroluje prístup, nie ako verejné súbory.
- Analýza beží priamo počas odoslania formulára, takže stránka sa načítava, kým analýza neskončí (pri spomalenom
  videe desiatky sekúnd).
- Dopady a odrazy appka nájde aj pri kamere, ktorá sleduje bežca. Dĺžka kroku a rýchlosť v metroch však
  potrebujú kameru na statíve.
- Model sa učil na behu po páse rýchlosťou 2,5 až 5 m/s. Šprint (8 až 10 m/s) v dátach nie je, preto ho treba
  overiť na vlastných videách s ručne označenými dopadmi.
- Pri 25 až 30 fps trvá jedna snímka 33 až 40 ms, preto je dĺžka kontaktu len orientačná.
- Ak je v zábere viac bežcov, MediaPipe vyberie toho najviditeľnejšieho. Výber a sledovanie toho istého bežca je
  v kóde pripravené (`vyber_bezca`), vo formulári zatiaľ nie: pri hľadaní viacerých postáv MediaPipe nesleduje
  bežca plynulo a chyba dopadu a odrazu stúpne z 19 na 47 ms.
- Kamera v prehliadači funguje len na zabezpečenej stránke (https://) alebo na tom istom počítači (localhost),
  na mobile teda po nasadení s HTTPS alebo cez tunel (kapitola 4). Živé stopky merajú s presnosťou asi ± jedna snímka kamery
  (pri 30 fps ± 0,03 s). Pri štarte tlačidlom alebo zvukom sa pridá oneskorenie kamery a mikrofónu, najpresnejší je
  štart čiarou.
- Import z World Athletics číta údaje vložené v stránke profilu. Keď World Athletics stránku zmení alebo appke
  stiahnutie zakáže, import ohlási chybu a výsledky sa dajú nahrať zo stránky uloženej v prehliadači.
- Na úzkom displeji mobilu sa kalendár posúva do strany. Pod ním je preto zoznam tréningov mesiaca.
- Detektor prekážok sa učil na záberoch z TV, kde kamera snímala prekážky spredu alebo šikmo. Z boku, ako točí
  appka, vyzerá prekážka inak (priečka smeruje do kamery). Treba ho preto overiť na vlastných videách
  a doučiť na snímkach z nich. Ak prekážku nenájde, v tabuľke je pri odraze a dopade pomlčka.

## 6. Testy

    pytest

V súboroch `test_app.py`, `test_kroky.py`, `test_prekazky.py`, `test_stopky.py`, `test_world_athletics.py`
a `test_zalohy.py` je 69 testov:

- **Fáza 1:** domovská stránka, prvý používateľ je administrátor, zverenec a tréner nevidia stránky pre iné roly,
  neprihláseného presmeruje na prihlásenie, zlé heslo, heslo sa neukladá priamo a nikto sa nezaregistruje ako
  administrátor.
- **Fáza 2:** prevod časov a dátumov, tréner vidí zverenca až po potvrdení, zverenec môže trénera odmietnuť,
  zverenec nevidí iného zverenca, administrátor vidí všetkých, osobný rekord je najlepší čas, zlý čas sa neuloží,
  úprava a zmazanie výsledku a cudzí výsledok sa nedá zmazať.
- **Fáza 3:** na umelom behu (známy kontakt 100 ms, let 120 ms, krok 220 ms) appka nájde dopady, nohy sa striedajú,
  sedí kontakt, let, frekvencia a dĺžka kroku; uhol, hodnotenie techniky, nahratie videa (skutočná analýza je
  v teste nahradená falošnou) a odmietnutie súboru, ktorý nie je video.
- **Fáza 4:** model spozná zem a vzduch, na 104 skutočných krokoch bežcov, ktorých pri učení nevidel, má typickú
  chybu dopadu aj odrazu pod 15 ms (240 fps) a pod 30 ms (30 fps), pohyb kamery výsledok nezmení; na umelom
  prekážkovom behu nájde prechody, medzičas 1,10 s, rytmus 3 kroky a rovnakú odrazovú nohu, pri rytme 4 striedavú
  nohu a pri šprinte žiadnu prekážku; odraz a dopad sa merajú od správnej prekážky (nie z inej dráhy, nie od
  prekážky, ktorú už preskočil, aj pri behu doľava) a detektor nájde aspoň 3 z 5 ručne označených prekážok na
  snímke z videa, ktoré pri učení nevidel.
- **Fáza 5:** tréner naplánuje tréning a zverenec ho splní (v kalendári je „Splnené 1 z 1“ a tréner vidí zápis),
  zverenec si zapíše vlastný tréning, cudzí kalendár a tréning sú zakázané, zverenec nezmaže plán trénera, zlý
  dátum sa neuloží; graf je obrázok PNG (aj pri dvoch takmer rovnakých časoch z jedného dňa), pri disciplíne
  bez výsledkov vráti 404 a cudzí graf 403.
- **Presnejšie kroky (3. 12.):** zámena ľavej a pravej nohy sa opraví (aj na dlhšom úseku), krátky skok bodu
  ani rozpadnutý kontakt nepokazia kroky, zopakované snímky sa vynechajú a appka sleduje stále toho istého bežca,
  aj keď MediaPipe vráti postavy v inom poradí.
- **Fáza 6:** na vyrobenom videe (bežec s rukou vpredu) fotobunka zastaví čas trupom, nie rukou, nájde dvoch bežcov
  aj rozdiel medzi nimi, odmeria letmý úsek medzi dvoma čiarami aj pri spomalenom videe so zadaným fps a pohyb kamery
  na konci videa ju nespustí; meranie sa uloží a ukáže u zverenca, cudzie meranie sa neuloží ani nezmaže, zlý čas
  sa neuloží, stopky z nahraného videa ukážu čas, rýchlosť aj cieľovú fotografiu a video zmažú; import z World
  Athletics prečíta číslo atléta z adresy, časy a dátumy, na vzorke aj na skutočnom profile nájde osobné rekordy
  a výsledky roka, vynechá štafety, nelegálny vietor, DNF a medzičasy, náhľad nič neukladá, ten istý výsledok
  sa nepridá dvakrát, cudzí zverenec je zakázaný a pri zmenenej stránke appka ohlási chybu.
- **Fáza 7:** zmena hesla (zlé súčasné heslo, krátke nové heslo, po zmene funguje len nové), po 5 zlých heslách sa
  prihlásenie zablokuje, cookie má `SameSite=Lax`, odhlásenie len cez POST, administrátor stiahne platnú kópiu
  databázy a iný používateľ nie, server sa bez `SECRET_KEY` nespustí a za proxy používa ProxyFix; záloha obsahuje
  databázu aj súbory (aj bez videí), obnova vráti zmazaných používateľov aj videá, ostane 14 najnovších záloh
  a kópia databázy prejde kontrolou SQLite.

Každý test má vlastnú prázdnu databázu.

## 7. Technické parametre

| Oblasť | Technológia |
|---|---|
| Jazyk a server | Python 3.13, Flask 3.1, šablóny Jinja |
| Databáza | SQLite cez modul `sqlite3`, ktorý je priamo v Pythone |
| Vzhľad | Bootstrap 5.3 v tmavom režime (`data-bs-theme="dark"`) a vlastný `static/vzhlad.css` inšpirovaný stránkou rainmaker.com: tmavá zeleno-čierna plocha, neónová limetková farba na tlačidlá, nadpisy Instrument Serif a text Inter Tight (licencia SIL OFL), oblé tlačidlá, fotky s ozdobami v rohoch; všetko uložené v `static/` (funguje aj bez internetu) |
| Počítačové videnie | MediaPipe 1.2.3 (Pose Landmarker, 33 bodov kostry), OpenCV (čítanie videa, kreslenie kostry) |
| Strojové učenie | scikit-learn 1.9 (Random Forest), dáta FootNet (80 bežcov, silomer) |
| Detekcia prekážok | Ultralytics 8.4 (YOLO11n), pri príprave dát učiteľ D-FINE (Objects365) |
| Grafy a kalendár | matplotlib 3.11 (obrázok PNG kreslený na serveri), modul `calendar` z Pythonu |
| JavaScript v prehliadači | živé stopky: kamera a mikrofón (`getUserMedia`), `canvas`, `requestVideoFrameCallback`, Web Audio API |
| Import z World Athletics | `urllib` a `json` z Pythonu, údaje z HTML stránky profilu (Next.js `__NEXT_DATA__`) |
| Testy | pytest, GitHub Actions (pri každom pushe) |
| Nasadenie | gunicorn, Docker a Docker Compose, Caddy (HTTPS s certifikátom Let's Encrypt) |
| Nástroje | Git a GitHub, VS Code |
