# Dokumentácia maturitnej práce

Text píšeme v súboroch `.md` (Markdown). Word v školskej šablóne z nich vyrobí `zostav.py`,
formátovanie (písmo, okraje, čísla kapitol, obsah, zdroje) teda neriešime ručne.

## Súbory

| Súbor | Čo v ňom je |
|---|---|
| `udaje.md` | názov práce, meno, trieda, vedúci práce, školský rok (titulná strana) |
| `01_uvod.md` | Úvod |
| `02_problematika.md` | Teoretická časť – 1 Riešená problematika v súčasnosti |
| `03_ciel_prace.md` | 2 Cieľ práce |
| `04_technologie.md` | 3 Použité technológie a schéma architektúry |
| `skratky.md` | zoznam skratiek |
| `zdroje.md` | zoznam literatúry podľa ISO 690 |
| `obrazky/` | obrázky a schémy |
| `vystup/` | hotový Word a PDF – vyrába ich `zostav.py`, ručne ich neupravuj |

## Ako sa píše

- `# Nadpis` = kapitola (číslo doplní Word), `## Nadpis` = podkapitola, `### Nadpis` = 3. úroveň (viac nie).
- `# TEORETICKÁ ČASŤ` alebo `# PRAKTICKÁ ČASŤ` (veľkými písmenami) = označenie časti, začne na novej strane.
- `# Úvod` a `# Záver` sa nečíslujú.
- Odsek = jeden riadok textu, medzi odsekmi je prázdny riadok.
- Zoznam: `1. položka` (číslovaný) alebo `- položka`.
- Citácia: `[@kľúč]`, kľúč je v `zdroje.md`. Čísla [1], [2]… sa doplnia samy podľa poradia v texte.
- Obrázok: `![Popis obrázka](obrazky/subor.png)` – popis „Obrázok 1 – …“ a zoznam obrázkov sa doplnia samé.
- Píšeme v autorskom pluráli: navrhli sme, použili sme.
- Náhľad vo VS Code: Cmd+Shift+V.

## Spolupráca s Claude

Nepíšeme naraz do toho istého súboru. Keď dopíšeš, ulož (Cmd+S) a napíš Claude, potom pokračuje on.
Čo kto zmenil, uvidíš v Source Control (Git).
