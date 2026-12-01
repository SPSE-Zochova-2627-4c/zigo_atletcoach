<!--
Dokumentácia maturitnej práce – celý text je v tomto jednom súbore.
Ako sa píše:
- # Nadpis = kapitola (číslo doplní Word), ## Nadpis = podkapitola, ### Nadpis = 3. úroveň (viac nie)
- # TEORETICKÁ ČASŤ alebo # PRAKTICKÁ ČASŤ (veľkými písmenami) = označenie časti, začne na novej strane
- # Úvod a # Záver sa nečíslujú
- odsek = jeden riadok textu, medzi odsekmi je prázdny riadok
- zoznam: 1. položka (číslovaný) alebo - položka (odrážky)
- citácia: [@kľúč] – kľúč je v časti ZDROJE na konci súboru, čísla [1], [2]… sa doplnia samy
- obrázok: ![Popis obrázka](obrazky/subor.png) – „Obrázok 1 – …“ a zoznam obrázkov sa doplnia samé
- píšeme v autorskom pluráli (navrhli sme, použili sme); náhľad: Cmd+Shift+V
- Word v školskej šablóne vyrobí: python3 nastroje/zostav.py (len 5 strán textu: --len-text)
- s Claude nepíšeme naraz: ulož (Cmd+S) a napíš mu
Tento komentár sa do Wordu nedostane.
-->

# ÚDAJE

- Názov: AtletCoach – webová aplikácia pre trénera a jeho bežcov
- Meno: Tomáš Žigo
- Trieda: IV.C
- Vedúci práce: 
- Školský rok: 2026/2027
- Elektronická príloha: Zdrojový kód aplikácie AtletCoach – repozitár https://github.com/SPSE-Zochova-2627-4c/zigo_atletcoach

# Úvod

Tréner atletiky dnes sleduje svojich zverencov na viacerých miestach naraz. Výsledky z pretekov si zapisuje do zošita alebo tabuľky, tréningový plán posiela v správe a techniku behu posudzuje voľným okom alebo z videa nahratého na mobil. Pri šprinte pritom rozhodujú detaily, ktoré voľným okom nevidno, napríklad to, ako dlho je chodidlo v kontakte so zemou. Presné meranie takýchto časov si doteraz vyžadovalo špeciálne vybavenie alebo zdĺhavú ručnú prácu s videom.

V tejto práci sme navrhli a naprogramovali webovú aplikáciu AtletCoach, ktorá tieto činnosti spája na jednom mieste. Tréner v nej spravuje svojich zverencov, ich výsledky z pretekov a osobné rekordy, v kalendári plánuje tréningy a vývoj výkonnosti sleduje v grafoch. Zverenec si zapisuje, ako tréningy splnil, a vidí len svoje údaje.

Jadrom aplikácie je analýza behu z videa. Softvér na každej snímke rozpozná postavu bežca, sleduje pohyb chodidiel voči zemi a vyhodnotí parametre techniky, napríklad čas kontaktu so zemou, frekvenciu a dĺžku kroku alebo uhly v kolene a trupe. Pri behu cez prekážky odmeria medzičasy a počet krokov medzi prekážkami. Autor práce je aktívny atlét – šprintér a s potrebou takéhoto nástroja sa stretáva na vlastných tréningoch.

Aplikáciu vyvíjame po fázach podľa úloh (issues) v repozitári projektu na GitHube (elektronická príloha č. 1). Uprednostnili sme voľne dostupné nástroje, ktorým rozumieme, a kde jednoduché pravidlá nestačili, natrénovali sme vlastné modely strojového učenia. V teoretickej časti dokumentácie opisujeme súčasný stav riešenej problematiky (kapitola 1), ciele práce (kapitola 2) a použité technológie (kapitola 3). V praktickej časti opíšeme návrh databázy a stránok, analýzu videa, trénovanie modelov a testovanie aplikácie.

# TEORETICKÁ ČASŤ

# Riešená problematika v súčasnosti

Výkon v šprinte závisí od toho, ako dlho a s akou silou bežec pôsobí chodidlom na zem. Pri maximálnej rýchlosti trvá kontakt so zemou u elitných šprintérov a šprintérok priemerne 0,08 až 0,10 s, a preto sa pohyb bežcov vo výskume sníma kamerou s frekvenciou 300 snímok za sekundu [@murphy]. Tréner na bežnom tréningu takéto vybavenie nemá. Na rozbor techniky z videa sa často používa bezplatný program Kinovea, v ktorom sa dá video spomaliť a merať v obraze uhly a vzdialenosti [@kinovea]. Body však označuje používateľ sám, takže rozbor desiatok krokov trvá dlho. Časy kontaktu a letu presne merajú optické systémy, napríklad OptoJump Next. Tvoria ho dve lišty so svetelnými diódami, ktoré merajú s presnosťou na tisícinu sekundy [@optojump], no len na úseku dráhy medzi lištami.

