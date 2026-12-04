# AthleteCoach – hlavný súbor appky. Spustíš ho príkazom: python app.py
import base64
import calendar
import io
import tempfile
import json
import os
import time
import uuid
from datetime import date, timedelta

from flask import (Flask, Response, abort, flash, redirect, render_template, request, send_file, send_from_directory,
                   session, url_for)
from matplotlib.dates import num2date
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from werkzeug.security import check_password_hash, generate_password_hash

from casy import DISCIPLINY, MESIACE, cas_na_sekundy, datum_sk, sekundy_na_cas
from databaza import sql, vytvor_tabulky
from kostra import analyzuj_video
from prekazky import DISCIPLINY_PREKAZKY
from stopky import cas_useku, zmeraj_video
from technika import ohodnot
from zalohuj import kopia_databazy
from world_athletics import ChybaWA, cislo_atleta, udaje_atleta, udaje_zo_stranky, vysledky

DATA = os.environ.get("ATLETCOACH_DATA", "data")  # priečinok s nahratými súbormi (na serveri sa dá zmeniť)
VIDEA = os.path.join(DATA, "videa")                # sem sa ukladajú nahraté videá
ANALYZY = os.path.join(DATA, "analyzy")            # obrázky dopadov a body kostry z každej analýzy
PRIPONY = (".mp4", ".mov", ".m4v", ".avi", ".webm", ".mkv", ".ogv", ".mpg")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "len-na-skusanie")  # kľúč, ktorým sa podpisuje cookie s prihlásením
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024               # video môže mať najviac 500 MB
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"     # cookie s prihlásením prehliadač nepošle s formulárom z cudzej stránky
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("HTTPS") == "1"   # na serveri s HTTPS len cez šifrované spojenie
app.jinja_env.filters["cas"] = sekundy_na_cas                       # v šablóne: {{ 112.3 | cas }} ukáže 1:52.30
app.jinja_env.filters["datum"] = datum_sk                          # v šablóne: {{ "2026-06-14" | datum }} ukáže 14. 6. 2026

# 4 úrovne prístupu: neprihlásený (nemá účet ani session) a tieto tri roly
ROLY = {"zverenec": "Zverenec", "trener": "Tréner", "admin": "Administrátor"}

vytvor_tabulky()


# ---------- Kto je prihlásený a čo smie ----------

def prihlaseny():
    """Vráti prihláseného používateľa (riadok z tabuľky pouzivatel), alebo None."""
    if "pouzivatel_id" not in session:
        return None
    riadky = sql("SELECT * FROM pouzivatel WHERE id = ?", (session["pouzivatel_id"],))
    if not riadky:
        return None
    return riadky[0]


def len_pre(*roly):
    """Stránku pustí len prihlásenému používateľovi s jednou z týchto rolí."""
    ja = prihlaseny()
    if ja is None:
        flash("Najprv sa prihlás.")
        abort(redirect(url_for("prihlasenie")))  # neprihláseného pošli na prihlásenie
    if ja["rola"] not in roly:
        abort(403)                               # 403 = sem nemáš prístup
    return ja


def moze_vidiet(ja, zverenec_id):
    """Smie prihlásený používateľ vidieť a meniť údaje tohto zverenca?"""
    if ja["rola"] == "admin" or ja["id"] == zverenec_id:
        return True                              # administrátor všetkých, zverenec sám seba
    spojenie = sql("SELECT id FROM trener_zverenec WHERE trener_id = ? AND zverenec_id = ? AND potvrdene = 1",
                   (ja["id"], zverenec_id))
    return len(spojenie) > 0                     # tréner len zverenca, ktorý ho potvrdil


@app.context_processor
def do_kazdej_sablony():
    """Tieto premenné dostane každá šablóna: ja = prihlásený používateľ, roly = názvy rolí."""
    return {"ja": prihlaseny(), "roly": ROLY}


# ---------- Domov, registrácia, prihlásenie ----------

@app.route("/")
def domov():
    return render_template("domov.html")


@app.route("/registracia", methods=["GET", "POST"])
def registracia():
    if request.method == "POST":                 # používateľ odoslal formulár
        meno = request.form["meno"].strip()
        heslo = request.form["heslo"]
        rola = request.form["rola"]
        if rola not in ("zverenec", "trener"):
            rola = "zverenec"                    # administrátora si nikto nezaregistruje sám
        if len(meno) < 3 or len(heslo) < 6:
            flash("Meno musí mať aspoň 3 znaky a heslo aspoň 6.")
        elif sql("SELECT id FROM pouzivatel WHERE meno = ?", (meno,)):
            flash("Toto meno už niekto má, vyber si iné.")
        else:
            if not sql("SELECT id FROM pouzivatel"):
                rola = "admin"                   # úplne prvý používateľ bude administrátor
            sql("INSERT INTO pouzivatel (meno, heslo_hash, rola) VALUES (?, ?, ?)",
                (meno, generate_password_hash(heslo), rola))
            flash("Účet je vytvorený, teraz sa prihlás.")
            return redirect(url_for("prihlasenie"))
    return render_template("registracia.html")


