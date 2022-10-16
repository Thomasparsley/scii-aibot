from sc2 import maps  # type: ignore
from sc2.main import run_game  # type: ignore
from sc2.player import Bot, Computer  # type: ignore
from sc2.data import Race, Difficulty  # type: ignore

# Load bot
from parsley_botV1 import ParsleyBot as ParsleyBot_V1
from parsley_bot import ParsleyBot as ParsleyBot_V2

# Start game
if __name__ == "__main__":
    run_game(
        maps.get("sc2-ai-cup-2022"),
        [
            Bot(
                Race.Terran,  # type: ignore
                ParsleyBot_V1(),
                name=f"V1",
            ),
            Bot(
                Race.Terran,  # type: ignore
                ParsleyBot_V2(),
                name=f"ParsleyBot V2",
            ),
            # Computer(sc2.Race.Terran, Difficulty.Hard),
        ],
        realtime=False,
    )
