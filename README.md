# Coin Chase

Two bots race around a grid eating coins. Most coins wins.

## Play a match

```
python3 play.py glenn partner
```

That plays 5 games, prints the scores, and opens a replay in your browser.

You can pit any two bots in the `bots/` folder against each other:

```
python3 play.py partner greedy_bot
```

## Pick bots in your browser

Double-click **Coin Chase Arena** (the `Coin Chase Arena.command` file) in this folder, or run:

```
python3 arena.py
```

This opens a page where you choose two bots and press **Play match** to watch them. It reads the bots again each time, so you can change a bot and play straight away. **Rematch** replays the same boards, which is the fairest way to see if a change helped. Pick **You (keyboard)** as the blue player to play against a bot yourself, using the arrow keys or WASD. **Wait for me** gives you as long as you like for each move. The **League** tab plays every bot against every other and shows the table; click any result to watch that match. When you're done, press **Stop arena** at the top of the page. Starting it again while it's already running simply replaces the old copy.

## Play a league

```
python3 play.py --league
```

Every bot in `bots/` plays every other bot, best of 5. A match win is 3 points and a draw is 1. Ties on points are split by total coins eaten.

Make as many bots as you like. Each file in `bots/` is a bot, and its file name is its name. Start a name with `_` to keep a bot out of the league while you work on it.

## The rules

- The board is 15 × 15. The bots start in opposite corners.
- There are 20 coins, laid out as a mirror image so neither side gets an easier board.
- Every turn, both bots pick a move at the same time: `up`, `down`, `left`, `right` or `stay`.
- Landing on a coin scores 1 point. If both bots land on the same coin at once, they get half each.
- The game ends when the coins run out, or after 200 turns.
- Walking into a wall, crashing, or returning nonsense just means your bot stays put that turn.

## Writing a bot

A bot is one file in `bots/` with one function, `move(state)`, that returns a move.
`state` tells you everything about the board:

| key | what it is |
|---|---|
| `me` | your position, `[x, y]` |
| `opponent` | the other bot's position |
| `coins` | every coin left, a list of `[x, y]` |
| `my_score`, `opponent_score` | the scores so far |
| `width`, `height` | the board size (15) |
| `turn`, `max_turns` | which turn it is, out of 200 |

`[0, 0]` is the top-left corner. `x` goes right, `y` goes down, so `"up"` makes `y` smaller.

## Bots to beat

- `random_bot`: wanders about at random.
- `greedy_bot`: always heads for the nearest coin.

## Things to ask Claude

You don't have to write any code. Open Claude Code in this folder and try:

- "Explain how this game works."
- "Make partner.py go for the nearest coin."
- "Play partner against greedy_bot and tell me who wins."
- "My bot keeps chasing coins the other bot is closer to. Make it go for coins it can reach first."
- "Why did my bot lose game 3?"
- "Make me a new bot called sneaky that tries to steal coins near the other bot, then run the league."

## The arena

Every push to GitHub plays the league automatically. To see the table, open the repo on GitHub, click **Actions**, then the latest **League** run.

To share a bot, ask Claude: "Push my bot to GitHub."