ZLE_POKUSY = {}           # meno → časy zlých pokusov o prihlásenie (v pamäti, pri reštarte sa vymažú)
NAJVIAC_POKUSOV = 5       # po 5 zlých heslách za 10 minút sa na 10 minút nedá prihlásiť


def prilis_vela_pokusov(meno):
    """Bolo pri tomto mene za posledných 10 minút aspoň 5 zlých hesiel? Chráni pred skúšaním hesiel."""
    teraz = time.time()
    ZLE_POKUSY[meno] = [cas for cas in ZLE_POKUSY.get(meno, []) if teraz - cas < 600]   # staršie zabudni
    return len(ZLE_POKUSY[meno]) >= NAJVIAC_POKUSOV


@app.route("/prihlasenie", methods=["GET", "POST"])
def prihlasenie():
    if request.method == "POST":
        meno = request.form["meno"].strip()
        if prilis_vela_pokusov(meno):
            flash("Príliš veľa zlých pokusov. Skús to znova o 10 minút.")
            return render_template("prihlasenie.html")
        riadky = sql("SELECT * FROM pouzivatel WHERE meno = ?", (meno,))
        if riadky and check_password_hash(riadky[0]["heslo_hash"], request.form["heslo"]):
            ZLE_POKUSY.pop(meno, None)
            session["pouzivatel_id"] = riadky[0]["id"]  # appka si zapamätá, kto je prihlásený
            flash("Si prihlásený.")
            return redirect(url_for("domov"))
        ZLE_POKUSY.setdefault(meno, []).append(time.time())
        flash("Zlé meno alebo heslo.")
    return render_template("prihlasenie.html")


@app.route("/odhlasenie", methods=["POST"])       # len POST: odkaz z cudzej stránky nikoho neodhlási
def odhlasenie():
    session.clear()                              # zabudni, kto bol prihlásený
    flash("Si odhlásený.")
    return redirect(url_for("domov"))


# ---------- Profil a tréner zverenca ----------

@app.route("/profil")
def profil():
    ja = len_pre("zverenec", "trener", "admin")  # každý prihlásený
    trener = None
    if ja["rola"] == "zverenec":                 # zverenec uvidí svojho trénera alebo žiadosť od neho
        riadky = sql("""
            SELECT pouzivatel.meno, trener_zverenec.potvrdene
            FROM trener_zverenec
            JOIN pouzivatel ON pouzivatel.id = trener_zverenec.trener_id
            WHERE trener_zverenec.zverenec_id = ?
        """, (ja["id"],))
        if riadky:
            trener = riadky[0]
    return render_template("profil.html", trener=trener)


@app.route("/profil/heslo", methods=["POST"])
def zmena_hesla():
    ja = len_pre("zverenec", "trener", "admin")
    nove = request.form["nove"]
    if not check_password_hash(ja["heslo_hash"], request.form["stare"]):
        flash("Súčasné heslo nie je správne.")
    elif len(nove) < 6:
        flash("Nové heslo musí mať aspoň 6 znakov.")
    else:
        sql("UPDATE pouzivatel SET heslo_hash = ? WHERE id = ?", (generate_password_hash(nove), ja["id"]))
        flash("Heslo je zmenené.")
    return redirect(url_for("profil"))


@app.route("/prijat-trenera", methods=["POST"])
def prijat_trenera():
    ja = len_pre("zverenec")
    sql("UPDATE trener_zverenec SET potvrdene = 1 WHERE zverenec_id = ?", (ja["id"],))
    flash("Trénera si prijal. Odteraz vidí tvoje výsledky.")
    return redirect(url_for("profil"))


@app.route("/odpojit/<int:zverenec_id>", methods=["POST"])
def odpojit(zverenec_id):
    """Zruší spojenie trénera a zverenca (aj žiadosť, ktorá ešte čaká)."""
    ja = len_pre("zverenec", "trener", "admin")
    if ja["rola"] == "trener":                   # tréner len svojho zverenca
        sql("DELETE FROM trener_zverenec WHERE zverenec_id = ? AND trener_id = ?", (zverenec_id, ja["id"]))
    elif ja["rola"] == "admin" or ja["id"] == zverenec_id:
        sql("DELETE FROM trener_zverenec WHERE zverenec_id = ?", (zverenec_id,))
    else:
        abort(403)                               # zverenec nemôže meniť cudzie spojenie
    flash("Spojenie trénera a zverenca je zrušené.")
    if ja["rola"] == "zverenec":
        return redirect(url_for("profil"))
    return redirect(url_for("zverenci"))


# ---------- Zverenci, výsledky a osobné rekordy ----------

