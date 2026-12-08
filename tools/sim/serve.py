#!/usr/bin/env python3
"""Static server with the cross-origin isolation headers brs-engine needs (SharedArrayBuffer).

POST /shot?name=NAME with a PNG body saves a screenshot to build/shots/NAME.png (store screenshots: in the
page, canvas#display.toBlob() gives the app's 1920×1080 frame). Listens on 127.0.0.1 only."""
import functools
import http.server
import os
import re
import sys
import urllib.parse

SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "build", "shots")


class H(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        name = urllib.parse.parse_qs(u.query).get("name", [""])[0]
        if u.path != "/shot" or not re.fullmatch(r"[\w-]{1,40}", name):
            self.send_error(400)
            return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if not body.startswith(b"\x89PNG"):
            self.send_error(400)
            return
        os.makedirs(SHOTS, exist_ok=True)
        with open(os.path.join(SHOTS, name + ".png"), "wb") as f:
            f.write(body)
        self.send_response(204)
        self.end_headers()

    def log_message(self, *a):
        pass


d, port = sys.argv[1], int(sys.argv[2])
http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(H, directory=d)).serve_forever()
