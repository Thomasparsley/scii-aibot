from typing import Callable, Optional, List, Coroutine, Any, Type

from sc2.unit import Unit  # type: ignore
from sc2.bot_ai import BotAI  # type: ignore
from sc2.ids.unit_typeid import UnitTypeId  # type: ignore


STATE_PRINT_DEBUG = True

MAX_WORKER_AMOUNT = 80
MAX_SUPPLY = 200


class Transition:
    """Represents a transition function from one state to another."""

    function: Callable[["ParsleyBot"], Coroutine[Any, Any, bool]]
    state: Type["State"]

    def __init__(
        self,
        function: Callable[["ParsleyBot"], Coroutine[Any, Any, bool]],
        state: Type["State"],
    ):
        self.function = function
        self.state = state


async def invert_transition_fn(
    bot: "ParsleyBot", fn: Callable[["ParsleyBot"], Coroutine[Any, Any, bool]]
):
    result = await fn(bot)
    return not result


class State:
    """Represents a state of the bot."""

    name: str
    description: str
    transitions: List[Transition] = []

    async def next_state(self, bot: "ParsleyBot") -> Optional[Type["State"]]:
        for transition in self.transitions:
            if await transition.function(bot):
                return transition.state

        return None

    async def do(self, bot: "ParsleyBot"):
        pass


async def transition_expand(bot: "ParsleyBot") -> bool:
    if not bot.can_afford(UnitTypeId.COMMANDCENTER) or bot.already_pending(
        UnitTypeId.COMMANDCENTER
    ):
        return False

    if bot.townhalls.amount == 2 and bot.supply_used < 60:
        return False

    if bot.townhalls.amount == 3 and bot.supply_used < 80:
        return False

    if bot.townhalls.amount >= 4:
        return False

    return True


async def transition_defend(bot: "ParsleyBot") -> bool:
    for cc in bot.townhalls.ready:
        for enemy in bot.all_enemy_units:
            if cc.distance_to(enemy) < 15:
                return True

    return False


async def invert_transition_expand(bot: "ParsleyBot") -> bool:
    return await invert_transition_fn(bot, transition_expand)


async def invert_transition_defend(bot: "ParsleyBot") -> bool:
    return await invert_transition_fn(bot, transition_defend)


class MineralsGatheringMixin(State):
    name = "Minerals Gathering"

    async def do(self, bot: "ParsleyBot") -> None:
        for scv in bot.workers.idle:
            try:
                cc = bot.townhalls.ready.closest_to(scv.position)
                if not cc:
                    continue

                scv.gather(bot.mineral_field.closest_to(cc))
            except:
                continue


"""
class Attack(State):
    name = "Attack"

class Explore(State):
    name = "Explore"
"""


def closest_cc(unit: "Unit", bot: "ParsleyBot") -> tuple["Unit", float]:
    result = None
    result_distance = 0

    for cc in bot.townhalls.ready:
        distance = cc.distance_to(unit)

        if not result:
            result = cc
            result_distance = distance
        elif distance < result_distance:
            result = cc
            result_distance = distance

    return result, result_distance  # type: ignore


class Defend(State):
    name = "Defend"

    async def do(self, bot: "ParsleyBot") -> None:
        enemies = bot.enemy_units

        for unit in bot.units:
            if unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC}:
                continue

            cc, distance_to_cc = closest_cc(unit, bot)
            if distance_to_cc < 13:
                unit.move(cc)
                continue

            in_sight = enemies.closer_than(unit.sight_range, unit)
            if in_sight.amount > 0:
                if not unit.is_idle:
                    continue

                unit.attack(in_sight.random)


class Expand(MineralsGatheringMixin):
    name = "Expand"

    async def do(self, bot: "ParsleyBot") -> None:
        await super().do(bot)

        await bot.expand_now()


class Build(MineralsGatheringMixin):
    name = "Build"

    async def do(self, bot: "ParsleyBot") -> None:
        await super().do(bot)
        await self.build_supply_depots(bot)
        await self.build_barracks(bot)
        self.army_training(bot)

    async def build_supply_depots(self, bot: "ParsleyBot"):
        if bot.workers.amount < 1:
            return

        if bot.supply_left > 11 or bot.supply_used >= MAX_SUPPLY:
            return

        can_afford, already_pending = bot.can_build(UnitTypeId.SUPPLYDEPOT)
        if not can_afford or already_pending:
            return

        await bot.build_building(UnitTypeId.SUPPLYDEPOT)

    async def build_barracks(self, bot: "ParsleyBot"):
        if bot.workers.amount < 1:
            return

        cc_ammount = bot.townhalls.amount
        barracks_amount = bot.structures(UnitTypeId.BARRACKS).amount

        if bot.tech_requirement_progress(UnitTypeId.BARRACKS) != 1:
            return

        if cc_ammount == 1 and barracks_amount >= 3:
            return
        elif cc_ammount == 2 and barracks_amount >= 4:
            return
        elif barracks_amount >= 6:
            return

        if not bot.can_afford(UnitTypeId.BARRACKS):
            return

        await bot.build_building(UnitTypeId.BARRACKS)

    def army_training_barracks(self, bot: "ParsleyBot"):
        if bot.barracks_amount() > 0:
            if bot.can_afford(UnitTypeId.MARAUDER):
                bot.train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARAUDER)

            if bot.can_afford(UnitTypeId.MARINE):
                bot.train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARINE)

    def army_training(self, bot: "ParsleyBot"):
        self.army_training_barracks(bot)


Defend.transitions = [
    Transition(invert_transition_defend, Build),
]
Expand.transitions = [
    Transition(transition_defend, Defend),
    Transition(invert_transition_expand, Build),
]
Build.transitions = [
    Transition(transition_defend, Defend),
    Transition(transition_expand, Expand),
]


class ParsleyBot(BotAI):
    bot_state: State = Build()

    def __init__(self) -> None:
        super().__init__()
        self.raw_affects_selection = True

    def barracks_amount(self):
        return self.structures(UnitTypeId.BARRACKS).ready.amount

    def factory_amount(self):
        return self.structures(UnitTypeId.BARRACKS).ready.amount

    def starport_amount(self):
        return self.structures(UnitTypeId.STARPORT).ready.amount

    def engineering_bay_amount(self):
        return self.structures(UnitTypeId.ENGINEERINGBAY).ready.amount

    async def build_building(self, building_type: "UnitTypeId"):
        try:
            cc = self.townhalls.ready.random
        except:
            return

        position = await self.find_placement(
            building_type, near=cc.position, placement_step=10, max_distance=30
        )

        if not position:
            return

        await self.build(building_type, near=position, placement_step=10)

    def train_unit(self, from_structure: "UnitTypeId", unit: "UnitTypeId"):
        try:
            structure = self.structures(from_structure).idle.random
            structure.train(unit)
        except:
            pass

    def can_build(self, building_type: "UnitTypeId"):
        can_afford = self.can_afford(building_type)
        already_pending = self.already_pending(building_type)

        return can_afford, already_pending

    async def next_state(self) -> Optional[Type["State"]]:
        return await self.bot_state.next_state(self)

    async def on_step(self, iteration: int) -> None:
        next_state = await self.next_state()

        if next_state:
            if STATE_PRINT_DEBUG:
                state_change = (
                    f"From state {self.bot_state.name} to state {next_state.name}."
                )
                print(state_change)
                await self.chat_send(state_change, team_only=True)

            self.bot_state = next_state()

        await self.bot_state.do(self)
