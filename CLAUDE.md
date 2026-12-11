# Coin Chase

A tiny game for learning Claude Code. Two bots in `bots/` race to eat coins on a grid; `play.py` runs the match and writes `replay.html`. The rules and the `state` a bot receives are in README.md.

The people using this are often new to coding. Explain things in plain English, keep answers short, and say what you changed and why in a sentence or two.

- Bot changes go in the player's own file in `bots/`. Don't edit someone else's bot or `play.py` unless asked; changing the game to help one bot would be cheating.
- A bot must stay a single file with a `move(state)` function, using only the Python standard library.
- After changing a bot, test it: `python3 play.py <bot> greedy_bot --no-open`, then report the score. `python3 play.py --league` plays every bot against every other.
