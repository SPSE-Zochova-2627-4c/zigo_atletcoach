# Model kontaktu so zemou – výsledky na testovacích bežcoch

Učenie: 57 bežcov. Test: 23 iných bežcov, 10282 krokov pri každom fps. Pravda = silomer (sila nad 50 N). Laboratórne kroky (150–200 Hz) sú prepočítané tak, ako keby ich natočila kamera s daným fps.

| fps | Metóda | Dopad: priemer / RMSE (ms) | Odraz: priemer / RMSE (ms) | Kontakt: priemer / RMSE (ms) |
|---|---|---|---|---|
| 25 | Pravidlo | -9.3 / 20.4 | +49.8 / 56.7 | +59.2 / 67.2 |
| 25 | Model | +1.2 / 14.1 | +0.2 / 16.9 | -0.9 / 21.2 |
| 30 | Pravidlo | -10.2 / 19.2 | +51.4 / 57.8 | +61.6 / 68.8 |
| 30 | Model | -0.4 / 12.4 | -0.2 / 15.5 | +0.2 / 19.0 |
| 50 | Pravidlo | -10.2 / 15.4 | +51.2 / 56.5 | +61.4 / 66.4 |
| 50 | Model | -0.4 / 9.4 | -0.3 / 12.3 | +0.0 / 14.4 |
| 60 | Pravidlo | -11.2 / 15.4 | +52.2 / 57.3 | +63.4 / 68.2 |
| 60 | Model | -1.2 / 8.9 | -0.6 / 11.6 | +0.6 / 13.8 |
| 100 | Pravidlo | -11.6 / 14.7 | +52.6 / 57.5 | +64.2 / 68.5 |
| 100 | Model | -1.5 / 7.1 | -0.8 / 10.0 | +0.7 / 11.2 |
| 120 | Pravidlo | -12.2 / 14.9 | +53.2 / 58.1 | +65.4 / 69.6 |
| 120 | Model | -1.7 / 7.0 | -1.0 / 9.8 | +0.7 / 11.0 |
| 240 | Pravidlo | -12.4 / 14.9 | +53.6 / 58.4 | +66.0 / 70.1 |
| 240 | Model | -1.8 / 6.5 | -1.3 / 9.3 | +0.5 / 10.4 |

Priemer ukazuje, či metóda systematicky meria skôr (−) alebo neskôr (+). RMSE je typická veľkosť chyby.

Dôležitosť príznakov: chodidlo dopredu 0.38, členok dopredu 0.51, chodidlo hore 0.10.