@app.route("/zverenci", methods=["GET", "POST"])
def zverenci():
    ja = len_pre("trener", "admin")              # len tréner a administrátor
    if request.method == "POST" and ja["rola"] == "trener":  # tréner pridáva zverenca podľa mena
        meno = request.form["meno"].strip()
        najdeni = sql("SELECT id FROM pouzivatel WHERE meno = ? AND rola = 'zverenec'", (meno,))
        if not najdeni:
            flash("Zverenec s takým menom neexistuje.")
        elif sql("SELECT id FROM trener_zverenec WHERE zverenec_id = ?", (najdeni[0]["id"],)):
            flash("Tento zverenec už má trénera alebo jeho žiadosť čaká na potvrdenie.")
        else:
            sql("INSERT INTO trener_zverenec (trener_id, zverenec_id) VALUES (?, ?)", (ja["id"], najdeni[0]["id"]))
            flash(f"Žiadosť je odoslaná. Výsledky zverenca {meno} uvidíš, keď ju potvrdí.")
        return redirect(url_for("zverenci"))
    if ja["rola"] == "admin":                    # administrátor vidí všetkých zverencov a ich trénerov
        zoznam = sql("""
            SELECT zverenec.id, zverenec.meno, trener.meno AS trener, trener_zverenec.potvrdene
            FROM pouzivatel AS zverenec
            LEFT JOIN trener_zverenec ON trener_zverenec.zverenec_id = zverenec.id
            LEFT JOIN pouzivatel AS trener ON trener.id = trener_zverenec.trener_id
            WHERE zverenec.rola = 'zverenec'
            ORDER BY zverenec.meno
        """)
    else:                                        # tréner len svojich zverencov
        zoznam = sql("""
            SELECT pouzivatel.id, pouzivatel.meno, trener_zverenec.potvrdene
            FROM trener_zverenec
            JOIN pouzivatel ON pouzivatel.id = trener_zverenec.zverenec_id
            WHERE trener_zverenec.trener_id = ?
            ORDER BY pouzivatel.meno
        """, (ja["id"],))
    return render_template("zverenci.html", zoznam=zoznam)


def vysledok_z_formulara():
    """Prečíta výsledok z formulára a skontroluje ho. Pri chybe ukáže správu a vráti None."""
    disciplina = request.form["disciplina"]
    cas = cas_na_sekundy(request.form["cas"])
    datum = request.form["datum"]
    if disciplina not in DISCIPLINY:
        flash("Vyber disciplínu zo zoznamu.")
        return None
    if cas is None:
        flash("Čas napíš ako 47.40 alebo 1:52.30.")
        return None
    if not datum:
        flash("Vyplň dátum pretekov.")
        return None
    return {"disciplina": disciplina, "cas": cas, "datum": datum, "preteky": request.form["preteky"].strip()}


def najdi_zverenca(zverenec_id, ja):
    """Nájde zverenca. Ak naň nemáš právo, zastaví stránku chybou 403, ak neexistuje, chybou 404."""
    if not moze_vidiet(ja, zverenec_id):
        abort(403)
    najdeni = sql("SELECT * FROM pouzivatel WHERE id = ? AND rola = 'zverenec'", (zverenec_id,))
    if not najdeni:
        abort(404)                               # 404 = taký zverenec neexistuje
    return najdeni[0]


@app.route("/zverenec/<int:zverenec_id>", methods=["GET", "POST"])
def zverenec(zverenec_id):
    ja = len_pre("zverenec", "trener", "admin")
    zaznam = najdi_zverenca(zverenec_id, ja)
    if request.method == "POST":                 # pridanie výsledku
        v = vysledok_z_formulara()
        if v:
            sql("INSERT INTO vysledok (zverenec_id, disciplina, cas, datum, preteky) VALUES (?, ?, ?, ?, ?)",
                (zverenec_id, v["disciplina"], v["cas"], v["datum"], v["preteky"]))
            flash("Výsledok je pridaný.")
        return redirect(url_for("zverenec", zverenec_id=zverenec_id))
    rekordy = sql("""
        SELECT disciplina, MIN(cas) AS najlepsi, datum, COUNT(*) AS pocet
        FROM vysledok
        WHERE zverenec_id = ?
        GROUP BY disciplina
        ORDER BY najlepsi
    """, (zverenec_id,))                         # osobný rekord = najlepší (najmenší) čas v každej disciplíne;
                                                 # pri jednom MIN dá SQLite datum z riadku s najlepším časom
    vysledky = sql("SELECT * FROM vysledok WHERE zverenec_id = ? ORDER BY datum DESC", (zverenec_id,))
    analyzy = sql("SELECT id, nazov, datum FROM analyza WHERE zverenec_id = ? ORDER BY id DESC", (zverenec_id,))
    merania = sql("SELECT * FROM meranie WHERE zverenec_id = ? ORDER BY datum DESC, id DESC", (zverenec_id,))
    return render_template("zverenec.html", zverenec=zaznam, rekordy=rekordy, vysledky=vysledky,
                           analyzy=analyzy, merania=merania, sposoby=SPOSOBY_MERANIA, discipliny=DISCIPLINY,
                           dnes=date.today().isoformat())


def najdi_vysledok(vysledok_id, ja):
    """Nájde výsledok. Ak neexistuje, zastaví stránku chybou 404, ak naň nemáš právo, chybou 403."""
    najdene = sql("SELECT * FROM vysledok WHERE id = ?", (vysledok_id,))
    if not najdene:
        abort(404)
    if not moze_vidiet(ja, najdene[0]["zverenec_id"]):
        abort(403)
    return najdene[0]


