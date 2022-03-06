import random

from sc2.bot_ai import BotAI
from sc2.position import Point2

from sc2.ids.unit_typeid import UnitTypeId
from sc2.ids.ability_id import AbilityId

from sc2.unit import Unit

MAX_WORKER_AMOUNT = 80
MAX_SUPPLY = 200
MIN_ARMY_SIZE = 20


class EmptyBot(BotAI):

    async def on_step(self, iteration):
        pass