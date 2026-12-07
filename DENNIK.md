# Denník projektu AthleteCoach

## 13. 11. 2026 – Fáza 0: štart
- Čo som robil: založil som nový projekt od nuly; stará verzia ostala vo vetve `stara-verzia`.
  Vznikli súbory `.gitignore`, `requirements.txt`, `app.py`, `README.md` a tento denník.
  Appka ukáže prvú stránku na http://127.0.0.1:5001.
- Čo som sa naučil:
- Čo nefungovalo a ako som to vyriešil:

## 13. 11. 2026 – Fáza 1: prihlásenie a 4 úrovne prístupu
- Čo som robil: databáza SQLite s tabuľkou `pouzivatel` (`schema.sql`), registrácia, prihlásenie a odhlásenie,
  roly zverenec, tréner a administrátor, menu podľa roly, stránka Používatelia pre administrátora,
  Bootstrap a prvých 8 testov (issues #8 a #9).
- Čo som sa naučil:
- Čo nefungovalo a ako som to vyriešil:

## 18. 11. 2026 – Fáza 2: zverenci, výsledky a osobné rekordy
- Čo som robil: tabuľky `trener_zverenec` a `vysledok`, tréner pošle zverencovi žiadosť a ten ju prijme alebo odmietne,
  výsledky z pretekov (pridať, upraviť, zmazať), osobné rekordy cez `GROUP BY` a `MIN`, prevod času v `casy.py`,
  dátumy po slovensky a 9 nových testov (issues #13 a #3).
- Čo som sa naučil:
- Čo nefungovalo a ako som to vyriešil:

## 18. 11. 2026 – Fáza 3: analýza videa
- Čo som robil: nahratie videa, kostra bežca z MediaPipe (`kostra.py`), dopady a odrazy podľa rýchlosti chodidla
  voči panve, kontakt, let, frekvencia, dĺžka kroku, rýchlosť a uhly (`kroky.py`), hodnotenie podľa pásiem
  z literatúry (`technika.py`), obrázky dopadov s kostrou a 6 nových testov na umelom behu (issue #10).
  Našli sme laboratórne dáta FootNet (silomer) na trénovanie modelu vo fáze 4.
- Čo som sa naučil:
- Čo nefungovalo a ako som to vyriešil:

## 18. 11. 2026 – Fáza 4, časť 1: model kontaktu so zemou
- Čo som robil: stiahli sme laboratórne dáta FootNet (80 bežcov, silomer), natrénovali Random Forest, ktorý podľa
  3 čísel z kostry spozná, či je noha na zemi. Na 23 bežcoch, ktorých model nevidel, sa mýli o 6 až 10 ms,
  pravidlo z fázy 3 meralo odraz o 50 ms neskôr. Model funguje od 25 do 240 fps aj pri kamere, ktorá sa hýbe.
- Čo som sa naučil:
- Čo nefungovalo a ako som to vyriešil:

## 18. 11. 2026 – Fáza 4, časť 2: prekážky – medzičasy a kroky
- Čo som robil: vo formulári sa vyberie prekážková disciplína, appka nájde prechody cez prekážky podľa dlhého letu
  a ukáže odrazovú nohu, let nad prekážkou, prekážkový krok, medzičasy dopad → dopad, počet krokov medzi
  prekážkami a rýchlosť (`prekazky.py`). Testy na umelom prekážkovom behu.
- Čo som sa naučil:
- Čo nefungovalo a ako som to vyriešil:

## 18. 11. 2026 – Fáza 4, časť 3: detektor prekážok (YOLO) trénovaný na videách
- Čo som robil: zo 7 videí prekážok z Wikimedia Commons sme vybrali 237 snímok. Prekážky na nich označil veľký
  model D-FINE (Objects365 má triedu „Hurdle“), označenia sme skontrolovali okom a na dobrých snímkach doučili malý
  model YOLO11n. Appka ním na snímke odrazu a dopadu nájde prekážku a zmeria odraz pred prekážkou a dopad za ňou.
- Čo som sa naučil:
- Čo nefungovalo a ako som to vyriešil: model YOLOE, ktorému sa prekážka len opíše slovom „hurdle“ alebo ukáže
  rámčekom, prekážky nenašiel. Učiteľ D-FINE považoval titulky v TV za prekážku a husté rady prekážok označil len
  čiastočne, preto sme také snímky vyradili alebo vzdialené rady zakryli.

## 20. 11. 2026 – Fáza 5: kalendár tréningov a grafy výkonnosti (#15, #16)
- Čo som robil: tabuľka `trening` (plán od trénera, zápis a splnenie od zverenca), kalendár po mesiacoch s farbami
  (naplánovaný / splnený / nesplnený) a počtom splnených tréningov, stránka jedného tréningu, zverenec si môže
  zapísať aj vlastný tréning. Graf časov v každej disciplíne kreslí matplotlib ako obrázok PNG. 37 testov.
- Čo som sa naučil:
- Čo nefungovalo a ako som to vyriešil:

## 3. 12. 2026 – Presnejšie kroky: zámena nôh a rozpadnuté kontakty
- Čo som robil: na videu behu z boku (240 fps) sme snímku po snímke okom označili dopady a odrazy a porovnali ich
  s appkou. MediaPipe pri zábere z boku zamieňa ľavú a pravú nohu (na pár snímok aj na dlhší úsek) a niekedy
  položí obe nohy na jedno miesto. Pribudlo sledovanie nôh zo snímky na snímku (`oprav_zamenu_noh`), kĺzavý medián
  proti krátkym skokom bodov (`odstran_skoky`) a spojenie kúskov jedného kontaktu (`spoj_kusky`). Priemerná chyba
  dopadu a odrazu na tomto videu klesla z 40 ms na 19 ms a kontakt sa už nerozpadne na dva. 3 nové testy.
- Čo som sa naučil: najprv treba mať „pravdu“ (ručne označené snímky), inak nevieme, či zmena pomohla.
  Pri označovaní treba pozerať na tieň: noha, ktorá sa kĺže tesne nad dráhou, ešte nie je na zemi.
- Čo nefungovalo a ako som to vyriešil: model kostry `heavy` sa nedal stiahnuť. Režim bez vyhladzovania
  (IMAGE) dopady nezlepšil, oneskorenie teda nespôsobuje vyhladzovanie v MediaPipe.

## 3. 12. 2026 – Šprint z televízneho prenosu: zopakované snímky a výber bežca
- Čo som robil: analýzu sme skúsili na zázname obrazovky z behu na 400 m v Ostrave. 15 % snímok bola len kópia
  predošlej (prenos 50 fps nahratý ako 60 fps), takže noha na kópii „stála“ a časy sa rátali so zlým fps.
  Appka teraz kópie nájde (snímka sa od predošlej líši menej ako desatinou bežného rozdielu), vynechá ich
  a prepočíta fps (60 → 50). Pribudlo aj sledovanie stále toho istého bežca (`vyber_bezca`), keď je v zábere
  viac bežcov. 2 nové testy.
- Čo som sa naučil: MediaPipe s hľadaním viacerých postáv prestane bežca plynulo sledovať a body sú zašumené
  (chyba 47 ms namiesto 19 ms), preto je predvolene zapnutá len jedna postava. Na meranie treba video s jedným
  bežcom z boku zo statívu; z televízneho prenosu sa dá merať frekvencia a kontakt, nie dĺžka kroku.
- Čo nefungovalo a ako som to vyriešil: pevný prah na kópie nefungoval, lebo pri spomalenom videe zo statívu
  sa susedné snímky líšia len málo aj bez kópií. Prah je preto relatívny k danému videu.

## 4. 12. 2026 – Fáza 6: stopky s virtuálnou fotobunkou a import z World Athletics (#12, #14)
- Čo som robil: stopky v prehliadači (JavaScript, `static/stopky.js`): kamera sníma dráhu, v obraze je cieľová
  čiara a keď ju bežec pretne, čas sa zastaví. Štart tlačidlom, zvukom (tlesknutie, odpočíta sa let zvuku 343 m/s)
  alebo štartovou čiarou. Pod stopkami je cieľová fotografia ako z cieľovej kamery. Presnejšie meranie zo
  spomaleného videa robí `stopky.py` (OpenCV): pri 240 fps na 0,004 s, aj viac bežcov a letmý úsek medzi dvoma
  čiarami s rýchlosťou. Merania sa ukladajú k zverencovi (tabuľka `meranie`). Import z World Athletics
  (`world_athletics.py`) načíta z profilu osobné rekordy a výsledky z posledného roka; uloží sa len to, čo
  zaškrtnem. 18 nových testov, spolu 60.
- Čo som sa naučil: fotobunka nepotrebuje rozpoznať bežca, stačí sledovať úzky pásik obrazu na čiare a porovnávať ho
  s pozadím. Cieľová kamera na pretekoch funguje rovnako. Stránka World Athletics má všetky údaje vložené ako JSON
  (Next.js), takže ich netreba vyberať z tabuliek.
- Čo nefungovalo a ako som to vyriešil: na skutočnom videe sa fotobunka spustila aj na konci, keď sa kamera pohla
  a mraky sa posunuli. Pozadie preto počítam z okolitých 2 sekúnd (nie z celého videa) a prechod platí, len keď sa
  čiara do 2 sekúnd znova uvoľní. World Athletics niekedy stránku nedá stiahnuť (chyba 403), preto sa dá profil
  uložiť v prehliadači a nahrať ako súbor.

## 4. 12. 2026 – Fáza 7: testy na GitHube, nasadenie s HTTPS, zálohy, bezpečnosť (#18, #1, #2)
- Čo som robil: GitHub Actions spustí pri každom pushe všetky testy (`.github/workflows/testy.yml`). Na nasadenie
  je `wsgi.py` (gunicorn za proxy), `Dockerfile` a `docker-compose.yml` s Caddy, ktorý sám vybaví certifikát
  a zapne HTTPS. Cesty k databáze a súborom sa dajú nastaviť premennými prostredia. `zalohuj.py` zálohuje databázu
  a videá do zipu (necháva 14 záloh) a vie ich obnoviť; administrátor si stiahne kópiu databázy. Pribudla zmena
  hesla, blokovanie po 5 zlých heslách, cookie `SameSite=Lax` a odhlásenie cez POST. 8 nových testov, spolu 68.
- Čo som sa naučil: HTTPS nerieši appka, ale reverzná proxy pred ňou (Caddy). Databázu SQLite netreba zálohovať
  obyčajným kopírovaním súboru, ale cez `backup()`, inak by kópia mohla zachytiť rozpísaný zápis.
- Čo nefungovalo a ako som to vyriešil: predvolený tajný kľúč je verejne na GitHube, takže s ním by sa dalo
  sfalšovať prihlásenie. Server (`wsgi.py`) sa preto bez vlastného `SECRET_KEY` nespustí. Skutočný server
  s doménou zatiaľ nemám, appka je pripravená; na skúšku na mobile stačí tunel Cloudflare.

## 4. 12. 2026 – Nový vzhľad, 2. verzia detektora prekážok, dokumentácia a prezentácia (#11, #7, #5)
- Čo som robil: appka má vlastný vzhľad v `static/vzhlad.css` nad Bootstrapom, inšpirovaný stránkou
  rainmaker.com: tmavá zeleno-čierna plocha, panely o stupeň svetlejšie, neónová limetková farba na tlačidlá,
  veľké úzke nadpisy s pätkami a oblé tlačidlá s textom veľkými písmenami. Na domovskej stránke sú moje fotky
  z MS U20 v Eugene cez celú šírku, s jemnou mriežkou a ozdobami v rohoch. Stránka zverenca má
  osobné rekordy ako dlaždice aj s dátumom a čistejšie grafy. Druhá verzia detektora prekážok sa učila aj na
  67 fotkách z Wikimedia Commons (30 s prekážkami, 37 bez) a na tých istých testovacích snímkach je lepšia:
  presnosť 0,58 → 0,73, mAP50 0,63 → 0,74. Dokumentácia je dopísaná celá (tabuľky, obrázky stránok, zdroje)
  a prezentácia na obhajobu je v rovnakom štýle ako appka.
- Čo som sa naučil: Bootstrap sa dá prefarbiť cez jeho premenné (`--bs-...`), netreba prepisovať každú triedu,
  a verzia 5.3 má tmavý režim: stačí `data-bs-theme="dark"` na `<html>` a formuláre aj tabuľky sú tmavé.
  Fotky bez prekážky sú pri trénovaní detektora rovnako dôležité ako fotky s prekážkou: model sa z nich naučí,
  čo prekážka nie je, a menej sa mýli. Pri jednom `MIN()` vráti SQLite aj ostatné stĺpce z riadku s minimom.
- Čo nefungovalo a ako som to vyriešil: prvá verzia vzhľadu mala obsah na svetlých hárkoch a pôsobila príliš
  bielo, preto je druhá tmavá podľa rainmaker.com. Na mobile bola stránka zverenca širšia ako displej, lebo
  položka mriežky (CSS grid) sa natiahla podľa širokej tabuľky; pomohlo `minmax(0, 1fr)`. Test detektora mal
  na testovacej snímke dve dvojice susedných prekážok
  označené jedným rámčekom, takže lepší model, ktorý ich našiel správne ako dve, test nesplnil. Prekážky som
  označil znova, každú zvlášť. Ultralytics uložil trénovanie do `runs/` namiesto `data/behy`, lebo relatívnu
  cestu berie od svojho priečinka; teraz skript dáva celú cestu. Sivé odkazy v menu na svetlej fotke úvodu
  mali kontrast len 1,4 : 1 (pravidlá prístupnosti WCAG chcú pri texte aspoň 4,5 : 1); teraz sú biele a fotka
  je hore tmavšia, kontrast je asi 5 : 1. Potom som kontrast skontroloval na všetkých stránkach nástrojom
  axe-core (počítač aj mobil) a opravil ešte vyblednuté slová na úvode, dni iného mesiaca v kalendári a farby
  zelených a červených štítkov – teraz nehlási žiadny problém.

## 7. 12. 2026 – Vzhľad bez typických ozdôb vygenerovaných stránok

- Čo som robil: zo vzhľadu podľa rainmaker.com som odstránil ozdoby, podľa ktorých stránka pôsobí ako
  vygenerovaná umelou inteligenciou („AI slop“, pravidlá z repozitárov taste-skill a UI/UX Pro Max): malé
  nápisy veľkými písmenami nad nadpismi, jedno slovo nadpisu kurzívou a šípky za textom tlačidiel a odkazov.
  Farby, písmo a rozloženie ostali. Skúsil som aj dva celkom iné vzhľady (grafitový s farbou dráhy a tmavý
  podľa dizajn systému Linear zo zbierky Awesome Claude Design), ale pôvodný sa mi páčil viac.
- Čo som sa naučil: „AI slop“ nespoznáš podľa jednej veci, ale podľa zhluku šablónových ozdôb. Netreba
  meniť celý vzhľad, stačí ozdoby, ktoré nenesú žiadnu informáciu, odstrániť.
- Čo nefungovalo a ako som to vyriešil: odkaz „Vytvoriť účet“ bez šípky nevyzeral ako odkaz, preto je
  podčiarknutý. Nepoužité súbory kurzívy písma som zmazal. Kontrast (axe-core) na všetkých stránkach pri
  šírke 1280 aj 390 px: 0 problémov.
