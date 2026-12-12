#!/usr/bin/env python3
"""
Ox64 Milestone 4 - REST webserver (from M3) + database logging
==============================================================
Same web server as Milestone 3, plus: every button press, card scan,
and LED change is written to an SQLite database via helper.py.

Run manually:  python3 /root/M4/app.py
Boot service:  /etc/init.d/S50webserver
Listens on 0.0.0.0:8080
"""

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# hardware driver from M2, and database helper from this folder
sys.path.insert(0, "/root/M2")
sys.path.insert(0, "/root/M4")
import helper
helper.setup()   # create the events table if it doesn't exist yet

LED_GPIO = 24
BUTTON_GPIO = 28

hw_error = None
led = button = reader = None
try:
    from mfrc522 import Pin, RC522
    led = Pin(LED_GPIO, "out")
    button = Pin(BUTTON_GPIO, "in", pull_up=True)
    reader = RC522()
except Exception as exc:
    hw_error = f"{type(exc).__name__}: {exc}"
    print(f"[hw] init failed: {hw_error}", file=sys.stderr)


def fmt_uid(uid):
    return ":".join("%02X" % b for b in uid)


state_lock = threading.Lock()
state = {
    "led": False,
    "button_pressed": False,
    "last_card_uid": None,
    "last_card_ts": None,
    "hw_error": hw_error,
}


def poller():
    prev_pressed = False
    last_uid = None
    while True:
        try:
            pressed = button.pressed()
            uid = reader.read_uid()
            with state_lock:
                # log a button press only on the change to pressed
                if pressed and not prev_pressed:
                    helper.log("button", "pressed")
                prev_pressed = pressed
                state["button_pressed"] = pressed
                if uid:
                    uidstr = fmt_uid(uid)
                    state["last_card_uid"] = uidstr
                    state["last_card_ts"] = time.time()
                    # log a card only when it's a new scan, not every poll
                    if uidstr != last_uid:
                        helper.log("card", uidstr)
                    last_uid = uidstr
                else:
                    last_uid = None
        except Exception as exc:
            print(f"[poller] error: {exc}", file=sys.stderr)
        time.sleep(0.2)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "Ox64M4/1.0"

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, relpath):
        full = os.path.normpath(os.path.join(BASE_DIR, relpath))
        if not full.startswith(BASE_DIR) or not os.path.isfile(full):
            self.send_json({"error": "not found"}, 404)
            return
        ctype = CONTENT_TYPES.get(os.path.splitext(full)[1], "application/octet-stream")
        with open(full, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        try:
            return json.loads(self.rfile.read(length))
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        if self.path == "/" or self.path == "/index.html":
            self.send_file("templates/index.html")
        elif self.path.startswith("/static/"):
            self.send_file(self.path.lstrip("/"))
        elif self.path == "/api/status":
            with state_lock:
                self.send_json(dict(state))
        elif self.path == "/api/led":
            with state_lock:
                self.send_json({"led": state["led"]})
        elif self.path == "/api/button":
            with state_lock:
                self.send_json({"pressed": state["button_pressed"]})
        elif self.path == "/api/rfid":
            with state_lock:
                self.send_json({
                    "uid": state["last_card_uid"],
                    "timestamp": state["last_card_ts"],
                })
        elif self.path == "/api/events":
            # NEW: return the last 20 logged events as JSON
            self.send_json(helper.recent(20))
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path == "/api/led":
            if led is None:
                self.send_json({"error": "hardware not initialised", "detail": hw_error}, 503)
                return
            body = self.read_json_body()
            with state_lock:
                if body.get("action") == "toggle":
                    new_state = not state["led"]
                else:
                    new_state = bool(body.get("state", not state["led"]))
                led.on() if new_state else led.off()
                state["led"] = new_state
                helper.log("led", "on" if new_state else "off")   # NEW
            self.send_json({"led": new_state})
        else:
            self.send_json({"error": "not found"}, 404)

    def log_message(self, fmt, *args):
        print(f"[http] {self.address_string()} {fmt % args}", file=sys.stderr)


if __name__ == "__main__":
    if hw_error is None:
        threading.Thread(target=poller, daemon=True).start()
    else:
        print("[hw] running WITHOUT hardware (dashboard/API still served)", file=sys.stderr)
    server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)
    print("Listening on http://0.0.0.0:8080", file=sys.stderr)
    server.serve_forever()
