"""Always heads for the nearest coin. The one to beat."""


def move(state):
    x, y = state["me"]
    coins = state["coins"]
    if not coins:
        return "stay"

    # Nearest coin, counting steps (no diagonals)
    cx, cy = min(coins, key=lambda c: abs(c[0] - x) + abs(c[1] - y))

    if cx > x:
        return "right"
    if cx < x:
        return "left"
    if cy > y:
        return "down"
    return "up"
