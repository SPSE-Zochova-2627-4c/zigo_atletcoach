# AtletCoach – hlavný súbor appky. Spustíš ho príkazom: python app.py
import os
from datetime import date

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from casy import DISCIPLINY, cas_na_sekundy, datum_sk, sekundy_na_cas
from databaza import sql, vytvor_tabulky

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "len-na-skusanie")  # kľúč, ktorým sa podpisuje cookie s prihlásením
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


@app.route("/prihlasenie", methods=["GET", "POST"])
def prihlasenie():
    if request.method == "POST":
        riadky = sql("SELECT * FROM pouzivatel WHERE meno = ?", (request.form["meno"].strip(),))
        if riadky and check_password_hash(riadky[0]["heslo_hash"], request.form["heslo"]):
            session["pouzivatel_id"] = riadky[0]["id"]  # appka si zapamätá, kto je prihlásený
            flash("Si prihlásený.")
            return redirect(url_for("domov"))
        flash("Zlé meno alebo heslo.")
    return render_template("prihlasenie.html")


@app.route("/odhlasenie")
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


@app.route("/zverenec/<int:zverenec_id>", methods=["GET", "POST"])
def zverenec(zverenec_id):
    ja = len_pre("zverenec", "trener", "admin")
    if not moze_vidiet(ja, zverenec_id):
        abort(403)
    najdeni = sql("SELECT * FROM pouzivatel WHERE id = ? AND rola = 'zverenec'", (zverenec_id,))
    if not najdeni:
        abort(404)                               # 404 = taký zverenec neexistuje
    if request.method == "POST":                 # pridanie výsledku
        v = vysledok_z_formulara()
        if v:
            sql("INSERT INTO vysledok (zverenec_id, disciplina, cas, datum, preteky) VALUES (?, ?, ?, ?, ?)",
                (zverenec_id, v["disciplina"], v["cas"], v["datum"], v["preteky"]))
            flash("Výsledok je pridaný.")
        return redirect(url_for("zverenec", zverenec_id=zverenec_id))
    rekordy = sql("""
        SELECT disciplina, MIN(cas) AS najlepsi
        FROM vysledok
        WHERE zverenec_id = ?
        GROUP BY disciplina
        ORDER BY najlepsi
    """, (zverenec_id,))                         # osobný rekord = najlepší (najmenší) čas v každej disciplíne
    vysledky = sql("SELECT * FROM vysledok WHERE zverenec_id = ? ORDER BY datum DESC", (zverenec_id,))
    return render_template("zverenec.html", zverenec=najdeni[0], rekordy=rekordy, vysledky=vysledky,
                           discipliny=DISCIPLINY, dnes=date.today().isoformat())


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


@app.errorhandler(403)
def zakazane(chyba):
    return render_template("403.html"), 403


@app.errorhandler(404)
def nenajdene(chyba):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True, port=5001)
