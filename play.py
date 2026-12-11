"""Coin Chase: two bots race around a grid eating coins.

Usage:
    python3 play.py glenn partner        # best of 5, then opens the replay
    python3 play.py greedy_bot random_bot --games 3
"""

import argparse
import importlib.util
import json
import random
import traceback
import webbrowser
from pathlib import Path

WIDTH = 15
HEIGHT = 15
COINS = 20
MAX_TURNS = 200
MOVES = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0), "stay": (0, 0)}

HERE = Path(__file__).parent


def load_bot(name):
    path = HERE / "bots" / f"{name}.py"
    if not path.exists():
        raise SystemExit(f"No bot called '{name}'. Looked for {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "move"):
        raise SystemExit(f"{path} needs a function called move(state)")
    return module.move


def place_coins(rng):
    """Mirror-image coins, so neither corner gets an easier board."""
    start_a, start_b = (0, 0), (WIDTH - 1, HEIGHT - 1)
    centre = (WIDTH // 2, HEIGHT // 2)
    coins = set()
    while len(coins) < COINS:
        x, y = rng.randrange(WIDTH), rng.randrange(HEIGHT)
        mirror = (WIDTH - 1 - x, HEIGHT - 1 - y)
        if (x, y) in (start_a, start_b, centre) or (x, y) in coins:
            continue
        coins.add((x, y))
        coins.add(mirror)
    return coins


def ask_bot(bot, state, name, log):
    """Ask a bot for its move. Crashes and nonsense mean it stays put."""
    try:
        choice = bot(json.loads(json.dumps(state)))  # a copy, so bots can't cheat
    except Exception:
        log.append(f"turn {state['turn']}: {name} crashed\n{traceback.format_exc()}")
        return "stay"
    if choice not in MOVES:
        log.append(f"turn {state['turn']}: {name} returned {choice!r}, which isn't a move")
        return "stay"
    return choice


def step(pos, move):
    dx, dy = MOVES[move]
    x, y = pos[0] + dx, pos[1] + dy
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        return (x, y)
    return pos  # walking into a wall just means staying put


def play_game(bot_a, bot_b, names, seed, swap, log):
    rng = random.Random(seed)
    coins = place_coins(rng)
    pos = [(0, 0), (WIDTH - 1, HEIGHT - 1)]
    if swap:  # swap corners every other game, so neither bot always gets the same one
        pos.reverse()
    score = [0.0, 0.0]
    frames = [{"pos": pos[:], "coins": sorted(coins), "score": score[:]}]

    for turn in range(1, MAX_TURNS + 1):
        if not coins:
            break
        moves = []
        for i, bot in enumerate((bot_a, bot_b)):
            state = {
                "me": list(pos[i]),
                "opponent": list(pos[1 - i]),
                "coins": [list(c) for c in sorted(coins)],
                "my_score": score[i],
                "opponent_score": score[1 - i],
                "width": WIDTH,
                "height": HEIGHT,
                "turn": turn,
                "max_turns": MAX_TURNS,
            }
            moves.append(ask_bot(bot, state, names[i], log))

        pos = [step(pos[0], moves[0]), step(pos[1], moves[1])]
        if pos[0] == pos[1] and pos[0] in coins:
            score[0] += 0.5
            score[1] += 0.5
            coins.discard(pos[0])
        for i in (0, 1):
            if pos[i] in coins:
                score[i] += 1
                coins.discard(pos[i])
        frames.append({"pos": pos[:], "coins": sorted(coins), "score": score[:], "moves": moves})

    return {"seed": seed, "score": score, "frames": frames}


def fmt(n):
    return f"{n:g}"


def main():
    parser = argparse.ArgumentParser(description="Coin Chase")
    parser.add_argument("bot_a")
    parser.add_argument("bot_b")
    parser.add_argument("--games", type=int, default=5)
    parser.add_argument("--seed", type=int, help="pick the coin layouts (same seed = same boards)")
    parser.add_argument("--no-open", action="store_true", help="don't open the replay in a browser")
    args = parser.parse_args()

    names = [args.bot_a, args.bot_b]
    bot_a, bot_b = load_bot(args.bot_a), load_bot(args.bot_b)
    base = args.seed if args.seed is not None else random.randrange(1_000_000)

    log, games, wins = [], [], [0, 0]
    for g in range(args.games):
        game = play_game(bot_a, bot_b, names, base + g, g % 2 == 1, log)
        games.append(game)
        a, b = game["score"]
        if a != b:
            wins[0 if a > b else 1] += 1
        result = names[0] if a > b else names[1] if b > a else "draw"
        print(f"Game {g + 1}: {names[0]} {fmt(a)} - {fmt(b)} {names[1]}   ({result})")

    print()
    if wins[0] == wins[1]:
        print(f"It's a tie, {wins[0]} games each.")
    else:
        w = 0 if wins[0] > wins[1] else 1
        print(f"{names[w]} wins {wins[w]}-{wins[1 - w]}!")

    if log:
        print(f"\n{len(log)} problem(s) with the bots. First one:\n{log[0]}")

    template = (HERE / "replay_template.html").read_text()
    data = {"names": names, "width": WIDTH, "height": HEIGHT, "games": games}
    out = HERE / "replay.html"
    out.write_text(template.replace("/*GAME_DATA*/null", json.dumps(data)))
    print(f"\nReplay: {out}")
    if not args.no_open:
        webbrowser.open(out.as_uri())


if __name__ == "__main__":
    main()