@app.route("/vysledok/<int:vysledok_id>", methods=["GET", "POST"])
def upravit_vysledok(vysledok_id):
    ja = len_pre("zverenec", "trener", "admin")
    vysledok = najdi_vysledok(vysledok_id, ja)
    if request.method == "POST":
        v = vysledok_z_formulara()
        if v:
            sql("UPDATE vysledok SET disciplina = ?, cas = ?, datum = ?, preteky = ? WHERE id = ?",
                (v["disciplina"], v["cas"], v["datum"], v["preteky"], vysledok_id))
            flash("Výsledok je upravený.")
            return redirect(url_for("zverenec", zverenec_id=vysledok["zverenec_id"]))
    return render_template("vysledok.html", vysledok=vysledok, discipliny=DISCIPLINY)


@app.route("/vysledok/<int:vysledok_id>/zmazat", methods=["POST"])
def zmazat_vysledok(vysledok_id):
    ja = len_pre("zverenec", "trener", "admin")
    vysledok = najdi_vysledok(vysledok_id, ja)
    sql("DELETE FROM vysledok WHERE id = ?", (vysledok_id,))
    flash("Výsledok je zmazaný.")
    return redirect(url_for("zverenec", zverenec_id=vysledok["zverenec_id"]))


# ---------- Import výsledkov z World Athletics ----------

def uz_je_v_appke(zverenec_id, v):
    """Je tento výsledok (disciplína, čas, dátum) u zverenca už uložený?"""
    return bool(sql("SELECT id FROM vysledok WHERE zverenec_id = ? AND disciplina = ? AND cas = ? AND datum = ?",
                    (zverenec_id, v["disciplina"], v["cas"], v["datum"])))


@app.route("/zverenec/<int:zverenec_id>/world-athletics", methods=["GET", "POST"])
def import_wa(zverenec_id):
    """Osobné rekordy a výsledky z profilu na World Athletics. Najprv ich ukáže, uloží len vybrané."""
    ja = len_pre("zverenec", "trener", "admin")
    zaznam = najdi_zverenca(zverenec_id, ja)
    if request.method == "POST":                             # uloženie výsledkov, ktoré používateľ zaškrtol
        pridane = 0
        for riadok in request.form.getlist("vybrane"):       # každý riadok: disciplína|čas|dátum|preteky
            casti = riadok.split("|", 3)
            if len(casti) != 4:
                continue
            v = {"disciplina": casti[0], "cas": cas_na_sekundy(casti[1]), "datum": casti[2], "preteky": casti[3]}
            if v["disciplina"] not in DISCIPLINY or v["cas"] is None or datum_z_textu(v["datum"]) is None:
                continue                                     # rovnaká kontrola ako pri ručnom zadaní
            if uz_je_v_appke(zverenec_id, v):
                continue
            sql("INSERT INTO vysledok (zverenec_id, disciplina, cas, datum, preteky) VALUES (?, ?, ?, ?, ?)",
                (zverenec_id, v["disciplina"], v["cas"], v["datum"], v["preteky"]))
            pridane += 1
        flash(f"Z World Athletics pribudlo výsledkov: {pridane}.")
        return redirect(url_for("zverenec", zverenec_id=zverenec_id))
    adresa = request.args.get("profil", "").strip()         # z adresy /zverenec/3/world-athletics?profil=...
    meno, na_import, vynechane = "", [], []
    if adresa:
        cislo = cislo_atleta(adresa)
        if cislo is None:
            flash("Vlož adresu profilu z worldathletics.org alebo číslo atléta, napríklad 15197600.")
        else:
            try:
                meno, na_import, vynechane = vysledky(udaje_atleta(cislo))
            except ChybaWA as chyba:
                flash(str(chyba))
    return nahlad_wa(zaznam, adresa, meno, na_import, vynechane)


@app.route("/zverenec/<int:zverenec_id>/world-athletics/subor", methods=["POST"])
def import_wa_subor(zverenec_id):
    """Záloha, keď appka stránku World Athletics stiahnuť nemôže: profil uložený z prehliadača ako súbor HTML."""
    ja = len_pre("zverenec", "trener", "admin")
    zaznam = najdi_zverenca(zverenec_id, ja)
    meno, na_import, vynechane = "", [], []
    try:
        html = request.files["stranka"].read().decode("utf-8", errors="replace")
        meno, na_import, vynechane = vysledky(udaje_zo_stranky(html))
    except (KeyError, ChybaWA):
        flash("V súbore nie sú údaje z profilu World Athletics. Ulož stránku profilu ako „Webová stránka, úplná“ "
              "alebo „HTML“.")
    return nahlad_wa(zaznam, "", meno, na_import, vynechane)


def nahlad_wa(zverenec, adresa, meno, na_import, vynechane):
    """Stránka s výsledkami z World Athletics; pri každom označí, či už je v appke."""
    for v in na_import:
        v["uz_je"] = uz_je_v_appke(zverenec["id"], v)
    return render_template("world_athletics.html", zverenec=zverenec, adresa=adresa, meno=meno,
                           na_import=na_import, vynechane=vynechane)


# ---------- Grafy výkonnosti ----------

