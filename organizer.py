"""Local planning UI. Launch with python organizer.py or python organizer.py --demo."""
import argparse
import hmac
import json
import os
import re
import secrets
import sys
import tempfile
import webbrowser
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from socketserver import ThreadingMixIn
from threading import Lock
from urllib.parse import urlsplit

from discord_inventory import LocalServer, dpapi, fetch, seal, REDIRECT

ROOT = Path(__file__).resolve().parent
PLAN = ROOT / "organizer.dpapi"
INVENTORY = ROOT / "discord_inventory.dpapi"
PRIVACY = "https://github.com/Karageorgiou/discord-server-organizer/blob/main/PRIVACY.md"
COLORS = ["#fc908e", "#6edbbc", "#ad97ff", "#78baff", "#f7ba70", "#ea8ad2", "#99d378", "#98a5ba"]
DEFAULTS = ["Friends", "University", "Gaming", "Development", "Mods & tools", "Communities", "Creative", "Archive"]
RULES = [
    (1, r"university|\btuc\b|\bece\b|\bntua\b|πολυτεχν|πανεπιστ|college|campus"),
    (4, r"\bmods?\b|modding|nexus mods|vortex|modpack|obs studio"),
    (3, r"python|github|javascript|typescript|robotics|linux|programming|developer|rustlang|docker|openai|blender dev|arduino"),
    (6, r"artwork|blender|photography|drawing|midjourney|music production|pixel art"),
    (2, r"gaming|games?\b|minecraft|rocket league|league of legends|valorant|witcher|baldur|pok[eé]mon|teamfight|\btft\b|\bpeak\b|\bd&d\b|butcher hero|warcraft|skyrim|destiny 2|genshin|fortnite|steam\b"),
    (5, r"community|communities|anime|manga|book club|film club"),
]


def merge(rows, previous=None):
    """Match by Discord ID. Existing choices survive a refresh or server rename."""
    if len({s['id'] for s in rows}) != len(rows):
        raise ValueError("Duplicate server ID")
    folders = ([dict(id=str(i), name=n, color=COLORS[i]) for i, n in enumerate(DEFAULTS)]
               if previous is None else previous["folders"])
    old = {} if previous is None else {s["id"]: s for s in previous["servers"]}
    servers = []
    for row in rows:
        sid, name = row["id"], row["name"]
        if not re.fullmatch(r"[0-9]{1,20}", sid) or not isinstance(name, str):
            raise ValueError("Invalid server")
        icon = row.get("icon_url") or ""
        if not re.fullmatch(r"https://cdn\.discordapp\.com/icons/" + sid + r"/[a-zA-Z0-9_]+\.(?:gif|png)", icon):
            icon = ""
        suggestion = next((str(i) for i, pattern in RULES if re.search(pattern, name.casefold())), "")
        prior = old.get(sid, {})
        servers.append(dict(id=sid, name=name, icon_url=icon, suggest=suggestion,
                            folder=prior.get("folder", ""), alerts=prior.get("alerts", "mentions" if suggestion == "1" else "mute"),
                            done=prior.get("done", False), new=previous is not None and sid not in old))
    return dict(folders=folders, servers=servers)


def validate(plan, current):
    if set(plan) != {"folders", "servers"} or not isinstance(plan["folders"], list):
        raise ValueError
    seen = {""}
    for f in plan["folders"]:
        if (set(f) != {"id", "name", "color"} or not re.fullmatch(r"[a-z0-9-]{1,50}", f["id"])
                or f["id"] in seen or f["color"] not in COLORS or not isinstance(f["name"], str)
                or not 1 <= len(f["name"].strip()) <= 40):
            raise ValueError
        seen.add(f["id"])
    if len(plan["servers"]) != len(current["servers"]):
        raise ValueError
    for new, old in zip(plan["servers"], current["servers"]):
        if (set(new) != set(old) or any(new[k] != old[k] for k in old if k not in ("folder", "alerts", "done"))
                or new["folder"] not in seen or new["alerts"] not in ("mute", "mentions", "all")
                or type(new["done"]) is not bool):
            raise ValueError


def save(plan):
    data = seal(json.dumps(plan, ensure_ascii=False).encode())
    with tempfile.NamedTemporaryFile(dir=ROOT, suffix=".dpapi", delete=False) as file:
        tmp = Path(file.name)
        try:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        except Exception:
            file.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, PLAN)
    finally:
        tmp.unlink(missing_ok=True)


