# Testy záloh: záloha obsahuje databázu aj súbory a obnova vráti stav zo zálohy.
import os
import sqlite3
import zipfile

import databaza
import zalohuj


def test_zaloha_a_obnova(tmp_path, monkeypatch):
    databaza.SUBOR = str(tmp_path / "atletcoach.db")
    databaza.vytvor_tabulky()
    databaza.sql("INSERT INTO pouzivatel (meno, heslo_hash, rola) VALUES ('tomas', 'x', 'admin')")
    data = tmp_path / "data"
    (data / "videa").mkdir(parents=True)
    (data / "videa" / "beh.mp4").write_bytes(b"video")
    (data / "analyzy").mkdir()
    (data / "analyzy" / "abc_10.jpg").write_bytes(b"obrazok")
    monkeypatch.setattr(zalohuj, "PRIECINOK", str(tmp_path / "zalohy"))

    cesta = zalohuj.zalohuj(str(tmp_path / "zalohy"), str(data))
    with zipfile.ZipFile(cesta) as archiv:
        assert sorted(archiv.namelist()) == ["atletcoach.db", "data/analyzy/abc_10.jpg", "data/videa/beh.mp4"]
    bez_videi = zalohuj.zalohuj(str(tmp_path / "male"), str(data), s_videami=False)
    with zipfile.ZipFile(bez_videi) as archiv:
        assert "data/videa/beh.mp4" not in archiv.namelist()

    databaza.sql("DELETE FROM pouzivatel")                       # nehoda: niekto zmaže používateľov
    os.remove(data / "videa" / "beh.mp4")
    zalohuj.obnov(cesta, str(data))
    assert [r["meno"] for r in databaza.sql("SELECT meno FROM pouzivatel")] == ["tomas"]
    assert (data / "videa" / "beh.mp4").read_bytes() == b"video"
    assert os.listdir(tmp_path / "zalohy" / "pred_obnovou")        # stav pred obnovou je tiež zálohovaný


def test_necha_len_14_najnovsich(tmp_path):
    databaza.SUBOR = str(tmp_path / "atletcoach.db")
    databaza.vytvor_tabulky()
    priecinok = tmp_path / "zalohy"
    priecinok.mkdir()
    for den in range(1, 21):                                       # 20 starých záloh
        (priecinok / f"atletcoach_2026-11-{den:02d}_030000.zip").write_bytes(b"")
    zalohuj.zalohuj(str(priecinok), str(tmp_path / "data"))
    zalohy = sorted(os.listdir(priecinok))
    assert len(zalohy) == 14 and zalohy[0] == "atletcoach_2026-11-08_030000.zip"


def test_kopia_databazy_je_platna_sqlite(tmp_path):
    databaza.SUBOR = str(tmp_path / "atletcoach.db")
    databaza.vytvor_tabulky()
    zalohuj.kopia_databazy(str(tmp_path / "kopia.db"))
    spojenie = sqlite3.connect(tmp_path / "kopia.db")
    assert spojenie.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    spojenie.close()
