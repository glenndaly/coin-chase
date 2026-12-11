#!/bin/bash
# Double-click this in Finder to start the Coin Chase arena.
# It opens in your browser. Press "Stop arena" on the page when you're done.
cd "$(dirname "$0")" || exit 1
python3 arena.py
