"""Magpie borrows the best ideas from the other bots, and was trained to use them well.

Before every move it plays the rest of the game out in its head, imagining the
opponent heads for its nearest coin like greedy_bot, and picks the coin that
gives the best final score. It only goes for coins it can reach first, and when
two moves are just as good it takes the one that picks up coins on the way,
like norman. Its settings came from thousands of practice games.
"""

MOVES = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}


def dist(a, b):
    """Steps from a to b (no diagonals)."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def nearest(pos, coins):
    return min(coins, key=lambda c: dist(pos, c))


def step_towards(pos, target):
    """One step towards target, sideways first, the way greedy_bot moves."""
    x, y = pos
    tx, ty = target
    if tx != x:
        return (x + (1 if tx > x else -1), y)
    if ty != y:
        return (x, y + (1 if ty > y else -1))
    return pos


def ours(me, opp, coins):
    """Coins we reach strictly before the opponent. If there are none, all of them.
    (Training found tied races aren't worth chasing.)"""
    return [c for c in coins if dist(me, c) < dist(opp, c)] or coins


def imagine(me, opp, coins, first, turns):
    """Play the rest of the game in our head. We go to `first`, then keep taking
    the nearest coin we reach first; the opponent heads for its nearest coin.
    Returns our coins minus theirs."""
    left, score, target = list(coins), 0.0, first
    for _ in range(turns):
        if not left:
            break
        if target not in left:
            target = nearest(me, ours(me, opp, left))
        me, opp = step_towards(me, target), step_towards(opp, nearest(opp, left))
        if me == opp and me in left:  # both land on it: half each, so no difference
            left.remove(me)
            continue
        if me in left:
            score += 1
            left.remove(me)
        if opp in left:
            score -= 1
            left.remove(opp)
    return score


def move(state):
    me, opp = tuple(state["me"]), tuple(state["opponent"])
    coins = [tuple(c) for c in state["coins"]]
    if not coins:
        return "stay"

    # 1. Pick the coin whose imagined game ends best. Ties go to the nearer coin.
    turns_left = state["max_turns"] - state["turn"] + 1
    target = max(coins, key=lambda c: (imagine(me, opp, coins, c, turns_left), -dist(me, c)))

    # 2. Step towards it. If two steps are just as short, take the one that
    #    lands on a coin, or has more coins in a straight line ahead (norman's idea).
    w, h, coinset = state["width"], state["height"], set(coins)
    options = []
    for name, (dx, dy) in MOVES.items():
        nxt = (me[0] + dx, me[1] + dy)
        if 0 <= nxt[0] < w and 0 <= nxt[1] < h and dist(nxt, target) < dist(me, target):
            steps = abs(target[0] - me[0]) if dx else abs(target[1] - me[1])
            in_line = sum((me[0] + dx * i, me[1] + dy * i) in coinset for i in range(1, steps + 1))
            options.append(((nxt in coinset, in_line), name))
    return max(options)[1]
