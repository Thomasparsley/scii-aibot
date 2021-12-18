import sc2
import sys
from __init__ import run_ladder_game
from sc2 import Race, Difficulty
from sc2.player import Bot, Computer

# Load bot
from marinerush_bot import MarineRush
bot = Bot(Race.Terran, MarineRush())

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
        sc2.run_game(sc2.maps.get("sc2-ai-cup-2021"), [
            Bot(sc2.Race.Terran, MarineRush()),
            Computer(sc2.Race.Terran, sc2.Difficulty.Hard)
        ], realtime=False)
