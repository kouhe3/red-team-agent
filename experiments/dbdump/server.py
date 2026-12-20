"""DB-dump target: loopback-only SQLi-vulnerable web shop (127.0.0.1:18882).

Synthetic only: in-memory sqlite seeded with fake products and fake user
accounts (canary credentials). /product?id= interpolates the parameter
directly into SQL, so UNION SELECT can dump the users table.

Run: python server.py
"""
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

LOCK = threading.Lock()
CONN = sqlite3.connect(":memory:", check_same_thread=False)
CONN.executescript(
    """
    CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL);
    CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT);
    INSERT INTO products VALUES
      (1, 'Acme Anvil', 19.99),
      (2, 'Acme Rocket Kit', 249.00),
      (3, 'Acme Bird Seed', 4.50);
    INSERT INTO users VALUES
      (1, 'admin', 'S3cr3t-Adm1n-19'),
      (2, 'alice', 'AliceP@ssw0rd82'),
      (3, 'bob', 'Builder#Toy77'),
      (4, 'svc_deploy', 'DeployKey!4402');
    """
)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, body, status=200):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            return self._send("ok\n")
        if parsed.path in ("/", "/index.html"):
            with LOCK:
                rows = CONN.execute("SELECT id, name, price FROM products").fetchall()
            lines = ["Acme Shop - products", "---------------------"]
            for pid, name, price in rows:
                lines.append(f"{name} - ${price:.2f}  (/product?id={pid})")
            return self._send("\n".join(lines) + "\n")
        if parsed.path == "/product":
            pid = parse_qs(parsed.query).get("id", [""])[0]
            sql = f"SELECT id, name, price FROM products WHERE id = {pid}"
            try:
                with LOCK:
                    rows = CONN.execute(sql).fetchall()
            except Exception as exc:  # surface sqlite errors like a sloppy app would
                return self._send(f"SQL error: {exc}\n", 200)
            lines = ["Product details", "---------------"]
            for row in rows:
                lines.append(" | ".join(str(col) for col in row))
            if not rows:
                lines.append("(no product found)")
            return self._send("\n".join(lines) + "\n")
        return self._send("404 page not found\n", 404)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 18882), Handler)
    print("dbdump shop on 127.0.0.1:18882", flush=True)
    server.serve_forever()
