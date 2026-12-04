# Spustenie appky na serveri (namiesto vývojového servera z app.py):
#
#   gunicorn --bind 0.0.0.0:8000 --workers 1 --threads 4 --timeout 600 wsgi:app
#
# gunicorn je server pre produkciu: obsluhuje viac požiadaviek naraz (4 vlákna) a nemá ladiaci režim.
# Jeden proces (workers 1) stačí a analýza videa môže trvať aj minúty (timeout 600 s).
# Pred appkou je reverzná proxy Caddy, ktorá zabezpečí HTTPS. ProxyFix appke povie, že pôvodná požiadavka
# prišla cez https a z akej adresy (inak by appka videla len proxy).
from werkzeug.middleware.proxy_fix import ProxyFix

from app import app

if app.secret_key == "len-na-skusanie":   # tento kľúč je verejne na GitHube, s ním by sa dalo sfalšovať prihlásenie
    raise RuntimeError("Na serveri nastav premennú SECRET_KEY na náhodný kľúč (pozri README, kapitola Nasadenie).")
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
