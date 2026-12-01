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
