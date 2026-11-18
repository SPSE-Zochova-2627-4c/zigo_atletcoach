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
