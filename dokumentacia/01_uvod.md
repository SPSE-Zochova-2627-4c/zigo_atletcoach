# Úvod

Tréner atletiky dnes sleduje svojich zverencov na viacerých miestach naraz. Výsledky z pretekov si zapisuje do zošita alebo tabuľky, tréningový plán posiela v správe a techniku behu posudzuje voľným okom alebo z videa nahratého na mobil. Pri šprinte pritom rozhodujú detaily, ktoré voľným okom nevidno, napríklad to, ako dlho je chodidlo v kontakte so zemou. Presné meranie takýchto časov si doteraz vyžadovalo špeciálne vybavenie alebo zdĺhavú ručnú prácu s videom.

V tejto práci sme navrhli a naprogramovali webovú aplikáciu AtletCoach, ktorá tieto činnosti spája na jednom mieste. Tréner v nej spravuje svojich zverencov, ich výsledky z pretekov a osobné rekordy, v kalendári plánuje tréningy a vývoj výkonnosti sleduje v grafoch. Zverenec si zapisuje, ako tréningy splnil, a vidí len svoje údaje.

Jadrom aplikácie je analýza behu z videa. Softvér na každej snímke rozpozná postavu bežca, sleduje pohyb chodidiel voči zemi a vyhodnotí parametre techniky, napríklad čas kontaktu so zemou, frekvenciu a dĺžku kroku alebo uhly v kolene a trupe. Pri behu cez prekážky odmeria medzičasy a počet krokov medzi prekážkami. Autor práce je aktívny atlét – šprintér a s potrebou takéhoto nástroja sa stretáva na vlastných tréningoch.

Aplikáciu vyvíjame po fázach podľa úloh (issues) v repozitári projektu na GitHube (elektronická príloha č. 1). Uprednostnili sme voľne dostupné nástroje, ktorým rozumieme, a kde jednoduché pravidlá nestačili, natrénovali sme vlastné modely strojového učenia. V teoretickej časti dokumentácie opisujeme súčasný stav riešenej problematiky (kapitola 1), ciele práce (kapitola 2) a použité technológie (kapitola 3). V praktickej časti opíšeme návrh databázy a stránok, analýzu videa, trénovanie modelov a testovanie aplikácie.