@app.route("/graf/<int:zverenec_id>")
def graf(zverenec_id):
    """Ako sa menil čas zverenca v jednej disciplíne. Graf nakreslí knižnica matplotlib ako obrázok PNG."""
    ja = len_pre("zverenec", "trener", "admin")
    najdi_zverenca(zverenec_id, ja)
    disciplina = request.args.get("disciplina", "")         # z adresy /graf/3?disciplina=400 m
    vysledky = sql("SELECT datum, cas FROM vysledok WHERE zverenec_id = ? AND disciplina = ? ORDER BY datum",
                   (zverenec_id, disciplina))
    if not vysledky:
        abort(404)
    datumy = [date.fromisoformat(v["datum"]) for v in vysledky]
    casy = [v["cas"] for v in vysledky]
    obrazok = Figure(figsize=(6, 3))                        # obrázok 6 × 3 palce
    osi = obrazok.subplots()                                # do osí sa kreslí
    osi.plot(datumy, casy, marker="o", markersize=5, linewidth=2.2, color="#E5FF42")   # limetková ako tlačidlá appky
    osi.axhline(min(casy), linestyle=(0, (4, 4)), linewidth=1, color="#DABA89",
                label=f"osobný rekord {sekundy_na_cas(min(casy))}")
    if max(casy) - min(casy) < 0.2:                         # časy skoro rovnaké: os aspoň ±0,1 s, inak by sa
        osi.set_ylim(min(casy) - 0.1, max(casy) + 0.1)      # popisy opakovali (7.22, 7.22, 7.22…)
    if min(datumy) == max(datumy):                          # všetky výsledky v jeden deň: ukáž týždeň okolo
        osi.set_xlim(min(datumy) - timedelta(days=3), max(datumy) + timedelta(days=3))
    osi.invert_yaxis()                                      # rýchlejší čas je hore
    osi.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 5, 10]))   # popisy po 0.05, 0.1, 0.2… s
    osi.yaxis.set_major_formatter(lambda sekundy, poradie: sekundy_na_cas(sekundy))   # 112.3 → 1:52.30
    osi.xaxis.set_major_formatter(lambda x, poradie: datum_sk(num2date(x).date().isoformat()))   # 14. 6. 2026
    for strana in ("top", "right"):                         # moderný vzhľad: bez horného a pravého okraja
        osi.spines[strana].set_visible(False)
    for strana in ("left", "bottom"):
        osi.spines[strana].set_color("#46604F")               # tlmená čiara na tmavom paneli
    osi.tick_params(colors="#AEBBB3", labelsize=8, length=0)  # svetlosivé popisy, panel je tmavý
    osi.grid(axis="y", color="#F5F5F1", alpha=0.1)         # len vodorovné čiary
    osi.legend(frameon=False, fontsize=8, labelcolor="#AEBBB3")
    obrazok.autofmt_xdate()                                 # dátumy na osi x šikmo, aby sa neprekrývali
    subor = io.BytesIO()                                    # „súbor“ v pamäti, nie na disku
    obrazok.savefig(subor, format="png", dpi=160, bbox_inches="tight", transparent=True)   # ostrý, priehľadné pozadie
    return Response(subor.getvalue(), mimetype="image/png")


# ---------- Kalendár tréningov ----------

def datum_z_textu(text):
    """'2026-11-24' → dátum. Keď text nie je platný dátum, vráti None."""
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


@app.route("/kalendar/<int:zverenec_id>", methods=["GET", "POST"])
def kalendar(zverenec_id):
    ja = len_pre("zverenec", "trener", "admin")
    zaznam = najdi_zverenca(zverenec_id, ja)
    if request.method == "POST":                            # nový tréning
        datum = datum_z_textu(request.form["datum"])
        text = request.form["text"].strip()
        if datum is None or not text:
            flash("Vyplň dátum a čo sa má odbehať.")
            return redirect(url_for("kalendar", zverenec_id=zverenec_id))
        if ja["id"] == zverenec_id:                         # zverenec si zapisuje, čo odbehal
            sql("INSERT INTO trening (zverenec_id, zadal_id, datum, zapis, splnene) VALUES (?, ?, ?, ?, 1)",
                (zverenec_id, ja["id"], datum.isoformat(), text))
            flash("Tréning je zapísaný.")
        else:                                               # tréner (alebo administrátor) plánuje
            sql("INSERT INTO trening (zverenec_id, zadal_id, datum, plan) VALUES (?, ?, ?, ?)",
                (zverenec_id, ja["id"], datum.isoformat(), text))
            flash("Tréning je naplánovaný.")
        return redirect(url_for("kalendar", zverenec_id=zverenec_id, rok=datum.year, mesiac=datum.month))

    dnes = date.today()
    rok = request.args.get("rok", dnes.year, type=int)          # z adresy /kalendar/3?rok=2026&mesiac=11
    mesiac = request.args.get("mesiac", dnes.month, type=int)
    if not 1 <= mesiac <= 12 or not 2000 <= rok <= 2100:
        rok, mesiac = dnes.year, dnes.month
    tyzdne = calendar.Calendar().monthdatescalendar(rok, mesiac)   # týždne mesiaca, každý od pondelka po nedeľu
    treningy = sql("SELECT * FROM trening WHERE zverenec_id = ? AND datum BETWEEN ? AND ? ORDER BY datum, id",
                   (zverenec_id, tyzdne[0][0].isoformat(), tyzdne[-1][-1].isoformat()))
    podla_dna = {}                                          # dátum → tréningy v ten deň
    for t in treningy:
        podla_dna.setdefault(t["datum"], []).append(t)
    v_mesiaci = [t for t in treningy if t["datum"].startswith(f"{rok}-{mesiac:02d}")]   # bez dní susedných mesiacov
    naplanovane = [t for t in v_mesiaci if t["plan"]]
    splnene = [t for t in naplanovane if t["splnene"] == 1]
    predosly = date(rok, mesiac, 1) - timedelta(days=1)    # posledný deň predošlého mesiaca
    dalsi = date(rok, mesiac, 28) + timedelta(days=4)      # 28. + 4 dni je už určite ďalší mesiac
    return render_template("kalendar.html", zverenec=zaznam, tyzdne=tyzdne, podla_dna=podla_dna, rok=rok,
                           mesiac=mesiac, nazov_mesiaca=MESIACE[mesiac], predosly=predosly, dalsi=dalsi, dnes=dnes,
                           v_mesiaci=v_mesiaci, naplanovane=len(naplanovane), splnene=len(splnene))