Tréningy sa dajú plánovať napríklad v platforme TrainingPeaks, určenej najmä pre vytrvalostné športy [@trainingpeaks], a výsledky atlétov zverejňuje World Athletics [@wa]. Tieto služby však nie sú prepojené s rozborom techniky.

Situáciu mení umelá inteligencia. Model BlazePose nájde na obrázku 33 bodov ľudského tela a na mobilnom telefóne spracuje viac ako 30 snímok za sekundu [@blazepose]. Knižnica MediaPipe ho ponúka ako hotovú úlohu Pose Landmarker [@mediapipe]. Algoritmus FootNet zase ukázal, že pri behu na bežeckom páse sa dopad a odraz nohy dajú určiť len z pohybu dolnej končatiny s typickou chybou 5 až 6 ms [@footnet]. Nenašli sme však nástroj v slovenčine, ktorý by spájal evidenciu zverencov, plán tréningov a automatický rozbor behu z videa nahratého mobilom.

# Cieľ práce

Cieľom práce je navrhnúť, naprogramovať a nasadiť webovú aplikáciu na vyhodnocovanie a sledovanie výkonov atlétov, špeciálne bežcov. Čiastkové ciele zo zadania sú:

1. štyri úrovne prístupu (neprihlásený používateľ, zverenec, tréner, administrátor), pričom zverenec vidí len svoje údaje,
2. správa zverencov, ich výsledkov a osobných rekordov vrátane načítania zo stránky World Athletics,
3. kalendár tréningov s ich plnením a grafy vývoja výkonnosti,
4. analýza behu z videa: postava bežca, pohyb chodidiel voči zemi a parametre techniky,
5. medzičasy a počet krokov medzi prekážkami pri behu cez prekážky,
6. stopky s kamerou a virtuálnou fotobunkou, ktorá zastaví čas, keď bežec pretne čiaru v obraze.

Vlastnými cieľmi sú jednoduchý kód, ktorého každú časť vieme vysvetliť, presnosť analýzy overená na údajoch so známym správnym výsledkom a aplikácia, ktorá funguje na bežnom notebooku bez platených služieb a ktorú overujú automatické testy.

# Použité technológie

Pri výbere technológií sme dbali na to, aby boli bezplatné, rozšírené a dobre zdokumentované a aby sme ich použitie vedeli vysvetliť.

## Python, Flask, Jinja a Bootstrap

Celá aplikácia je napísaná v jazyku Python [@python], ktorý používame pri webových stránkach aj pri analýze videa. Webovú časť zabezpečuje Flask, ľahký webový framework, ktorý na šablóny používa knižnicu Jinja a na spracovanie požiadaviek knižnicu Werkzeug [@flask]. Každá stránka je funkcia s adresou v dekorátore @app.route, ktorá overí prístup používateľa, načíta údaje z databázy a vráti stránku zo šablóny – súboru HTML, do ktorého Jinja doplní premenné, cykly a podmienky. Heslá ukladáme len ako hash. Flask sme zvolili namiesto rozsiahlejšieho frameworku Django, pretože nič neskrýva a každému riadku kódu rozumieme.

Vzhľad stránok zabezpečuje Bootstrap [@bootstrap], súbor hotových štýlov a komponentov. Jeho mriežka prispôsobí rozloženie šírke displeja, takže tréner môže aplikáciu používať aj na mobile priamo na štadióne. Bootstrap 5.3 máme uložený v projekte, takže vzhľad nezávisí od internetu. JavaScript používame len na rozbalenie menu a na potvrdenie pred zmazaním údajov.

## Databáza SQLite

Údaje ukladáme do databázy SQLite, ktorá nepotrebuje samostatný server ani nastavovanie a celú databázu ukladá do jedného súboru [@sqlite]. Python s ňou pracuje cez vstavaný modul sqlite3. Tabuľky sú opísané v súbore schema.sql. Hodnoty z formulárov posielame do príkazov SQL vždy ako parametre, čím aplikáciu chránime pred útokom SQL injection.

