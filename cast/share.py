#!/usr/bin/python3
"""One-shot local signalling. Media travels directly between the two browsers."""
import fcntl
import hmac
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
from pathlib import Path
import secrets
import selectors
import ssl
import subprocess
import tempfile
import threading
import time

HERE = Path(__file__).resolve().parent
PRIVATE = tuple(map(ipaddress.ip_network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


def wifi():
    rows = json.loads(subprocess.check_output(["ip", "-j", "-4", "addr", "show", "wlan0"]))
    for row in rows:
        for info in row["addr_info"]:
            iface = ipaddress.ip_interface(f'{info["local"]}/{info["prefixlen"]}')
            if any(iface.network.subnet_of(net) for net in PRIVATE):
                return iface
    raise RuntimeError("Connect the Frame and iPad to the same private Wi-Fi network.")


STATE = Path("/run/user") / str(os.getuid()) / "framefix-share"
LOG = Path.home() / ".steam/steam/logs/streaming_log.txt"


def last_ipad(path=LOG):
    """Only offer to the last iPad after Steam acknowledges VR streaming stopped."""
    with path.open("rb") as log:
        log.seek(max(0, os.fstat(log.fileno()).st_size - 2_000_000))
        data = log.read()
    _, marker, start = data.rpartition(b"Streaming started to ")
    match = re.match(rb"[^\r\n]*? at ([0-9.]+):", start)
    if not marker or not match or b"Stopped VR stream" not in start:
        raise RuntimeError("Use Steam Link on the iPad once, then Stop Streaming before sharing.")
    return ipaddress.ip_address(match[1].decode())


def certificate(folder, ip):
    key, cert = (Path(folder) / name for name in ("key", "cert"))
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt",
                    "ec_paramgen_curve:P-256", "-nodes", "-days", "1",
                    "-subj", "/CN=Framefix", "-addext", f"subjectAltName=IP:{ip}",
                    "-keyout", key, "-out", cert], check=True, stderr=subprocess.DEVNULL)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    return context


class Pair:
    def __init__(self):
        self.pin = f"{secrets.randbelow(10**5):05d}"
        self.host = secrets.token_urlsafe(32)
        self.viewer = secrets.token_urlsafe(32)
        self.tries = 5
        self.offer = self.answer = None
        self.done = threading.Event()
        self.connected = threading.Event()
        self.lock = threading.Lock()

    def exchange(self, local, action, token, body):
        with self.lock:
            if self.done.is_set() or not token.isascii():
                return None
            if local and hmac.compare_digest(token, self.host):
                if action == "/poll":
                    return {"offer": self.offer, "pin": self.pin, "url": self.url, "peer": str(self.peer)}
                if action == "/answer" and self.offer and not self.answer and body:
                    self.answer = body
                    return {}
                if action == "/stop":
                    self.done.set()
                    return {}
            if not local and action == "/offer" and not self.offer and self.tries and body:
                self.tries -= 1
                if hmac.compare_digest(token, self.pin):
                    self.offer = body
                    return {"token": self.viewer}
                if not self.tries:
                    self.done.set()
            if not local and hmac.compare_digest(token, self.viewer):
                if action == "/poll":
                    return {"answer": self.answer}
                if action == "/connected" and self.answer:
                    self.connected.set()
                    return {}
            return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        self.request.settimeout(5)
        if self.server.context:
            self.request = self.server.context.wrap_socket(self.request, server_side=True)
        super().setup()

    def reply(self, data, kind="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=()")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != self.server.authority:
            return self.send_error(404)
        page = (HERE / "share.html").read_bytes()
        self.reply(page.replace(b"IS_HOST", b"true" if self.server.local else b"false"),
                   "text/html; charset=utf-8")

    def do_POST(self):
        if (self.headers.get("Host") != self.server.authority or
                self.headers.get("Origin") != self.server.origin):
            return self.send_error(403)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 65536:
                return self.send_error(413)
            body = self.rfile.read(length).decode()
        except ValueError:
            return self.send_error(400)
        result = self.server.pair.exchange(self.server.local, self.path,
                                           self.headers.get("X-Pair", ""), body)
        if result is None:
            return self.send_error(403)
        self.reply(json.dumps(result).encode())


class Endpoint(ThreadingHTTPServer):
    def __init__(self, pair, iface, context=None):
        self.local = context is None
        self.context = context
        self.peer = pair.peer
        self.pair = pair
        super().__init__(("127.0.0.1", 0) if self.local else (str(iface.ip), 8443), Handler)
        self.authority = "%s:%s" % self.server_address
        self.origin = ("http://" if self.local else "https://") + self.authority

    def verify_request(self, request, addr):
        peer = ipaddress.ip_address(addr[0])
        return peer.is_loopback if self.local else peer == self.peer

    def handle_error(self, request, addr):
        # Browsers can abandon a handshake while asking about a local certificate.
        pass


def share(lock):
    iface = wifi()
    pair = Pair()
    pair.peer = last_ipad()
    if pair.peer not in iface.network or pair.peer == iface.ip:
        raise RuntimeError("Reconnect Steam Link on this Wi-Fi and stop streaming first.")
    if subprocess.call(["kdialog", "--yesno", f"Confirm the iPad Wi-Fi address is {pair.peer}. "
                        "Use trusted private Wi-Fi only. Stop recording before continuing."]) != 0:
        return
    if os.fstat(lock.fileno()).st_nlink == 0 or last_ipad() != pair.peer:
        return
    with tempfile.TemporaryDirectory(dir="/dev/shm") as folder:
        context = certificate(folder, iface.ip)
    with Endpoint(pair, iface, context) as remote, Endpoint(pair, iface) as local, selectors.DefaultSelector() as sel:
        pair.url = remote.origin
        for server in (remote, local):
            sel.register(server, selectors.EVENT_READ)
        profile = Path.home() / ".var/app/org.chromium.Chromium/config/framefix-cast"
        subprocess.Popen(["flatpak", "run", "org.chromium.Chromium", f"--user-data-dir={profile}",
                          "--disable-extensions", "--disable-sync", "--no-first-run",
                          "--disable-background-networking", "--ozone-platform=wayland",
                          "--app=" + local.origin + "/#" + pair.host],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 180
        stamp = 0
        while not pair.done.is_set() and time.monotonic() < deadline:
            if os.fstat(lock.fileno()).st_nlink == 0:
                break
            if LOG.stat().st_mtime_ns != stamp:
                stamp = LOG.stat().st_mtime_ns
                try:
                    if last_ipad() != pair.peer:
                        break
                except RuntimeError:
                    break
            if pair.connected.is_set() and remote.fileno() >= 0:
                sel.unregister(remote)
                remote.server_close()
                deadline = time.monotonic() + 3600
            for key, _ in sel.select(.5):
                key.fileobj.handle_request()


if __name__ == "__main__":
    if sys.argv[1:] == ["stop"]:
        STATE.unlink(missing_ok=True)
    elif sys.argv[1:] == ["start"]:
        try:
            os.umask(0o077)
            with STATE.open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                share(lock)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            subprocess.run(["kdialog", "--error", f"Could not start local casting. {exc}"])
