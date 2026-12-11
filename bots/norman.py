"""Norman only moves in straight lines.

He keeps walking the way he's facing. He only turns when he can see a coin
dead ahead in the new direction, or when he walks into a wall.
"""

DIRECTIONS = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}

facing = None  # the way Norman is walking; remembered between turns


def coin_ahead(x, y, direction, coins, width, height):
    """How many steps to the first coin straight ahead, or None if there isn't one."""
    dx, dy = DIRECTIONS[direction]
    steps = 0
    while True:
        x, y = x + dx, y + dy
        steps += 1
        if not (0 <= x < width and 0 <= y < height):
            return None
        if (x, y) in coins:
            return steps


def move(state):
    global facing
    if state["turn"] == 1:
        facing = None  # a new game

    x, y = state["me"]
    w, h = state["width"], state["height"]
    coins = {tuple(c) for c in state["coins"]}
    if not coins:
        return "stay"

    # 1. Can he see a coin straight ahead in any direction? Go for the closest one.
    #    If two are just as close, keep going the same way rather than turn.
    seen = {d: coin_ahead(x, y, d, coins, w, h) for d in DIRECTIONS}
    seen = {d: steps for d, steps in seen.items() if steps is not None}
    if seen:
        facing = min(seen, key=lambda d: (seen[d], d != facing))
        return facing

    # 2. Nothing in sight: carry on straight, unless there's a wall in the way.
    if facing:
        dx, dy = DIRECTIONS[facing]
        if 0 <= x + dx < w and 0 <= y + dy < h:
            return facing

    # 3. Pick a new line: walk towards the nearest coin's row or column,
    #    so it comes into view and he can turn to face it.
    cx, cy = min(coins, key=lambda c: abs(c[0] - x) + abs(c[1] - y))
    if abs(cx - x) >= abs(cy - y):
        facing = "right" if cx > x else "left"
    else:
        facing = "down" if cy > y else "up"
    return facing
