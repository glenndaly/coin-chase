"""Wanders about at random. Easy to beat."""

import random


def move(state):
    return random.choice(["up", "down", "left", "right"])
