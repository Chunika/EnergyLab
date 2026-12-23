"""EnergyLab local-only HTTP API, backed by SQLite; no external dependencies."""
import argparse
import csv
import io
import json
import sqlite3
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from energy import DEMO_DEVICES, DEFAULT_SETTINGS, device_data, settings_data, summarize

ROOT = Path(__file__).resolve().parent
STATIC = {"/": ("index.html", "text/html; charset=utf-8"), "/style.css": ("style.css", "text/css; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"), "/favicon.svg": ("favicon.svg", "image/svg+xml")}

@contextmanager
def connect(db):
    connection = sqlite3.connect(db, timeout=5)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()

def init_db(db):
    with connect(db) as con:
        con.execute("CREATE TABLE IF NOT EXISTS devices (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL, watts REAL NOT NULL, hours REAL NOT NULL, quantity INTEGER NOT NULL, reduction REAL NOT NULL)")
        con.execute("CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK(id=1), rate REAL NOT NULL, alternate_rate REAL NOT NULL, fixed_fee REAL NOT NULL, alternate_fee REAL NOT NULL, days INTEGER NOT NULL)")
        if con.execute("SELECT id FROM settings WHERE id=1").fetchone() is None:
            con.execute("INSERT INTO settings VALUES (1,:rate,:alternate_rate,:fixed_fee,:alternate_fee,:days)", DEFAULT_SETTINGS)
            con.executemany("INSERT INTO devices(name,category,watts,hours,quantity,reduction) VALUES (:name,:category,:watts,:hours,:quantity,:reduction)", DEMO_DEVICES)

def state(con):
    settings = dict(con.execute("SELECT rate,alternate_rate,fixed_fee,alternate_fee,days FROM settings WHERE id=1").fetchone())
    devices = [dict(x) for x in con.execute("SELECT * FROM devices ORDER BY id")]
    return dict(settings=settings, summary=summarize(devices, settings))

def csv_text(snapshot):
    s, v = snapshot["settings"], snapshot["summary"]
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["Device", "Category", "Power (W)", "Hours/day", "Quantity", "Reduction (%)",
                     "Monthly kWh", "Monthly energy cost (EUR)", "Annual kWh", "Annual energy cost (EUR)"])
    def safe(string):
        return "'" + string if string.lstrip().startswith(("=", "+", "-", "@")) else string
    for d in v["devices"]:
        writer.writerow([safe(d["name"]), d["category"], d["watts"], d["hours"], d["quantity"], d["reduction"],
                         round(d["monthly_kwh"], 6), round(d["monthly_cost"], 6), round(d["yearly_kwh"], 6), round(d["yearly_cost"], 6)])
    writer.writerow([])
    writer.writerow(["Billing days", s["days"]])
    writer.writerow(["Current tariff (EUR/kWh)", s["rate"]])
    writer.writerow(["Current monthly fixed fee (EUR)", s["fixed_fee"]])
    writer.writerow(["Alternative tariff (EUR/kWh)", s["alternate_rate"]])
    writer.writerow(["Alternative monthly fixed fee (EUR)", s["alternate_fee"]])
    writer.writerow(["Total monthly cost (EUR)", round(v["monthly_cost"], 6)])
    writer.writerow(["Total annual cost (EUR)", round(v["yearly_cost"], 6)])
    writer.writerow(["Alternative monthly cost (EUR)", round(v["alternative_monthly_cost"], 6)])
    writer.writerow(["Scenario monthly saving (EUR)", round(v["scenario_monthly_saving"], 6)])
    writer.writerow(["Scenario annual saving (EUR)", round(v["scenario_yearly_saving"], 6)])
    return output.getvalue()

