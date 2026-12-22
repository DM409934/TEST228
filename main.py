"""Forest Rivals - launcher."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fr.game import Game

if __name__ == "__main__":
    Game().run()
