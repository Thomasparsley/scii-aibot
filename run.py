import sc2
import sys
from __init__ import run_ladder_game
from sc2 import Race, Difficulty
from sc2.player import Bot, Computer

# Load bot
from parsley_bot import ParsleyBot
bot = Bot(Race.Terran, ParsleyBot())

# Start game
if __name__ == '__main__':
    if "--LadderServer" in sys.argv:
        # Ladder game started by LadderManager
        print("Starting ladder game...")
        result, opponentid = run_ladder_game(bot)
        print(result, " against opponent ", opponentid)
    else:
        # Local game
        print("Starting local game...")
        sc2.run_game(sc2.maps.get("sc2-ai-cup-2022"), [
            Bot(sc2.Race.Terran, ParsleyBot()),
            Computer(sc2.Race.Terran, sc2.Difficulty.VeryHard)
        ], realtime=False)
