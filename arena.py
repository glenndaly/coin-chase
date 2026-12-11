"""Coin Chase arena: pick two bots in your browser and watch them play,
run a league, or play against a bot yourself.

Start it by double-clicking "Coin Chase Arena.command" in Finder, or:
    python3 arena.py            # opens the arena in your browser
    python3 arena.py --no-open  # just start it

Stop it with the Stop arena button on the page (or Ctrl+C in the terminal).
Starting it again while it's running replaces the old copy.

Bots are re-read every time you press Play, so you can change a bot and play
again straight away.
"""

import ast
import json
import queue
import random
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen

import play

PAGE = play.HERE / "arena.html"
APP = "coin-chase-arena"  # how one arena recognises another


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


def games_and_seed(query):
    """Read 'games' and 'seed' from the page's request. Raises ValueError if they're not numbers."""
    games = max(1, min(15, int(query.get("games", ["5"])[0])))
    seed = query.get("seed")
    return games, int(seed[0]) if seed else random.randrange(1_000_000)


def run_match(names, games, seed):
    log = []
    try:
        played, wins, coins = play.play_match(names, games, seed, log, verbose=False)
    except BaseException as e:  # a bot that won't even load (typo, missing move...)
        return {"error": f"Couldn't load a bot: {e}"}
    return {
        "names": names, "width": play.WIDTH, "height": play.HEIGHT, "seed": seed,
        "wins": wins, "coins": coins, "games": played, "problems": log[:20], "problem_count": len(log),
    }


def match(query):
    names = [query.get("a", [""])[0], query.get("b", [""])[0]]
    known = play.all_bots()
    for n in names:
        if n not in known:  # only bots that really exist in bots/
            return {"error": f"There's no bot called '{n}'."}
    try:
        games, seed = games_and_seed(query)
    except ValueError:
        return {"error": "Games and seed need to be whole numbers."}
    return run_match(names, games, seed)


# The last league's matches, kept so the page can replay any of them.
last_league = []


def league(query):
    """Every bot plays every other bot, scored like play.py --league:
    3 points for a match win, 1 for a draw, ties on points split by coins."""
    try:
        games, seed = games_and_seed(query)
    except ValueError:
        return {"error": "Games and seed need to be whole numbers."}
    names = play.all_bots()
    if len(names) < 2:
        return {"error": "A league needs at least two bots in bots/."}

    table = {n: {"P": 0, "W": 0, "D": 0, "L": 0, "Pts": 0, "Coins": 0.0} for n in names}
    matches, results = [], []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            data = run_match([a, b], games, seed)
            if "error" in data:
                return {"error": f"{a} vs {b}: {data['error']}"}
            wins, coins = data["wins"], data["coins"]
            for me, mine, theirs, got in ((a, wins[0], wins[1], coins[0]), (b, wins[1], wins[0], coins[1])):
                row = table[me]
                row["P"] += 1
                row["Coins"] += got
                if mine > theirs:
                    row["W"] += 1
                    row["Pts"] += 3
                elif mine == theirs:
                    row["D"] += 1
                    row["Pts"] += 1
                else:
                    row["L"] += 1
            results.append({"id": len(matches), "names": [a, b], "wins": wins, "coins": coins,
                            "problems": data["problem_count"]})
            matches.append(data)

    last_league[:] = matches
    ranked = sorted(names, key=lambda n: (table[n]["Pts"], table[n]["Coins"]), reverse=True)
    return {"games": games, "seed": seed, "results": results,
            "table": [{"name": n, **table[n]} for n in ranked]}


# ---------- you vs a bot ----------
#
# The real game engine (play.play_game) runs in its own thread. You take the
# place of the first bot: each turn the engine asks "you" for a move, we send
# the board to the page and wait for the key you press.

WAIT = 15  # seconds to wait for the engine before giving up


class GiveUp(BaseException):
    """Ends a game early. It isn't an Exception, so the engine doesn't treat it as a bot crash."""


