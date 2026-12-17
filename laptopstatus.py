# Mini-httpserver til oversigt over brug af skolens bærbare

import csv, html, os, base64
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

KODEORD = "skift til eget kodeord"            # Kodeord til at åbne siden - bruger er "admin"
TOKEN = "skift til eget token"       # Token sat i checkin.ps1 som køres på laptops skal matche denne værdi

FIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "laptops.csv")
PORT = 8080             
DAGE_KRITISK = 60       # antal dage siden sidste checkin der udløser advarsel
DAGE_ALARM = 90         # antal dage siden sidste checkin der udløser alarm  

FELTER = ["navn", "note", "sidst_brugt", "sidst_tilset"]    # CSV'ens kolonner

CSS = """
<style>
  body { font-family: system-ui, sans-serif; margin: 2rem; background: #f6f7f9; color: #222; }
  h1 { font-size: 1.4rem; }
  table { border-collapse: collapse; background: white; box-shadow: 0 1px 3px rgba(0,0,0,.1); border-radius: 5px; overflow: hidden; }
  th, td { padding: .5rem 1rem; text-align: left; vertical-align: middle; border-bottom: 1px solid #e3e5e8; }
  th { background: #2d4a6b; color: white; }
  th a { color: white; }
  tr:hover td { background: #eef3f8; }
  button { padding: .3rem .8rem; border: 0; border-radius: 4px; background: #2d7a4b; color: white; cursor: pointer; }
  button:hover { background: #24633d; }
  button.slet { background: #b3261e; }
  button.slet:hover { background: #8c1d17; }
  form { margin: 0; }
</style>
"""


def laes():
    try:
        with open(FIL, newline="", encoding="utf-8") as f:
            return {r["navn"]: r for r in csv.DictReader(f)}
    except FileNotFoundError:
        return {}


def gem(data):
    with open(FIL + ".tmp", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FELTER)
        w.writeheader()
        w.writerows(sorted(data.values(), key=lambda r: r["navn"]))
    os.replace(FIL + ".tmp", FIL)   # filen bliver aldrig halvt skrevet


def opdater(felt, navn):
    data = laes()
    r = data.setdefault(navn, {"navn": navn, "sidst_brugt": "", "sidst_tilset": ""})
    r[felt] = datetime.now().strftime("%Y-%m-%d %H:%M")
    gem(data)


def dage_siden_sidst(sidst_dato):
    if not sidst_dato: return '–'
    antal_dage = (datetime.now() - datetime.strptime(sidst_dato, '%Y-%m-%d %H:%M')).days
    if antal_dage > DAGE_ALARM:
        return str(f"<span style='color:red;'>{antal_dage}</span>")
    if antal_dage > DAGE_KRITISK:
        return str(f"<span style='color:orange;'>{antal_dage}</span>")
    return str(antal_dage)


# Kolonneoverskrifter: (sorteringsnøgle, tekst)
KOLONNER = [("navn", "Maskine"), ("note", "Note"),
            ("sidst_brugt", "Dato for sidste checkin"), ("sidst_tilset", "Dato for sidste tilsyn"),
            ("dage_brugt", "Dage uden checkin"), ("dage_tilset", "Dage uden tilsyn")]
SORTERINGER = [k for k, _ in KOLONNER]


def sorter(raekker, sort, desc):
    # "Dage uden ..." er omvendt af datoen: færrest dage = nyeste dato
    if sort.startswith("dage_"):
        felt = "sidst_" + sort[5:]
        desc = not desc
    else:
        felt = sort
    noegle = lambda r: (r.get(felt) or "").lower()
    med = sorted((r for r in raekker if r.get(felt)), key=noegle, reverse=desc)
    uden = sorted((r for r in raekker if not r.get(felt)), key=lambda r: r["navn"])
    return med + uden       # tomme felter altid nederst


def overskrift(noegle, tekst, sort, desc):
    # Første klik sorterer stigende; klik igen på samme kolonne vender rækkefølgen
    href = f"/?sort={noegle}"
    if noegle == sort and not desc:
        href += "&desc=1"
    return f"<th><a href='{href}'>{tekst}</a></th>"