def najdi_trening(trening_id, ja):
    """Nájde tréning. Ak neexistuje, zastaví stránku chybou 404, ak naň nemáš právo, chybou 403."""
    najdene = sql("SELECT * FROM trening WHERE id = ?", (trening_id,))
    if not najdene:
        abort(404)
    if not moze_vidiet(ja, najdene[0]["zverenec_id"]):
        abort(403)
    return najdene[0]


def do_kalendara(t):
    """Presmeruje na mesiac v kalendári, v ktorom je tréning t (dátum 2026-11-24 → rok 2026, mesiac 11)."""
    return redirect(url_for("kalendar", zverenec_id=t["zverenec_id"], rok=int(t["datum"][:4]),
                            mesiac=int(t["datum"][5:7])))


@app.route("/trening/<int:trening_id>", methods=["GET", "POST"])
def trening(trening_id):
    ja = len_pre("zverenec", "trener", "admin")
    t = najdi_trening(trening_id, ja)
    if request.method == "POST":
        if ja["id"] == t["zverenec_id"]:                    # zverenec zapíše, ako tréning splnil
            splnene = {"1": 1, "0": 0}.get(request.form.get("splnene"))   # nič nevybral = None
            sql("UPDATE trening SET splnene = ?, zapis = ? WHERE id = ?",
                (splnene, request.form["zapis"].strip(), trening_id))
            flash("Zápis je uložený.")
        else:                                               # tréner mení plán
            if not t["plan"]:
                abort(403)                                  # zápis, ktorý si zverenec urobil sám, tréner nemení
            datum = datum_z_textu(request.form["datum"])
            plan = request.form["plan"].strip()
            if datum is None or not plan:
                flash("Vyplň dátum a plán tréningu.")
                return redirect(url_for("trening", trening_id=trening_id))
            sql("UPDATE trening SET datum = ?, plan = ? WHERE id = ?", (datum.isoformat(), plan, trening_id))
            flash("Plán je upravený.")
        return do_kalendara(najdi_trening(trening_id, ja))   # znova načítaný, dátum sa mohol zmeniť
    zadal = sql("SELECT meno FROM pouzivatel WHERE id = ?", (t["zadal_id"],))
    return render_template("trening.html", t=t, zadal=zadal[0]["meno"] if zadal else "–")


@app.route("/trening/<int:trening_id>/zmazat", methods=["POST"])
def zmazat_trening(trening_id):
    ja = len_pre("zverenec", "trener", "admin")
    t = najdi_trening(trening_id, ja)
    if ja["id"] != t["zadal_id"] and ja["rola"] != "admin":
        abort(403)                                          # zmazať ho môže len ten, kto ho zadal
    sql("DELETE FROM trening WHERE id = ?", (trening_id,))
    flash("Tréning je zmazaný.")
    return do_kalendara(t)


# ---------- Analýza videa ----------

def zverenci_pre(ja):
    """Komu smie prihlásený nahrať video: zverenec sebe, tréner potvrdeným zverencom, administrátor všetkým."""
    if ja["rola"] == "zverenec":
        return [ja]
    if ja["rola"] == "trener":
        return sql("""
            SELECT pouzivatel.*
            FROM trener_zverenec
            JOIN pouzivatel ON pouzivatel.id = trener_zverenec.zverenec_id
            WHERE trener_zverenec.trener_id = ? AND trener_zverenec.potvrdene = 1
            ORDER BY pouzivatel.meno
        """, (ja["id"],))
    return sql("SELECT * FROM pouzivatel WHERE rola = 'zverenec' ORDER BY meno")