## Počítačové videnie: OpenCV a MediaPipe

Otvorenou knižnicou počítačového videnia OpenCV [@opencv] čítame video snímku po snímke, kreslíme do snímok kostru bežca a ukladáme obrázky dopadov. Postavu bežca nájde knižnica MediaPipe od spoločnosti Google, ktorej úloha Pose Landmarker určí na každej snímke polohu 33 bodov tela [@mediapipe]. Z pohybu bedier, kolien, členkov, piat a špičiek počítame rýchlosť chodidla, dĺžku a frekvenciu krokov aj uhly v kolene a trupe.

## Strojové učenie: scikit-learn a náhodný les

Jednoduché pravidlo, ktoré sme použili najprv, určovalo odraz nohy systematicky neskoro. Preto sme v knižnici scikit-learn [@sklearn] natrénovali náhodný les (Random Forest), teda skupinu rozhodovacích stromov, ktoré o výsledku hlasujú [@breiman]. Model sa učil na voľne dostupných dátach FootNet [@footnet], v ktorých silomer v bežeckom páse pri každej snímke určil, či je noha na zemi. Na rozdiel od neurónovej siete je rýchly aj na bežnom procesore a jeho rozhodovanie sa dá vysvetliť, lebo každý strom kladie jednoduché otázky typu „Je rýchlosť chodidla menšia ako určitá hodnota?“

## Detekcia prekážok: Ultralytics YOLO11

Na meranie odrazu pred prekážkou a dopadu za ňou musí aplikácia nájsť prekážku na snímke. Používame detektor objektov YOLO11 od spoločnosti Ultralytics [@yolo11]. Jeho najmenšia verzia YOLO11n má len 2,6 milióna parametrov [@ultralytics], takže beží rýchlo aj na notebooku. Doučili sme ho na jedinú triedu, prekážku. Snímky z voľne dostupných videí najprv označil väčší model D-FINE [@dfine] naučený na datasete Objects365, ktorý obsahuje aj triedu prekážka [@objects365], a jeho označenia sme skontrolovali.

## Ďalšie nástroje: matplotlib, pytest a Git

Grafy vývoja výkonnosti kreslí knižnica matplotlib [@matplotlib] priamo na serveri a stránka ich dostane ako obrázky PNG. Správnosť aplikácie overuje 37 automatických testov v nástroji pytest [@pytest]. Testy napríklad overujú, že zverenec nevidí údaje iných zverencov alebo že model nájde dopady a odrazy aj na krokoch bežcov, ktorých pri učení nevidel. Zmeny v kóde ukladáme v systéme na správu verzií Git [@git] do repozitára na GitHube, kde sú aj úlohy (issues), podľa ktorých projekt vzniká po fázach. Kód píšeme v editore Visual Studio Code.

## Ako spolu technológie súvisia

Architektúru aplikácie zobrazuje obrázok 1. Prehliadač posiela požiadavky aplikácii vo Flasku, ktorá overí používateľa, pracuje s databázou SQLite a stránku vytvorí zo šablóny Jinja so štýlmi Bootstrap. Nahraté video Flask odovzdá analýze: OpenCV ho rozloží na snímky, MediaPipe nájde body tela, náhodný les určí dopady a odrazy a YOLO11n nájde prekážky. Výsledok sa uloží do databázy ako text vo formáte JSON.

![Architektúra aplikácie AtletCoach](obrazky/architektura.png)

# SKRATKY

- HTML – Hypertextový značkovací jazyk (HyperText Markup Language)
- JSON – Textový formát na zápis údajov (JavaScript Object Notation)
- PNG – Formát obrázkov (Portable Network Graphics)
- SQL – Jazyk na prácu s databázou (Structured Query Language)
- YOLO – Rodina modelov na detekciu objektov (You Only Look Once)

# ZDROJE

Každý zdroj je jeden riadok `- [@kľúč] text podľa ISO 690`, kurzíva je medzi hviezdičkami.
Do Wordu idú len citované zdroje, v poradí prvej citácie.

