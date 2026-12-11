"""Partner's bot. Ask Claude to change it!"""

import random


def move(state):
    return random.choice(["up", "down", "left", "right"])