@app.route("/video", methods=["GET", "POST"])
def video():
    ja = len_pre("zverenec", "trener", "admin")
    if request.method == "POST":
        subor = request.files.get("video")
        zverenec_id = int(request.form["zverenec_id"])
        vyska_cm = request.form["vyska_cm"].strip()
        fps = request.form["fps"].strip()
        disciplina = request.form["disciplina"]          # šprint alebo niektorá prekážková disciplína
        pripona = os.path.splitext(subor.filename)[1].lower() if subor else ""   # napr. ".mp4"
        if not moze_vidiet(ja, zverenec_id):
            abort(403)
        if pripona not in PRIPONY:
            flash("Vyber video (mp4, mov, avi, webm…).")
        elif not vyska_cm.isdigit() or not 100 <= int(vyska_cm) <= 230:
            flash("Výšku bežca napíš v centimetroch, napríklad 182.")
        elif disciplina != "šprint" and disciplina not in DISCIPLINY_PREKAZKY:
            flash("Vyber disciplínu zo zoznamu.")
        elif fps and not fps.isdigit():
            flash("Fps napíš ako celé číslo, napríklad 240, alebo políčko nechaj prázdne.")
        else:
            kod = uuid.uuid4().hex[:12]                      # náhodný názov, aby sa súbory neprepísali
            os.makedirs(VIDEA, exist_ok=True)
            cesta = os.path.join(VIDEA, kod + pripona)
            subor.save(cesta)
            try:
                vysledok = analyzuj_video(cesta, int(fps) if fps else None, int(vyska_cm), ANALYZY, kod, disciplina)
            except Exception as chyba:                       # napríklad bežca na videu nenašiel
                os.remove(cesta)
                flash(f"Analýza sa nepodarila: {chyba}")
                return redirect(url_for("video"))
            sql("INSERT INTO analyza (zverenec_id, kod, nazov, vysledok) VALUES (?, ?, ?, ?)",
                (zverenec_id, kod, subor.filename, json.dumps(vysledok)))   # výsledok uložíme ako JSON text
            analyza_id = sql("SELECT id FROM analyza WHERE kod = ?", (kod,))[0]["id"]
            return redirect(url_for("analyza", analyza_id=analyza_id))
    return render_template("video.html", zverenci=zverenci_pre(ja), prekazky=DISCIPLINY_PREKAZKY)


def najdi_analyzu(analyza_id, ja):
    """Nájde analýzu. Ak neexistuje, zastaví stránku chybou 404, ak naň nemáš právo, chybou 403."""
    najdene = sql("SELECT * FROM analyza WHERE id = ?", (analyza_id,))
    if not najdene:
        abort(404)
    if not moze_vidiet(ja, najdene[0]["zverenec_id"]):
        abort(403)
    return najdene[0]


@app.route("/analyza/<int:analyza_id>")
def analyza(analyza_id):
    ja = len_pre("zverenec", "trener", "admin")
    zaznam = najdi_analyzu(analyza_id, ja)
    vysledok = json.loads(zaznam["vysledok"])          # JSON text späť na slovník
    zverenec = sql("SELECT * FROM pouzivatel WHERE id = ?", (zaznam["zverenec_id"],))[0]
    return render_template("analyza.html", analyza=zaznam, zverenec=zverenec, v=vysledok,
                           hodnotenie=ohodnot(vysledok["priemer"]))


@app.route("/snimka/<int:analyza_id>/<int:cislo>")
def snimka(analyza_id, cislo):
    """Obrázok dopadu s kostrou. Dostane ho len ten, kto smie vidieť analýzu."""
    ja = len_pre("zverenec", "trener", "admin")
    zaznam = najdi_analyzu(analyza_id, ja)
    return send_from_directory(ANALYZY, f"{zaznam['kod']}_{cislo}.jpg")


# ---------- Stopky s virtuálnou fotobunkou ----------

SPOSOBY_MERANIA = {"kamera": "živé stopky s kamerou", "video": "z nahraného videa"}


@app.route("/stopky", methods=["GET", "POST"])
def stopky():
    """Živé stopky s kamerou. Meria JavaScript v prehliadači (static/stopky.js), server len uloží výsledok."""
    ja = len_pre("zverenec", "trener", "admin")
    if request.method == "POST":                     # uloženie merania (zo živých stopiek aj z videa)
        zverenec_id = int(request.form["zverenec_id"])
        if not moze_vidiet(ja, zverenec_id):
            abort(403)
        cas = cas_na_sekundy(request.form["cas"])
        usek = request.form["usek"].strip()
        sposob = request.form.get("sposob", "kamera")
        if cas is None or not usek or sposob not in SPOSOBY_MERANIA:
            flash("Napíš úsek (napríklad 30 m z polovysokého štartu) a čas.")
        else:
            sql("INSERT INTO meranie (zverenec_id, usek, cas, sposob) VALUES (?, ?, ?, ?)",
                (zverenec_id, usek, cas, sposob))
            flash("Meranie je uložené.")
            return redirect(url_for("zverenec", zverenec_id=zverenec_id))
        return redirect(url_for("stopky"))
    return render_template("stopky.html", zverenci=zverenci_pre(ja))


