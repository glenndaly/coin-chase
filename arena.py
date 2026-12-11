"""Coin Chase arena: pick two bots in your browser and watch them play.

Usage:
    python3 arena.py            # opens the arena in your browser
    python3 arena.py --no-open  # just start it

Bots are re-read every time you press Play, so you can change a bot and play
again straight away. Press Ctrl+C in the terminal to stop it.
"""

import ast
import json
import random
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import play

PAGE = play.HERE / "arena.html"


def describe(name):
    """The first paragraph of a bot's docstring, read without running the bot."""
    try:
        tree = ast.parse((play.HERE / "bots" / f"{name}.py").read_text())
        doc = ast.get_docstring(tree) or ""
    except (OSError, SyntaxError, ValueError):
        return ""
    return " ".join(doc.split("\n\n")[0].split())


def bots():
    return [{"name": n, "about": describe(n)} for n in play.all_bots()]


def match(query):
    names = [query.get("a", [""])[0], query.get("b", [""])[0]]
    known = play.all_bots()
    for n in names:
        if n not in known:  # only bots that really exist in bots/
            return {"error": f"There's no bot called '{n}'."}
    try:
        games = max(1, min(15, int(query.get("games", ["5"])[0])))
        seed = int(query.get("seed", [random.randrange(1_000_000)])[0])
    except ValueError:
        return {"error": "Games and seed need to be whole numbers."}

    log = []
    try:
        played, wins, coins = play.play_match(names, games, seed, log, verbose=False)
    except BaseException as e:  # a bot that won't even load (typo, missing move...)
        return {"error": f"Couldn't load a bot: {e}"}

    return {
        "names": names, "width": play.WIDTH, "height": play.HEIGHT, "seed": seed,
        "wins": wins, "coins": coins, "games": played, "problems": log[:20], "problem_count": len(log),
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self.send(PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/api/bots":
            self.send_json(bots())
        elif url.path == "/api/match":
            self.send_json(match(parse_qs(url.query)))
        else:
            self.send_error(404)

    def send_json(self, data):
        self.send(json.dumps(data).encode(), "application/json")

    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # keep the terminal quiet


def main():
    for port in range(8000, 8020):
        try:
            server = HTTPServer(("127.0.0.1", port), Handler)  # this computer only
            break
        except OSError:
            continue
    else:
        raise SystemExit("Couldn't find a free port between 8000 and 8019.")

    url = f"http://127.0.0.1:{port}/"
    print(f"Coin Chase arena running at {url}\nPress Ctrl+C to stop.")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArena closed.")


if __name__ == "__main__":
    main()
