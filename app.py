# AtletCoach – hlavný súbor appky. Spustíš ho príkazom: python app.py
import os

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from databaza import sql, vytvor_tabulky

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "len-na-skusanie")  # kľúč, ktorým sa podpisuje cookie s prihlásením

# 4 úrovne prístupu: neprihlásený (nemá účet ani session) a tieto tri roly
ROLY = {"zverenec": "Zverenec", "trener": "Tréner", "admin": "Administrátor"}

vytvor_tabulky()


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


@app.context_processor
def do_kazdej_sablony():
    """Tieto premenné dostane každá šablóna: ja = prihlásený používateľ, roly = názvy rolí."""
    return {"ja": prihlaseny(), "roly": ROLY}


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


@app.route("/profil")
def profil():
    len_pre("zverenec", "trener", "admin")       # každý prihlásený
    return render_template("profil.html")


@app.route("/zverenci")
def zverenci():
    len_pre("trener", "admin")                   # len tréner a administrátor
    return render_template("zverenci.html")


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
            flash("Rola je zmenená.")
    pouzivatelia = sql("SELECT * FROM pouzivatel ORDER BY meno")
    return render_template("admin.html", pouzivatelia=pouzivatelia)


@app.errorhandler(403)
def zakazane(chyba):
    return render_template("403.html"), 403


if __name__ == "__main__":
    app.run(debug=True, port=5001)