@app.route("/stopky/video", methods=["GET", "POST"])
def stopky_video():
    """Fotobunka z nahraného videa: OpenCV nájde snímky, na ktorých bežec pretne čiaru (stopky.py)."""
    ja = len_pre("zverenec", "trener", "admin")
    vysledok = None
    if request.method == "POST":
        subor = request.files.get("video")
        pripona = os.path.splitext(subor.filename)[1].lower() if subor else ""
        fps = request.form.get("fps", "").strip()
        try:
            ciary = [float(request.form["ciara1"]) / 100]                 # poloha čiary v % šírky obrazu
            if request.form.get("pocet") == "2":
                ciary = [float(request.form["ciara2"]) / 100] + ciary     # štartová čiara je prvá, cieľová druhá
            vzdialenost = float(request.form.get("vzdialenost", "").replace(",", ".") or 0)
        except ValueError:
            ciary, vzdialenost = [], 0
        if pripona not in PRIPONY:
            flash("Vyber video (mp4, mov, avi, webm…).")
        elif not ciary or not all(0 <= c <= 1 for c in ciary):
            flash("Polohu čiary zadaj v percentách šírky obrazu (0 až 100).")
        elif fps and not fps.isdigit():
            flash("Fps napíš ako celé číslo, napríklad 240, alebo políčko nechaj prázdne.")
        else:
            os.makedirs(VIDEA, exist_ok=True)
            cesta = os.path.join(VIDEA, "stopky_" + uuid.uuid4().hex[:12] + pripona)
            subor.save(cesta)
            try:
                vysledok = zmeraj_video(cesta, ciary, int(fps) if fps else None, s_obrazkami=True)
            except Exception as chyba:
                flash(f"Meranie sa nepodarilo: {chyba}")
            finally:
                os.remove(cesta)                     # video už netreba, výsledok ukážeme hneď
            if vysledok:
                for ciara in vysledok["ciary"]:      # obrázok fotofinišu priamo do stránky (data URL, base64)
                    if "obrazok" in ciara:
                        ciara["obrazok"] = base64.b64encode(ciara["obrazok"]).decode()
                vysledok["usek_cas"] = cas_useku(vysledok)
                if vysledok["usek_cas"] and vzdialenost > 0:
                    vysledok["rychlost"] = round(vzdialenost / vysledok["usek_cas"], 2)
                vysledok["vzdialenost"] = vzdialenost
    return render_template("stopky_video.html", zverenci=zverenci_pre(ja), v=vysledok)


@app.route("/meranie/<int:meranie_id>/zmazat", methods=["POST"])
def zmazat_meranie(meranie_id):
    ja = len_pre("zverenec", "trener", "admin")
    najdene = sql("SELECT * FROM meranie WHERE id = ?", (meranie_id,))
    if not najdene:
        abort(404)
    if not moze_vidiet(ja, najdene[0]["zverenec_id"]):
        abort(403)
    sql("DELETE FROM meranie WHERE id = ?", (meranie_id,))
    flash("Meranie je zmazané.")
    return redirect(url_for("zverenec", zverenec_id=najdene[0]["zverenec_id"]))


# ---------- Administrátor ----------

@app.route("/admin", methods=["GET", "POST"])
def admin():
    ja = len_pre("admin")                        # len administrátor
    if request.method == "POST":                 # administrátor zmenil niekomu rolu
        pouzivatel_id = int(request.form["pouzivatel_id"])
        rola = request.form["rola"]
        if pouzivatel_id == ja["id"]:
            flash("Vlastnú rolu si zmeniť nemôžeš.")  # aby appka neostala bez administrátora
        elif rola in ROLY:
            sql("UPDATE pouzivatel SET rola = ? WHERE id = ?", (rola, pouzivatel_id))
            if rola != "zverenec":               # kto už nie je zverenec, nemá trénera
                sql("DELETE FROM trener_zverenec WHERE zverenec_id = ?", (pouzivatel_id,))
            if rola != "trener":                 # kto už nie je tréner, nemá zverencov
                sql("DELETE FROM trener_zverenec WHERE trener_id = ?", (pouzivatel_id,))
            flash("Rola je zmenená.")
    pouzivatelia = sql("SELECT * FROM pouzivatel ORDER BY meno")
    return render_template("admin.html", pouzivatelia=pouzivatelia)


@app.route("/admin/zaloha")
def zaloha():
    """Administrátor si stiahne kópiu databázy (videá zálohuje na serveri skript zalohuj.py)."""
    len_pre("admin")
    with tempfile.TemporaryDirectory() as priecinok:     # dočasný priečinok, po stiahnutí sa zmaže
        cesta = os.path.join(priecinok, "kopia.db")
        kopia_databazy(cesta)
        with open(cesta, "rb") as subor:
            obsah = subor.read()
    return send_file(io.BytesIO(obsah), as_attachment=True, mimetype="application/vnd.sqlite3",
                     download_name=f"atletcoach_{date.today().isoformat()}.db")


@app.errorhandler(403)
def zakazane(chyba):
    return render_template("403.html"), 403


@app.errorhandler(404)
def nenajdene(chyba):
    return render_template("404.html"), 404


@app.errorhandler(413)
def prilis_velke(chyba):
    flash("Video je príliš veľké, najviac 500 MB.")
    return redirect(url_for("video"))


if __name__ == "__main__":
    app.run(debug=True, port=5001)       # vývojový server len na tomto počítači; na serveri sa spúšťa wsgi.py
