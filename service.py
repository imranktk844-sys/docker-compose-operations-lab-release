"""Small operations demo; run with python service.py."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/healthz":
            status, body = 200, {"alive": True}
        elif path in ("/", "/readyz"):
            ready = self.server.ready_file.is_file()
            status = 200 if ready else 503
            body = {"ready": ready}
            if path == "/" and ready:
                body["service"] = "compose-ops-lab"
        else:
            status, body = 404, {"error": "not found"}
        content = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def main():
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))
    with ThreadingHTTPServer((host, port), Handler) as server:
        server.ready_file = Path(os.environ.get("READY_FILE", "/tmp/compose-ops-ready"))
        server.ready_file.touch()
        print(f"listening on {server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