def create_server(db, host="127.0.0.1", port=8000):
    db = Path(db)
    db.parent.mkdir(parents=True, exist_ok=True)
    init_db(db)
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, body, content_type, extra=None):
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            for key, value in (extra or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data)

        def json(self, body, status=200):
            self.respond(status, json.dumps(body, allow_nan=False), "application/json; charset=utf-8")

        def read_json(self):
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Expected application/json.")
            try:
                size = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                raise ValueError("Invalid request length.") from None
            if not 0 < size <= 16384:
                raise ValueError("Invalid request length.")
            try:
                return json.loads(self.rfile.read(size))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ValueError("Invalid JSON.") from None

        def valid_host(self):
            # Reject arbitrary host names (including DNS rebinding to loopback).
            port = self.server.server_port
            allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if port == 80:
                allowed.update(("127.0.0.1", "localhost"))
            return self.headers.get("Host", "").lower() in allowed

        def do_GET(self):
            if not self.valid_host():
                return self.json({"error":"Invalid local host."},403)
            path = urlsplit(self.path).path
            if path in STATIC:
                filename, mime = STATIC[path]
                return self.respond(200, (ROOT / "static" / filename).read_bytes(), mime)
            if path in ("/api/state","/api/export.csv"):
                with connect(db) as con:
                    snapshot = state(con)
                if path.endswith(".csv"):
                    return self.respond(200, csv_text(snapshot), "text/csv; charset=utf-8",
                                        {"Content-Disposition": 'attachment; filename="energylab-report.csv"'})
                return self.json(snapshot)
            self.json({"error":"Not found."}, 404)

        def mutate(self, method):
            # Reject cross-origin browser mutation requests. APIs require JSON even
            # for delete/reset; regular cross-site HTML forms cannot send this type.
            if not self.valid_host():
                return self.json({"error":"Invalid local host."},403)
            origin = self.headers.get("Origin")
            if origin and origin.lower() != "http://" + self.headers.get("Host","").lower():
                return self.json({"error":"Cross-origin request rejected."},403)
            path = urlsplit(self.path).path
            try:
                raw = self.read_json()
                with connect(db) as con:
                    if method == "POST" and path == "/api/devices":
                        if con.execute("SELECT COUNT(*) FROM devices").fetchone()[0] >= 100:
                            raise ValueError("Device limit reached (100).")
                        con.execute("INSERT INTO devices(name,category,watts,hours,quantity,reduction) VALUES (:name,:category,:watts,:hours,:quantity,:reduction)", device_data(raw))
                    elif method == "PUT" and path == "/api/settings":
                        con.execute("UPDATE settings SET rate=:rate,alternate_rate=:alternate_rate,fixed_fee=:fixed_fee,alternate_fee=:alternate_fee,days=:days WHERE id=1",settings_data(raw))
                    elif method == "POST" and path == "/api/reset":
                        con.execute("DELETE FROM devices")
                        con.executemany("INSERT INTO devices(name,category,watts,hours,quantity,reduction) VALUES (:name,:category,:watts,:hours,:quantity,:reduction)", DEMO_DEVICES)
                        con.execute("UPDATE settings SET rate=:rate,alternate_rate=:alternate_rate,fixed_fee=:fixed_fee,alternate_fee=:alternate_fee,days=:days WHERE id=1",DEFAULT_SETTINGS)
                    elif path.startswith("/api/devices/") and path.removeprefix("/api/devices/").isdigit():
                        item_id = int(path.removeprefix("/api/devices/"))
                        if item_id > 2**63-1:
                            return self.json({"error":"Device not found."},404)
                        if method == "DELETE":
                            cursor = con.execute("DELETE FROM devices WHERE id=?",(item_id,))
                        elif method == "PUT":
                            cursor = con.execute("UPDATE devices SET name=:name,category=:category,watts=:watts,hours=:hours,quantity=:quantity,reduction=:reduction WHERE id=:id",dict(device_data(raw),id=item_id))
                        else:
                            return self.json({"error":"Method not allowed."},405)
                        if cursor.rowcount == 0:
                            return self.json({"error":"Device not found."},404)
                    else:
                        return self.json({"error":"Not found."},404)
                    snapshot=state(con)
                self.json(snapshot, 201 if method=="POST" and path=="/api/devices" else 200)
            except ValueError as exc:
                self.json({"error":str(exc)},400)
            except sqlite3.Error:
                self.json({"error":"Database unavailable. Try again."},503)

        def do_POST(self): self.mutate("POST")
        def do_PUT(self): self.mutate("PUT")
        def do_DELETE(self): self.mutate("DELETE")

    return ThreadingHTTPServer((host, port), Handler)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="EnergyLab local household energy estimator")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", type=Path, default=ROOT/"data"/"energy.sqlite3")
    args = parser.parse_args()
    with create_server(args.db,port=args.port) as server:
        print(f"EnergyLab running at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
