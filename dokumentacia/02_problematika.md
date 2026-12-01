# TEORETICKÁ ČASŤ

# Riešená problematika v súčasnosti

Výkon v šprinte závisí od toho, ako dlho a s akou silou bežec pôsobí chodidlom na zem. Pri maximálnej rýchlosti trvá kontakt so zemou u elitných šprintérov a šprintérok priemerne 0,08 až 0,10 s, a preto sa pohyb bežcov vo výskume sníma kamerou s frekvenciou 300 snímok za sekundu [@murphy]. Tréner na bežnom tréningu takéto vybavenie nemá. Na rozbor techniky z videa sa často používa bezplatný program Kinovea, v ktorom sa dá video spomaliť a merať v obraze uhly a vzdialenosti [@kinovea]. Body však označuje používateľ sám, takže rozbor desiatok krokov trvá dlho. Časy kontaktu a letu presne merajú optické systémy, napríklad OptoJump Next. Tvoria ho dve lišty so svetelnými diódami, ktoré merajú s presnosťou na tisícinu sekundy [@optojump], no len na úseku dráhy medzi lištami.

Tréningy sa dajú plánovať napríklad v platforme TrainingPeaks, určenej najmä pre vytrvalostné športy [@trainingpeaks], a výsledky atlétov zverejňuje World Athletics [@wa]. Tieto služby však nie sú prepojené s rozborom techniky.

Situáciu mení umelá inteligencia. Model BlazePose nájde na obrázku 33 bodov ľudského tela a na mobilnom telefóne spracuje viac ako 30 snímok za sekundu [@blazepose]. Knižnica MediaPipe ho ponúka ako hotovú úlohu Pose Landmarker [@mediapipe]. Algoritmus FootNet zase ukázal, že pri behu na bežeckom páse sa dopad a odraz nohy dajú určiť len z pohybu dolnej končatiny s typickou chybou 5 až 6 ms [@footnet]. Nenašli sme však nástroj v slovenčine, ktorý by spájal evidenciu zverencov, plán tréningov a automatický rozbor behu z videa nahratého mobilom.
