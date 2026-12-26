"""Glenn's bot thinks ahead: "if I go for that coin next, how does the game end?"

For each of the closest coins it plays the rest of the game out in its head,
expecting the opponent to always chase its nearest coin (like greedy_bot).
Then it heads for the coin that leaves it furthest in front. In its head, it
likes coins that sit in a bunch and mostly skips ones the opponent gets first.
"""

LOOK_AT = 8   # how many of the closest coins to try as the next target
BUNCH = 0.2   # how much nearby coins matter
LOST = 0.3    # what a coin is worth if the opponent gets there first


def dist(a, b):
    """Steps from a to b (no diagonals)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def nearest(spot, coins):
    return min(coins, key=lambda c: dist(spot, c))


def best_looking(me, opponent, coins):
    """The coin that looks best at a glance: close, in a bunch, and winnable."""
    def score(coin):
        steps = dist(me, coin)
        bunch = sum(1 / dist(coin, c) for c in coins if c != coin)
        value = (1 + BUNCH * bunch) / steps
        return value * LOST if dist(opponent, coin) < steps else value
    return max(coins, key=score)


def step_towards(spot, target, sideways_first=True):
    x, y = spot
    tx, ty = target
    if tx != x and (sideways_first or ty == y):
        return (x + (1 if tx > x else -1), y)
    if ty != y:
        return (x, y + (1 if ty > y else -1))
    return spot


def imagine(me, opponent, coins, target, sideways_first, turns):
    """Play on to the end, going for `target` first. Returns how far ahead we finish."""
    coins = list(coins)
    lead = 0
    for turn in range(turns):
        if not coins:
            break
        if target not in coins:
            target = best_looking(me, opponent, coins)
            sideways_first = True
        me = step_towards(me, target, sideways_first)
        opponent = step_towards(opponent, nearest(opponent, coins))
        # Landing on the same coin together splits it, so the lead doesn't change.
        # Coins we grab early count a tiny bit extra, in case we guessed wrong.
        if me in coins:
            coins.remove(me)
            if me != opponent:
                lead += 1 - turn / 1000
        if opponent in coins:
            coins.remove(opponent)
            lead -= 1 - turn / 1000
    return lead


def move(state):
    me, opponent = tuple(state["me"]), tuple(state["opponent"])
    coins = [tuple(c) for c in state["coins"]]
    if not coins:
        return "stay"

    turns = state["max_turns"] - state["turn"] + 1
    options = [
        (target, sideways_first)
        for target in sorted(coins, key=lambda c: dist(me, c))[:LOOK_AT]
        for sideways_first in (True, False)
    ]
    target, sideways_first = max(
        options, key=lambda o: imagine(me, opponent, coins, o[0], o[1], turns)
    )

    x, y = step_towards(me, target, sideways_first)
    return {(0, -1): "up", (0, 1): "down", (-1, 0): "left", (1, 0): "right"}[(x - me[0], y - me[1])]
