# Testy stopiek s virtuálnou fotobunkou. Videá si testy vyrobia samy: „bežec“ je tmavý obdĺžnik (trup a nohy)
# s rukou vpredu, ktorý ide zľava doprava o 3 body za snímku. Vieme presne, na ktorej snímke pretne čiaru.
import cv2
import numpy as np

from stopky import cas_useku, prechody, zmeraj_video


def vyrob_video(cesta, bezci, snimok=120, fps=120, posun_kamery_od=None):
    """bezci = [(x na začiatku, rýchlosť v bodoch za snímku, farba)]. Video 320 × 180 bodov.
    posun_kamery_od = od tejto snímky sa celý obraz posúva (kamera sa na konci nahrávania hýbe)."""
    zapis = cv2.VideoWriter(cesta, cv2.VideoWriter_fourcc(*"MJPG"), fps, (320, 180))
    nahoda = np.random.default_rng(0)
    for i in range(snimok):
        obraz = np.full((180, 320, 3), 170, np.uint8)
        obraz[:, ::16] = 120                                     # zvislé pruhy v pozadí (stromy, stĺpy)
        obraz[120:, :] = (60, 90, 160)                           # dráha
        obraz = np.clip(obraz + nahoda.integers(-6, 7, obraz.shape), 0, 255).astype(np.uint8)   # šum kamery
        for x0, rychlost, farba in bezci:
            x = int(x0 + rychlost * i)
            cv2.rectangle(obraz, (x, 40), (x + 24, 170), farba, -1)         # trup a nohy
            cv2.rectangle(obraz, (x + 24, 90), (x + 40, 100), farba, -1)    # ruka vpredu
        if posun_kamery_od is not None and i >= posun_kamery_od:
            obraz = np.roll(obraz, 2 * (i - posun_kamery_od + 1), axis=1)   # celý obraz ide doprava
        zapis.write(obraz)
    zapis.release()


def test_fotobunka_zastavi_cas_trupom_nie_rukou(tmp_path):
    cesta = str(tmp_path / "beh.avi")
    vyrob_video(cesta, [(-40, 3, (30, 30, 30))])
    vysledok = zmeraj_video(cesta, [0.5], s_obrazkami=True)
    ciara = vysledok["ciary"][0]
    # čiara je na x = 160: ruka ju pretne na snímke 52, trup (x + 24 = 160) na snímke 59
    assert ciara["snimky"] == [59]
    assert abs(ciara["casy"][0] - 59 / 120) < 0.001
    assert ciara["obrazok"][:2] == b"\xff\xd8"                   # súbor JPEG začína takto


def test_dvaja_bezci_poradie_a_rozdiel(tmp_path):
    cesta = str(tmp_path / "dvaja.avi")
    vyrob_video(cesta, [(-40, 3, (30, 30, 30)), (-120, 3.2, (200, 40, 40))])
    ciara = zmeraj_video(cesta, [0.5])["ciary"][0]
    assert ciara["snimky"] == [59, 80]                           # druhý bežec dobehne o 21 snímok neskôr


def test_letmy_usek_medzi_dvoma_ciarami(tmp_path):
    cesta = str(tmp_path / "usek.avi")
    vyrob_video(cesta, [(-40, 3, (30, 30, 30))])
    vysledok = zmeraj_video(cesta, [0.25, 0.75])
    # trup pretne x = 80 na snímke 32 a x = 240 na snímke 85: 53 snímok pri 120 fps
    assert abs(cas_useku(vysledok) - 53 / 120) < 1.5 / 120


def test_spomalene_video_so_zadanym_fps(tmp_path):
    cesta = str(tmp_path / "spomalene.avi")
    vyrob_video(cesta, [(-40, 3, (30, 30, 30))], fps=30)        # 240 fps nahraté, uložené ako 30 fps
    vysledok = zmeraj_video(cesta, [0.25, 0.75], fps_zadane=240)
    assert abs(cas_useku(vysledok) - 53 / 240) < 1.5 / 240


def test_pohyb_kamery_na_konci_nespusti_fotobunku(tmp_path):
    cesta = str(tmp_path / "koniec.avi")
    vyrob_video(cesta, [(-40, 3, (30, 30, 30))], snimok=150, posun_kamery_od=130)
    assert zmeraj_video(cesta, [0.5])["ciary"][0]["snimky"] == [59]


def test_prechod_plati_az_ked_sa_ciara_uvolni():
    zakrytia = [0, 0, 0.5, 0.6, 0.1, 0, 0, 0.5, 0.5, 0.5]       # druhý „prechod“ trvá až do konca
    assert prechody(zakrytia, prah=0.3, fps=10) == [2]