- [@murphy] MURPHY, Amber, Kenneth P. CLARK, Nicholas MURRAY et al. Relationship between anthropometric and kinematic measures to practice velocity in elite American 100 m sprinters. *Journal of Clinical and Translational Research*. 2021, roč. 7, č. 5. Dostupné na: https://doi.org/10.18053/jctres.07.202105.006
- [@kinovea] KINOVEA. *Kinovea – A microscope for your videos* [online]. [cit. 2026-11-26]. Dostupné na: https://www.kinovea.org/
- [@optojump] RĪGA STRADIŅŠ UNIVERSITY. *OptoJump Next Optical Measurement System* [online]. [cit. 2026-11-26]. Dostupné na: https://science.rsu.lv/en/equipments/optojump-next-optical-measurement-system/
- [@trainingpeaks] TRAININGPEAKS. *TrainingPeaks Coach Edition* [online]. [cit. 2026-11-26]. Dostupné na: https://www.trainingpeaks.com/blog/trainingpeaks-guide-for-coaches/
- [@wa] WORLD ATHLETICS. *Athletes* [online]. [cit. 2026-11-26]. Dostupné na: https://worldathletics.org/athletes
- [@blazepose] BAZAREVSKY, Valentin, Ivan GRISHCHENKO, Karthik RAVEENDRAN et al. *BlazePose: On-device Real-time Body Pose tracking* [online]. arXiv:2006.10204. 2020 [cit. 2026-11-26]. Dostupné na: https://arxiv.org/abs/2006.10204
- [@mediapipe] GOOGLE. *Pose landmark detection guide* [online]. Google AI Edge, MediaPipe Solutions. [cit. 2026-11-26]. Dostupné na: https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker
- [@footnet] RIVADULLA, Adrian, Xi CHEN, Gillian WEIR et al. Development and validation of FootNet; a new kinematic algorithm to improve foot-strike and toe-off detection in treadmill running. *PLOS ONE*. 2021, roč. 16, č. 8, e0248608. Dostupné na: https://doi.org/10.1371/journal.pone.0248608
- [@python] PYTHON SOFTWARE FOUNDATION. *Python* [online]. [cit. 2026-11-26]. Dostupné na: https://www.python.org/
- [@flask] PALLETS. *Welcome to Flask – Flask Documentation* [online]. [cit. 2026-11-26]. Dostupné na: https://flask.palletsprojects.com/
- [@bootstrap] BOOTSTRAP. *Get started with Bootstrap* [online]. Bootstrap v5.3. [cit. 2026-11-26]. Dostupné na: https://getbootstrap.com/docs/5.3/getting-started/introduction/
- [@sqlite] SQLITE. *About SQLite* [online]. [cit. 2026-11-26]. Dostupné na: https://www.sqlite.org/about.html
- [@opencv] OPENCV. *About* [online]. [cit. 2026-11-26]. Dostupné na: https://opencv.org/about/
- [@sklearn] PEDREGOSA, Fabian, Gaël VAROQUAUX, Alexandre GRAMFORT et al. Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*. 2011, roč. 12, č. 85, s. 2825–2830. Dostupné na: https://jmlr.org/papers/v12/pedregosa11a.html
- [@breiman] BREIMAN, Leo. Random Forests. *Machine Learning*. 2001, roč. 45, č. 1, s. 5–32. Dostupné na: https://doi.org/10.1023/A:1010933404324
- [@yolo11] JOCHER, Glenn a Jing QIU. *Ultralytics YOLO11* [softvér]. Verzia 11.0.0. 2024 [cit. 2026-11-26]. Dostupné na: https://docs.ultralytics.com/models/yolo11/
- [@ultralytics] ULTRALYTICS. *All you need to know about Ultralytics YOLO11 and its applications* [online]. [cit. 2026-11-26]. Dostupné na: https://www.ultralytics.com/blog/all-you-need-to-know-about-ultralytics-yolo11-and-its-applications
- [@dfine] PENG, Yansong, Hebei LI, Peixi WU et al. *D-FINE: Redefine Regression Task in DETRs as Fine-grained Distribution Refinement* [online]. arXiv:2410.13842. 2024 [cit. 2026-11-26]. Dostupné na: https://arxiv.org/abs/2410.13842
- [@objects365] SHAO, Shuai, Zeming LI, Tianyuan ZHANG et al. Objects365: A Large-Scale, High-Quality Dataset for Object Detection. In: *Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV)*. 2019.
- [@matplotlib] HUNTER, John D. Matplotlib: A 2D Graphics Environment. *Computing in Science & Engineering*. 2007, roč. 9, č. 3, s. 90–95. Dostupné na: https://doi.org/10.1109/MCSE.2007.55
- [@pytest] PYTEST. *pytest documentation* [online]. [cit. 2026-11-26]. Dostupné na: https://docs.pytest.org/
- [@git] GIT. *Git* [online]. [cit. 2026-11-26]. Dostupné na: https://git-scm.com/
