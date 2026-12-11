"""Coin Chase arena: pick two bots in your browser and watch them play.

Usage:
    python3 arena.py

It opens a page where you choose the bots and press Play. Bots are re-read
every time you press Play, so you can change a bot and play again straight away.
Press Ctrl+C in the terminal to stop it.
"""

import html
import json
import random
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import play

STYLE = """
<style>
  .pick { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-bottom: 8px; }
  .pick select, .pick input {
    font: inherit; font-size: 14px; padding: 6px 8px; border-radius: 8px;
    border: 1px solid var(--grid); background: var(--panel); color: var(--ink);
  }
  .pick input { width: 56px; }
  .pick .vs { color: var(--muted); }
  .summary { font-weight: 600; margin: 4px 0 12px; }
  .problem { color: var(--b); font-size: 14px; white-space: pre-wrap; margin: 0 0 12px; }
</style>
"""

PICKER = """
<h1>Coin Chase</h1>
<form class="pick" method="get" action="/">
  <span class="dot" style="background:var(--a)"></span>
  <select name="a">{options_a}</select>
  <span class="vs">vs</span>
  <select name="b">{options_b}</select>
  <span class="dot" style="background:var(--b)"></span>
  <label>Games <input type="number" name="games" min="1" max="15" value="{games}"></label>
  <button type="submit" class="on">Play</button>
</form>
<div class="summary">{summary}</div>
{problem}
"""


def options(bots, chosen):
    return "".join(
        f'<option{" selected" if b == chosen else ""}>{html.escape(b)}</option>' for b in bots
    )


def build_page(query):
    bots = play.all_bots()
    a = query.get("a", [bots[0]])[0]
    b = query.get("b", [bots[1] if len(bots) > 1 else bots[0]])[0]
    try:
        games = max(1, min(15, int(query.get("games", ["5"])[0])))
    except ValueError:
        games = 5

    # Only allow bots that really exist in bots/.
    if a not in bots or b not in bots:
        a, b = bots[0], bots[1] if len(bots) > 1 else bots[0]

    names, log, problem = [a, b], [], ""
    try:
        played, wins, _ = play.play_match(names, games, random.randrange(1_000_000), log, verbose=False)
    except BaseException as e:  # a bot that won't even load (typo, missing move...)
        return error_page(bots, a, b, games, f"Couldn't load a bot: {e}")

    if wins[0] == wins[1]:
        summary = f"It's a tie, {wins[0]} games each."
    else:
        w = 0 if wins[0] > wins[1] else 1
        summary = f"{names[w]} wins {wins[w]}-{wins[1 - w]}!"
    if log:
        problem = f'<p class="problem">{len(log)} problem(s) with the bots. First one:\n{html.escape(log[0])}</p>'

    picker = PICKER.format(
        options_a=options(bots, a), options_b=options(bots, b), games=games,
        summary=html.escape(summary), problem=problem,
    )
    template = (play.HERE / "replay_template.html").read_text()
    data = {"names": names, "width": play.WIDTH, "height": play.HEIGHT, "games": played}
    return (
        template.replace("<h1>Coin Chase</h1>", picker, 1)
        .replace("/*GAME_DATA*/null", json.dumps(data))
        .replace("</head>", STYLE + "</head>", 1)
    )


def error_page(bots, a, b, games, message):
    picker = PICKER.format(
        options_a=options(bots, a), options_b=options(bots, b), games=games,
        summary="", problem=f'<p class="problem">{html.escape(message)}</p>',
    )
    template = (play.HERE / "replay_template.html").read_text()
    head = template.split("</head>")[0] + STYLE + "</head>"
    return f"{head}<body><main>{picker}</main></body></html>"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path != "/":
            self.send_error(404)
            return
        body = build_page(parse_qs(url.query)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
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
