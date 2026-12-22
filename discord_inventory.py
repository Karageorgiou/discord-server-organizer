"""One-time Discord server inventory. Python 3.9+, standard library only.
Register http://127.0.0.1:8765/callback under OAuth2 > Redirects.
Only enter the numeric Application ID. Never enter a token or secret.
"""
import argparse
import ctypes as ct
import sys
import base64
import hashlib
import json
import secrets
import socket
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

HOST = "127.0.0.1"
PORT = 8765
REDIRECT = f"http://{HOST}:{PORT}/callback"
TOKEN = "https://discord.com/api/oauth2/token"
GUILDS = "https://discord.com/api/v10/users/@me/guilds?limit=200"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class LocalServer(HTTPServer):
    allow_reuse_address = not hasattr(socket, "SO_EXCLUSIVEADDRUSE")

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def authorize(client_id, verifier):
    state = secrets.token_urlsafe(32)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("ascii")).digest()
    ).decode("ascii").rstrip("=")
    url = "https://discord.com/oauth2/authorize?" + urlencode(dict(
        client_id=client_id, response_type="code", redirect_uri=REDIRECT,
        scope="guilds", state=state, prompt="consent",
        code_challenge_method="S256", code_challenge=challenge))
    result = []

    class Callback(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Keep the authorization code out of terminal logs.

        def do_GET(self):
            path = urlsplit(self.path)
            fields = parse_qs(path.query)
            valid = (self.headers.get("Host") == f"{HOST}:{PORT}"
                     and path.path == "/callback"
                     and fields.get("state") == [state]
                     and fields.get("iss", ["https://discord.com"]) == ["https://discord.com"])
            if valid:
                codes = fields.get("code", [])
                result.append(codes[0] if len(codes) == 1 and "error" not in fields else None)
            self.send_response(200 if valid else 400)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(b"Return to PowerShell for the result. You can close this tab."
                             if valid else b"Invalid callback.")

    with LocalServer((HOST, PORT), Callback) as server:
        server.timeout = 1
        print("Opening Discord. Approve only access to your server list.")
        if not webbrowser.open(url):
            raise RuntimeError("Could not launch the default browser.")
        deadline = time.monotonic() + 300
        while not result and time.monotonic() < deadline:
            server.handle_request()
    if not result:
        raise RuntimeError("Authorization timed out after five minutes.")
    if not result[0]:
        raise RuntimeError("Authorization declined or incomplete.")
    return result[0]


def fetch(client_id):
    verifier = secrets.token_urlsafe(64)
    code = authorize(client_id, verifier)
    form = urlencode(dict(client_id=client_id, grant_type="authorization_code",
                          redirect_uri=REDIRECT, code=code, code_verifier=verifier))
    opener = build_opener(NoRedirect())
    headers = {"User-Agent": "LocalDiscordInventory/1.0 (Windows; personal OAuth2 client)"}
    with opener.open(Request(TOKEN, data=form.encode(), headers=headers), timeout=25) as response:
        grant = json.load(response)
    if grant.get("scope", "").split() != ["guilds"] or grant.get("token_type","").lower() != "bearer":
        raise RuntimeError("Unexpected authorization scope or type. Stopped before reading servers.")
    headers["Authorization"] = "Bearer " + grant["access_token"]
    with opener.open(Request(GUILDS, headers=headers), timeout=25) as response:
        rows = json.load(response)
    servers = []
    for row in rows:
        icon = row.get("icon")
        sid = row["id"]
        ext = "gif" if icon and icon.startswith("a_") else "png"
        link = f"https://cdn.discordapp.com/icons/{sid}/{icon}.{ext}" if icon else None
        servers.append(dict(name=row["name"], id=sid, icon_url=link))
    return sorted(servers, key=lambda s: s["name"].casefold())


class Blob(ct.Structure):
    _fields_ = [("size", ct.c_uint32), ("data", ct.c_void_p)]


def dpapi(data, decrypt=False):
    """Current Windows user only. Never set CRYPTPROTECT_LOCAL_MACHINE."""
    api = ct.WinDLL("crypt32.dll", use_last_error=True)
    free = ct.WinDLL("kernel32.dll", use_last_error=True).LocalFree
    free.argtypes = [ct.c_void_p]
    free.restype = ct.c_void_p
    operation = api.CryptUnprotectData if decrypt else api.CryptProtectData
    operation.argtypes = [ct.POINTER(Blob), ct.c_void_p, ct.POINTER(Blob),
                          ct.c_void_p, ct.c_void_p, ct.c_uint32, ct.POINTER(Blob)]
    operation.restype = ct.c_int
    buf = ct.create_string_buffer(data)
    source = Blob(len(data), ct.addressof(buf))
    out = Blob()
    try:
        # CRYPTPROTECT_UI_FORBIDDEN = 1. No description or optional entropy.
        if not operation(ct.byref(source), None, None, None, None, 1, ct.byref(out)):
            raise RuntimeError(f"Windows DPAPI failed (error {ct.get_last_error()}).")
        try:
            return ct.string_at(out.data, out.size)
        finally:
            ct.memset(out.data, 0, out.size)
            free(out.data)
    finally:
        ct.memset(buf, 0, len(data))


def seal(data):
    encrypted = dpapi(data)
    if encrypted == data or not encrypted or dpapi(encrypted, decrypt=True) != data:
        raise RuntimeError("DPAPI round-trip check failed. No inventory written.")
    return encrypted


def main():
    parser = argparse.ArgumentParser(description="Personal Discord inventory with Windows DPAPI")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--test", action="store_true", help="Test DPAPI offline with dummy data")
    modes.add_argument("--show", action="store_true", help="Display saved names locally")
    args = parser.parse_args()
    if sys.platform != "win32":
        raise RuntimeError("Run using Windows Python in PowerShell, outside WSL.")
    seal(b"Local DPAPI test: " + secrets.token_bytes(32))
    if args.test:
        print("DPAPI encryption and decryption passed. No Discord request or inventory file.")
        return
    path = Path(__file__).resolve().with_name("discord_inventory.dpapi")
    if args.show:
        if not sys.stdout.isatty():
            raise RuntimeError("Open an interactive terminal. Redirected output is disabled.")
        if not path.is_file():
            raise RuntimeError("No encrypted inventory beside the script.")
        rows = json.loads(dpapi(path.read_bytes(), decrypt=True))
        for index, row in enumerate(rows, 1):
            name = "".join(c if c.isprintable() else " " for c in row["name"])
            print(f"{index:3}. {name}")
        return
    if path.exists():
        raise RuntimeError("Inventory already exists. Use --show or move it before rerunning.")
    print("Privacy policy: https://github.com/Karageorgiou/discord-server-organizer/blob/main/PRIVACY.md")
    print("Registered OAuth2 redirect must match", REDIRECT)
    client = input("Numeric Application ID: ").strip()
    if not (client.isascii() and client.isdigit() and 15 <= len(client) <= 20):
        raise RuntimeError("Expected the numeric Application ID from General Information.")
    servers = fetch(client)
    encrypted = seal(json.dumps(servers, ensure_ascii=False).encode("utf-8"))
    with path.open("xb") as file:
        file.write(encrypted)
    print(f"Saved {len(servers)} servers to {path}. Run with --show to display names.")


if __name__ == "__main__":
    try:
        main()
    except HTTPError as exc:
        step = "authorization exchange" if exc.url == TOKEN else "server list"
        print(f"Discord HTTP {exc.code} during {step}. Check your app ID and redirect.")
        raise SystemExit(1)
    except OSError as exc:
        if getattr(exc, "errno", None) in (98, 10048, 10013):
            print("Local port 8765 is busy. Close any previous run and retry in a minute.")
        else:
            print("Network or file error:", type(exc).__name__)
        raise SystemExit(1)
    except (RuntimeError, KeyboardInterrupt) as exc:
        print(exc or "Cancelled.")
        raise SystemExit(1)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        print("Stopped:", type(exc).__name__, "Check connectivity, local port 8765 and folder permissions.")
        raise SystemExit(1)
