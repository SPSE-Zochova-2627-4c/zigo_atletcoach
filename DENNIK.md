# Denník projektu AtletCoach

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
