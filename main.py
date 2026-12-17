"""PHANTOM entry point.

    python main.py          # play
    python main.py 1234     # replay the maze generated from seed 1234 (handy for demos)
"""
import sys

from game import Game

if __name__ == "__main__":
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else None
    Game(seed).run()