def demo():
    names = ["Late Night Lobby", "Rocket League", "Python Community", "The Witcher Mods",
             "Campus Hub", "Blender Artists", "Minecraft", "Book Club", "Old Guard",
             "Open Source Café", "D&D Tavern", "Pixel Art", "Robotics Lab", "Film Club",
             "University Library", "Nexus Mods", "Weekend Crew", "Teamfight Tactics"]
    plan = merge([dict(id=str(i+1), name=n) for i, n in enumerate(names)])
    for i, server in enumerate(plan["servers"]):
        if i not in (2, 8, 10, 11, 12, 14):
            server["folder"] = {0: "0", 9: "3", 16: "0"}.get(i, server["suggest"])
        if server["folder"] == "0":
            server["alerts"] = "mentions"
        server["new"] = i in (8, 10, 11)
        server["done"] = i in (0, 3, 5, 6, 9)
    return plan


def load_plan(refresh):
    if sys.platform != "win32":
        raise RuntimeError("Use Windows Python for real data. Demo works on other platforms.")
    seal(secrets.token_bytes(32))
    old = json.loads(dpapi(PLAN.read_bytes(), True)) if PLAN.exists() else None
    if old is not None and not refresh:
        return old
    if not refresh and INVENTORY.exists():
        rows = json.loads(dpapi(INVENTORY.read_bytes(), True))
    else:
        print("Privacy policy:", PRIVACY, "\nRegistered redirect:", REDIRECT)
        client = input("Numeric Application ID: ").strip()
        if not re.fullmatch(r"[0-9]{15,20}", client):
            raise RuntimeError("Invalid Application ID.")
        rows = fetch(client)
    plan = merge(rows, old)
    if old is not None:
        removed = {s["id"] for s in old["servers"]} - {s["id"] for s in rows}
        if removed and input(f"Refresh drops {len(removed)} missing servers. Type YES to continue: ") != "YES":
            raise RuntimeError("Refresh cancelled. Saved plan unchanged.")
    validate(plan, plan)
    save(plan)
    return plan


class Server(ThreadingMixIn, LocalServer):
    daemon_threads = True


def handler(port, preview):
    origin = f"http://127.0.0.1:{port}"
    token = secrets.token_urlsafe(32)
    lock = Lock()
    page = (ROOT / "organizer.html").read_bytes().replace(b"__SESSION__", token.encode())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(8)

        def reply(self, status, body=b"", mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             f"default-src 'none'; script-src 'nonce-{token}'; style-src 'unsafe-inline'; "
                             "connect-src 'self'; img-src data: https://cdn.discordapp.com; "
                             "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(body)

        def allowed(self):
            return (self.headers.get("Host") == urlsplit(origin).netloc and
                    self.headers.get("Sec-Fetch-Site", "none") in ("same-origin", "none"))

        def do_GET(self):
            if not self.allowed():
                return self.reply(403)
            if self.path == "/":
                return self.reply(200, page, "text/html; charset=utf-8")
            self.reply(404)

        def do_POST(self):
            if (not self.allowed() or self.headers.get("Origin") != origin or
                    not hmac.compare_digest(self.headers.get("X-Session", "").encode(), token.encode())
                    or self.headers.get_content_type() != "application/json"):
                return self.reply(403)
            with lock:
                try:
                    size = int(self.headers.get("Content-Length", "-1"))
                    if not 0 <= size <= 1000000:
                        return self.reply(413)
                    inp = json.loads(self.rfile.read(size))
                    if self.path == "/load":
                        result = dict(plan=self.server.plan, demo=preview, colors=COLORS, revision=self.server.revision)
                    elif self.path == "/save":
                        if inp["revision"] != self.server.revision:
                            return self.reply(409)
                        validate(inp["plan"], self.server.plan)
                        if not preview:
                            save(inp["plan"])
                        self.server.plan = inp["plan"]
                        self.server.revision += 1
                        result = dict(revision=self.server.revision)
                    else:
                        return self.reply(404)
                except (KeyError, ValueError, TypeError, RecursionError):
                    return self.reply(400)
                except (OSError, RuntimeError):
                    return self.reply(500)
                self.reply(200, json.dumps(result).encode())

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="Sample servers in memory only")
    mode.add_argument("--refresh", action="store_true", help="Reauthorize and reconcile membership")
    args = parser.parse_args()
    port = 8767 if args.demo else 8766
    with Server(("127.0.0.1", port), handler(port, args.demo)) as server:
        server.plan = demo() if args.demo else load_plan(args.refresh)
        server.revision = 0
        url = f"http://127.0.0.1:{port}/"
        print(url, "  Keep this window open. Press Ctrl+C to stop.", flush=True)
        webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except RuntimeError as err:
        sys.exit(str(err))
    except (OSError, ValueError, KeyError, TypeError, EOFError) as err:
        sys.exit(f"Could not start ({type(err).__name__}). Check the port, file permissions, Discord connection and Windows account.")
