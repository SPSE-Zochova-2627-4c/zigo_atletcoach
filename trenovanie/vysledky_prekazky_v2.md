# Detektor prekážok YOLO11n, 2. verzia: výsledky na testovacích snímkach

Druhá verzia (4. 12. 2026). K 32 snímkam z videí z prvej verzie pribudlo 67 fotografií z Wikimedia Commons
(`fotky_zdroje.md`): 30 s prekážkami z rôznych pretekov, uhlov a rokov a 37 bez prekážky. Rámčeky na fotkách
nakreslil učiteľ D-FINE (`oznac_fotky.py`) a každú fotku som skontroloval okom (`kontrola_fotiek.json`).
Trénovanie: 99 obrázkov, najviac 60 epoch (zastavilo sa po 48, najlepšia bola 23.), obrázky 640 px,
procesor (asi 36 minút).

Test je na tých istých snímkach ako pri prvej verzii: 5 snímok z videa 110 m prek. (Lausanne 2012), ktoré
model pri trénovaní nevidel (46 prekážok), a 5 snímok s titulkami v TV, kde prekážka nie je. Obe verzie som
otestoval rovnakým príkazom (`model.val` na `data/prekazky/data.yaml`).

| Miera | 1. verzia | 2. verzia | Čo znamená |
|---|---|---|---|
| Presnosť (precision) | 0.58 | 0.73 | koľko nájdených rámčekov je naozaj prekážka |
| Úplnosť (recall) | 0.62 | 0.65 | koľko prekážok model našiel |
| mAP50 | 0.63 | 0.74 | celková známka, rámček sa počíta pri prekryve aspoň 50 % |
| mAP50-95 | 0.41 | 0.49 | prísnejšia známka, priemer pri prekryve 50 až 95 % |

Druhá verzia je lepšia vo všetkých mierach, najviac v presnosti: fotky bez prekážky ju naučili, čo prekážka nie je.
Aplikácia preto používa druhú verziu (`model_prekazky.pt`).

Na testovacej snímke `test_prekazky.jpg` je v predných dráhach päť veľkých prekážok. Druhá verzia našla 4 z 5,
prvá 2 z 5 (pri istote aspoň 40 %, ako v aplikácii). Pôvodný test mal dve dvojice susedných prekážok označené
jedným rámčekom, preto som ich označil znova, každú zvlášť.
