# Detektor prekážok YOLO11n: výsledky na testovacích snímkach

Prvá verzia (18. 11. 2026). Trénovanie: 32 snímok (12 s prekážkami, 110 rámčekov, a 20 bez prekážky),
60 epoch, obrázky 640 px, procesor (2 jadrá, asi 15 minút).

Test je na snímkach z videa 110 m prek. (Lausanne 2012), ktoré model pri trénovaní nevidel (5 snímok,
46 prekážok), a na 5 snímkach s titulkami v TV, kde prekážka nie je. Na týchto snímkach sa vyberala aj najlepšia
epocha, preto sú čísla skôr optimistické.

| Miera | Hodnota | Čo znamená |
|---|---|---|
| Presnosť (precision) | 0.58 | koľko nájdených rámčekov je naozaj prekážka |
| Úplnosť (recall) | 0.62 | koľko prekážok model našiel |
| mAP50 | 0.63 | celková známka, rámček sa počíta pri prekryve aspoň 50 % |

Na titulkoch v TV (učiteľ D-FINE ich považoval za prekážku) nenašiel model nič. Na testovacej snímke
`test_prekazky.jpg` našiel 2 z 3 veľkých prekážok; tretiu čiastočne zakrýva bežec.