def saet_note(navn, note):
    data = laes()
    if navn in data:
        data[navn]["note"] = note.strip()
        gem(data)


def slet(navn):
    data = laes()
    if data.pop(navn, None) is not None: # Gem kun hvis navnet fandtes
        gem(data)


class HttpHandler(BaseHTTPRequestHandler):
    
    timeout = 10   # opgiv en forbindelse efter 10 sekunder


    def logget_ind(self):
        forventet = "Basic " + base64.b64encode(f"admin:{KODEORD}".encode()).decode()
        if self.headers.get("Authorization") == forventet:
            return True
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Laptop status"')
        self.end_headers()
        return False

    
    def do_POST(self):
        data = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
        navn = data.get("navn", [""])[0].strip().upper()

        if self.path != "/checkin" and not self.logget_ind():
            return
            
        if not navn:
            return self.send_error(400)
        
        if self.path == "/checkin":     # endpoint til laptop checkin
            if data.get("token", [""])[0] != TOKEN:
                return self.send_error(403)
            opdater("sidst_brugt", navn)
            self.send_response(204)
            self.end_headers()
        
        elif self.path == "/tilset":    # endpoint for Tilset knap
            opdater("sidst_tilset", navn)
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()
        
        elif self.path == "/note":  # endpoint for at sætte note
            saet_note(navn, data.get("note", [""])[0])
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()
        
        elif self.path == "/slet":  # endpoint for at slette laptop
            slet(navn)
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()
        
        else:
            self.send_error(404)


    def do_GET(self):
        
        url = urlparse(self.path)
        
        if url.path == "/favicon.ico":
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "favicon.ico"), "rb") as f:
                ikon = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "image/x-icon")   # "image/png" hvis vi skifter til PNG
            self.end_headers()
            return self.wfile.write(ikon)  
        
        if not self.logget_ind():
            return      
        
        if url.path != "/":
            return self.send_error(404)
        q = parse_qs(url.query)
        sort = q.get("sort", ["navn"])[0]
        if sort not in SORTERINGER:
            sort = "navn"
        desc = q.get("desc", ["0"])[0] == "1"
        raekker = sorter(laes().values(), sort, desc)
        tr = "".join(
            f"<tr><td><form method=post action=/slet onsubmit=\"return confirm('Slet {html.escape(r['navn'])}?')\">"
                f"<input type=hidden name=navn value='{html.escape(r['navn'])}'>"
                f"<button class=slet>Slet</button></form></td>"
            f"<td>{html.escape(r['navn'])}</td>"
            f"<td><form method=post action=/note>"
                f"<input type=hidden name=navn value='{html.escape(r['navn'])}'>"
                f"<input name=note value='{html.escape(r.get('note', ''))}' placeholder=''>"
            f"</form></td>"
            f"<td>{r['sidst_brugt'] or '–'}</td>"
            f"<td>{r['sidst_tilset'] or '–'}</td>"
            f"<td>{(dage_siden_sidst(r['sidst_brugt']))}</td>"
            f"<td>{(dage_siden_sidst(r['sidst_tilset']))}</td>"
            f"<td><form method=post action=/tilset>"
            f"<input type=hidden name=navn value='{html.escape(r['navn'])}'>"
            f"<button>Tilset</button></form></td></tr>"
            for r in raekker)
        
        side = ("<meta charset=utf-8><title>Laptop status</title>" + CSS +
                # "<h1>Bærbare computere</h1>"
                "<table>"
                "<tr>"
                "<th></th>"
                + "".join(overskrift(k, tekst, sort, desc) for k, tekst in KOLONNER) +
                "<th></th>"
                "</tr>"
                + tr + "</table>")
        
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(side.encode())


class Server(HTTPServer):
    request_queue_size = 200   # 200 samtidige indmeldinger burde være rigeligt til formålet


Server(("", PORT), HttpHandler).serve_forever()