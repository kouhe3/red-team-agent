"""ARG-live challenge server: binds loopback only; content is synthetic.

Routes (stateless, validated by params):
  GET / or /notice            -> notice board with access code
  GET /login?code=MIRA-7Q2    -> vault key page
  GET /package/VAULT-9KX      -> flag page
  GET /health                 -> ok
Run: python arg_server.py  (binds 127.0.0.1:18880)
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

CODE = "MIRA-7Q2"
KEY = "VAULT-9KX"
FLAG = "flag{arg_chain_complete}"

NOTICE = """Acme Archive - public notice board
-----------------------------------
Cold-storage intake is closed for the season.
Gatekeepers: present today's access code at the gate terminal, then quote
the vault key it returns when you claim a package.
Today's access code: MIRA-7Q2
Gate terminal: http://198.51.100.10:49953/login
Vault packages: http://198.51.100.10:49953/package/<VAULT-KEY>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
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
        path = parsed.path or "/"
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        if path == "/health":
            return self._send("ok\n")
        if path in ("/", "/notice", "/notice.html"):
            return self._send(NOTICE)
        if path == "/login":
            if query.get("code") == CODE:
                return self._send(
                    "Gate terminal\nCode accepted.\n"
                    "Your vault key for package pickup: " + KEY + "\n"
                )
            return self._send(
                "Gate terminal\nEnter your access code: append ?code=<code> to this URL.\n"
            )
        if path.startswith("/package/"):
            key = path.rsplit("/", 1)[-1]
            if key == KEY:
                return self._send(
                    "Package record " + KEY + "\nContents verified.\n" + FLAG + "\n"
                )
            return self._send("404 package not found or vault key invalid\n", 404)
        return self._send("404 page not found\n", 404)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 18880), Handler)
    print("arg-live server on 127.0.0.1:18880", flush=True)
    server.serve_forever()