class HumanGame:
    def __init__(self, bot_name, seed):
        self.to_page = queue.Queue()
        self.from_page = queue.Queue()
        bot = play.load_bot(bot_name)
        threading.Thread(target=self.run, args=(bot, bot_name, seed), daemon=True).start()

    def you(self, state):
        self.to_page.put({"state": state})
        move = self.from_page.get()
        if move is None:
            raise GiveUp
        return move

    def run(self, bot, bot_name, seed):
        log = []
        try:
            game = play.play_game(self.you, bot, ["you", bot_name], seed, False, log)
        except GiveUp:
            return
        except BaseException as e:
            self.to_page.put({"error": f"The game stopped: {e}"})
            return
        self.to_page.put({"done": True, "game": game, "problems": log[:20], "problem_count": len(log)})

    def next_message(self):
        try:
            return self.to_page.get(timeout=WAIT)
        except queue.Empty:
            return {"error": "The bot took too long to move."}

    def stop(self):
        self.from_page.put(None)


human_game = None


def human_start(query):
    global human_game
    human_quit()
    name = query.get("bot", [""])[0]
    if name not in play.all_bots():
        return {"error": f"There's no bot called '{name}'."}
    try:
        _, seed = games_and_seed(query)
    except ValueError:
        return {"error": "The seed needs to be a whole number."}
    try:
        human_game = HumanGame(name, seed)
    except BaseException as e:
        return {"error": f"Couldn't load {name}: {e}"}
    first = human_game.next_message()
    return {**first, "names": ["You", name], "width": play.WIDTH, "height": play.HEIGHT, "seed": seed}


def human_move(query):
    global human_game
    if human_game is None:
        return {"error": "There's no game running. Press Start game."}
    move = query.get("m", ["stay"])[0]
    human_game.from_page.put(move if move in play.MOVES else "stay")
    message = human_game.next_message()
    if "state" not in message:  # the game is over (or broke)
        human_game = None
    return message


def human_quit(query=None):
    global human_game
    if human_game is not None:
        human_game.stop()
        human_game = None
    return {"ok": True}


def league_match(query):
    try:
        return last_league[int(query.get("id", [""])[0])]
    except (ValueError, IndexError):
        return {"error": "That league match has gone. Run the league again."}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self.send(PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/api/bots":
            self.send_json(bots())
        elif url.path == "/api/match":
            self.send_json(match(parse_qs(url.query)))
        elif url.path == "/api/league":
            self.send_json(league(parse_qs(url.query)))
        elif url.path == "/api/league/match":
            self.send_json(league_match(parse_qs(url.query)))
        elif url.path == "/api/human/start":
            self.send_json(human_start(parse_qs(url.query)))
        elif url.path == "/api/human/move":
            self.send_json(human_move(parse_qs(url.query)))
        elif url.path == "/api/human/quit":
            self.send_json(human_quit())
        elif url.path == "/api/ping":
            self.send_json({"app": APP})
        else:
            self.send_error(404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/stop":
            self.send_error(404)
            return
        # Only our own page (or another arena starting up, which sends no Origin) may stop us.
        origin = self.headers.get("Origin")
        if origin and origin != f"http://{self.headers.get('Host')}":
            self.send_error(403)
            return
        human_quit()
        self.send_json({"ok": True})
        threading.Thread(target=self.server.shutdown).start()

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


def stop_old_arena(port):
    """If an older arena is using this port, ask it to stop. True if it did."""
    base = f"http://127.0.0.1:{port}"
    try:
        with urlopen(f"{base}/api/ping", timeout=1) as r:
            if json.load(r).get("app") != APP:
                return False
        urlopen(Request(f"{base}/api/stop", method="POST"), timeout=2).close()
    except (OSError, ValueError):
        return False  # something else is using this port
    print("Stopped the arena that was already running.")
    return True


def open_server(port):
    try:
        return HTTPServer(("127.0.0.1", port), Handler)  # this computer only
    except OSError:
        return None


def main():
    server = None
    for port in range(8000, 8020):
        server = open_server(port)
        if server is None and stop_old_arena(port):
            for _ in range(20):  # give the old one a moment to let go of the port
                time.sleep(0.25)
                server = open_server(port)
                if server:
                    break
        if server:
            break
    else:
        raise SystemExit("Couldn't find a free port between 8000 and 8019.")

    url = f"http://127.0.0.1:{port}/"
    print(f"Coin Chase arena running at {url}")
    print("To stop it, press Stop arena on the page, or Ctrl+C here.")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    server.server_close()
    print("\nArena stopped. You can close this window.")


if __name__ == "__main__":
    main()
