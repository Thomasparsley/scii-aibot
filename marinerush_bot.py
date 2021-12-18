from logging import FATAL
import sc2
from sc2.bot_ai import BotAI
from sc2.data import Target
from sc2.player import Bot, Computer
from sc2.position import Point2

from sc2.ids.unit_typeid import UnitTypeId
from sc2.ids.ability_id import AbilityId
from sc2.ids.upgrade_id import UpgradeId

from sc2.unit import Unit
from sc2.units import Units


# TODO:
# Build enginere bay <-- DONE
# Also build missile turrent
# Build starport max 2 and medivac for heilng and logic for medivac <-- DONE
# Also start producing helion, max 10

class MarineRush(BotAI):

    async def on_step(self, iteration):
        """Method executed by each iteration of the game."""

        CCs: Units = self.townhalls(UnitTypeId.COMMANDCENTER)

        if not CCs:
            target = self.structures.random_or(
                self.enemy_start_locations[0]).position

            for worker in self.workers:
                worker.attack(target)

            return
        else:
            cc: Unit = CCs.first

        await self.distribute_workers()

        await self.train_scv(cc)
        await self.supply_depot_build()
        await self.refinery_build(cc)

        await self.barracks_build()
        await self.starport_build()
        await self.factory_build()
        await self.bay_build()

        await self.research()
        await self.army_traing()

        await self.refinery_gather()
        await self.gather_minerals(cc)

        await self.attack()
        await self.army_strategy()
        await self.ccs_defense()
        await self.expand()

    async def train_scv(self, cc: Unit):
        """Method for training SCV."""
        if not self.can_afford(UnitTypeId.SCV) or not cc.is_idle:
            return

        if self.supply_workers <= self.townhalls.amount * 21 and self.supply_workers <= 60:
            cc.train(UnitTypeId.SCV)

    async def refinery_build(self, cc: Unit):
        if self.townhalls.ready.amount < 2:
            return

        if not self.can_afford(UnitTypeId.REFINERY) or self.already_pending(UnitTypeId.REFINERY):
            return

        if self.gas_buildings.amount >= self.townhalls.amount * 2:
            return

        vgs = self.vespene_geyser.closer_than(10, cc)

        for geyser in vgs:
            if self.gas_buildings.filter(lambda unit: unit.distance_to(geyser) < 1):
                continue

            worker: Unit = self.select_build_worker(geyser)

            if not worker:
                continue

            worker.build_gas(geyser)
            break

    async def refinery_gather(self):
        if self.gas_buildings.ready.amount < 1:
            return

        if self.townhalls.amount == 1 or self.vespene > 500:
            return
        elif self.townhalls.amount == 2 or self.vespene > 750:
            return
        elif self.vespene > 1000:
            return

        for refinery in self.gas_buildings:
            if refinery.assigned_harvesters < refinery.ideal_harvesters:

                worker: Units = self.workers.closer_than(10, refinery)
                if worker:
                    worker.random.gather(refinery)

    async def gather_minerals(self, cc: Unit):
        for scv in self.workers.idle:
            scv.gather(self.mineral_field.closest_to(cc))

    async def supply_depot_build(self):
        """Method for building supply depot."""

        if self.supply_left > 12 or self.already_pending(UnitTypeId.SUPPLYDEPOT):
            return

        if not self.can_afford(UnitTypeId.SUPPLYDEPOT):
            return

        if self.supply_used == 200:
            return

        for cc in self.townhalls.ready:
            position = None

            if self.supply_used <= 100:
                position = cc.position.towards(self.game_info.map_center, 7)
                position = await self.find_placement(UnitTypeId.SUPPLYDEPOT, near=position, placement_step=2)
            elif self.supply_used <= 150:
                position = cc.position.towards(self.game_info.map_center, 15)
                position = await self.find_placement(UnitTypeId.SUPPLYDEPOT, near=position, placement_step=2)
            elif self.supply_used <= 200:
                position = cc.position.towards(self.game_info.map_center, 20)
                position = await self.find_placement(UnitTypeId.SUPPLYDEPOT, near=position, placement_step=2)
            else:
                break

            if not position:
                continue

            if self.structures(UnitTypeId.BARRACKS).amount > 0 and \
                    self.structures(UnitTypeId.BARRACKS).closest_distance_to(position) <= 1:
                continue

            if self.structures(UnitTypeId.FACTORY).amount > 0 and \
                    self.structures(UnitTypeId.FACTORY).closest_distance_to(position) <= 1:
                continue

            await self.build(UnitTypeId.SUPPLYDEPOT, near=position)

    async def barracks_build(self):
        """Method for building barracks."""
        barracks_amount = self.structures(UnitTypeId.BARRACKS).amount

        if self.tech_requirement_progress(UnitTypeId.BARRACKS) != 1:
            return

        if barracks_amount > 5:
            return

        if not self.can_afford(UnitTypeId.BARRACKS) or self.already_pending(UnitTypeId.BARRACKS):
            return

        for cc in self.townhalls.ready:
            position = None

            if barracks_amount - 1 <= self.townhalls.ready.amount:
                position = cc.position.towards(self.game_info.map_center, 7)
                position = await self.find_placement(UnitTypeId.BARRACKS,
                                                     near=position,
                                                     placement_step=6)

            elif barracks_amount <= self.townhalls.ready.amount * 2 and self.townhalls.amount <= 2 and self.minerals >= 500:
                position = cc.position.towards(self.game_info.map_center, 7)
                position = await self.find_placement(UnitTypeId.BARRACKS, near=position,
                                                     placement_step=6)

            elif barracks_amount <= self.townhalls.ready.amount * 3 and self.minerals >= 1000:
                position = cc.position.towards(self.game_info.map_center, 13)
                position = await self.find_placement(UnitTypeId.BARRACKS, near=position,
                                                     placement_step=6)
            else:
                break

            if not position:
                continue

            can_be_placed = True
            for x in range(0, 3+2):
                for y in range(0, 3+2):
                    check = self.in_placement_grid(
                        Point2((position.x-2 + x, position.y-2 + y)))

                    if not check:
                        can_be_placed = False
                        break

                if not can_be_placed:
                    break

            if not can_be_placed:
                continue

            if self.structures.closest_distance_to(position) < 5:
                continue

            await self.build(UnitTypeId.BARRACKS, near=position)

    async def factory_build(self):
        """Method for building factory."""
        factory_amount = self.structures(UnitTypeId.FACTORY).amount

        if self.townhalls.amount < 2:
            return

        if self.tech_requirement_progress(UnitTypeId.FACTORY) != 1:
            return

        if factory_amount > 5:
            return

        if not self.can_afford(UnitTypeId.FACTORY) or self.already_pending(UnitTypeId.FACTORY):
            return

        for cc in self.townhalls.ready:
            position = None

            if factory_amount <= self.townhalls.ready.amount:
                position = cc.position.towards(self.game_info.map_center, 7)
                position = await self.find_placement(UnitTypeId.FACTORY, near=position, placement_step=6)
            elif factory_amount <= self.townhalls.ready.amount * 2 and self.minerals >= 1000:
                position = cc.position.towards(self.game_info.map_center, 13)
                position = await self.find_placement(UnitTypeId.FACTORY, near=position, placement_step=6)
            else:
                break

            if not position:
                continue

            if self.structures.closest_distance_to(position) < 5:
                continue

            await self.build(UnitTypeId.FACTORY, near=position)

    async def bay_build(self):
        """Method for building engineering bay."""
        bay = self.structures(UnitTypeId.ENGINEERINGBAY).amount

        if self.townhalls.amount < 2:
            return

        if self.tech_requirement_progress(UnitTypeId.ENGINEERINGBAY) != 1:
            return

        if bay >= 1:
            return

        if not self.can_afford(UnitTypeId.ENGINEERINGBAY) or self.already_pending(UnitTypeId.ENGINEERINGBAY):
            return

        for cc in self.townhalls.ready:
            position = None

            if bay <= self.townhalls.ready.amount:
                position = cc.position.towards(self.game_info.map_center, 7)
                position = await self.find_placement(UnitTypeId.ENGINEERINGBAY, near=position, placement_step=6)
            else:
                break

            if not position:
                continue

            if self.structures.closest_distance_to(position) < 5:
                continue

            await self.build(UnitTypeId.ENGINEERINGBAY, near=position)

    async def starport_build(self):
        """Method for building starport."""
        starport = self.structures(UnitTypeId.STARPORT).amount

        if self.tech_requirement_progress(UnitTypeId.STARPORT) != 1:
            return

        if starport > 2:
            return

        if not self.can_afford(UnitTypeId.STARPORT) or self.already_pending(UnitTypeId.STARPORT):
            return

        for cc in self.townhalls.ready:
            position = None

            if starport <= self.townhalls.ready.amount:
                position = cc.position.towards(self.game_info.map_center, 7)
                position = await self.find_placement(UnitTypeId.STARPORT, near=position, placement_step=6)
            else:
                break

            if not position:
                continue

            if self.structures.closest_distance_to(position) < 5:
                continue

            await self.build(UnitTypeId.STARPORT, near=position)

    async def army_traing(self):
        barracks_amount = await self.barracks_amount()
        starport_amount = await self.starport_amount()
        factory_amount = await self.factory_amount()

        marine_amount = self.units(UnitTypeId.MARINE).amount
        marauder_amount = self.units(UnitTypeId.MARAUDER).amount
        reaper_amount = self.units(UnitTypeId.REAPER).amount
        hellion_amount = self.units(UnitTypeId.HELLION).amount
        medivac_amount = self.units(UnitTypeId.MEDIVAC).amount
        viking_amount = self.units(UnitTypeId.VIKING).amount

        if barracks_amount > 0:
            # MARAUDER units
            if marauder_amount <= 15 and self.can_afford(UnitTypeId.MARAUDER):
                await self.train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARAUDER)

            # MARINE units
            if marine_amount <= 25 and self.can_afford(UnitTypeId.MARINE):
                await self.train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARINE)

            # REAPER units
            if self.can_afford(UnitTypeId.REAPER):
                if reaper_amount < marine_amount and reaper_amount < 5:
                    await self.train_unit(UnitTypeId.BARRACKS, UnitTypeId.REAPER)

        if starport_amount > 0:
            if medivac_amount <= 5 and self.can_afford(UnitTypeId.MEDIVAC):
                await self.train_unit(UnitTypeId.STARPORT, UnitTypeId.MEDIVAC)

            """ if viking_amount < 6 and self.can_afford(UnitTypeId.VIKI):
                await self.train_unit(UnitTypeId.STARPORT, UnitTypeId.VIKING) """

        if factory_amount > 0:
            # SIEGE TANK units
            if self.can_afford(UnitTypeId.SIEGETANK):
                await self.train_unit(UnitTypeId.FACTORY, UnitTypeId.SIEGETANK)

            if hellion_amount <= 5 and self.can_afford(UnitTypeId.HELLION):
                await self.train_unit(UnitTypeId.FACTORY, UnitTypeId.HELLION)

    async def train_unit(self, from_structure, unit):
        for barrack in self.structures(from_structure).idle:
            barrack.train(unit)

    async def research(self):
        if await self.barracks_amount() > 0:
            for barrack in self.structures(UnitTypeId.BARRACKS).idle:
                if self.can_afford(UnitTypeId.BARRACKSTECHLAB):
                    barrack.train(UnitTypeId.BARRACKSTECHLAB)
                    continue

            for techlab in self.structures(UnitTypeId.BARRACKSTECHLAB).ready.idle:
                if self.can_afford(UpgradeId.STIMPACK):
                    techlab.research(UpgradeId.STIMPACK)
                    continue

                """ if self.can_afford(UpgradeId.COMBATSHIELD):
                    techlab.research(UpgradeId.COMBATSHIELD)
                    continue """

        if self.townhalls.ready.amount < 2:
            return

        if await self.factory_amount() > 0:
            for factory in self.structures(UnitTypeId.FACTORY).idle:
                if self.can_afford(UnitTypeId.FACTORYTECHLAB):
                    factory.train(UnitTypeId.FACTORYTECHLAB)
                    continue

        if await self.bay_amount() > 0:
            for bay in self.structures(UnitTypeId.ENGINEERINGBAY).idle:
                if self.can_afford(UpgradeId.TERRANINFANTRYWEAPONSLEVEL1):
                    bay.research(UpgradeId.TERRANINFANTRYWEAPONSLEVEL1)
                    continue

                if self.can_afford(UpgradeId.TERRANINFANTRYARMORSLEVEL1):
                    bay.research(UpgradeId.TERRANINFANTRYARMORSLEVEL1)
                    continue

    async def barracks_amount(self):
        """Method for counting ready barracks."""
        return self.structures(UnitTypeId.BARRACKS).ready.amount

    async def factory_amount(self):
        """Method for counting ready factory."""
        return self.structures(UnitTypeId.FACTORY).ready.amount

    async def starport_amount(self):
        """Method for counting ready starport."""
        return self.structures(UnitTypeId.STARPORT).ready.amount

    async def bay_amount(self):
        """Method for counting ready starport."""
        return self.structures(UnitTypeId.ENGINEERINGBAY).ready.amount

    async def ccs_defense(self):
        """Method for defending CCs."""
        CCs: Units = self.townhalls

        if self.army_count < 1:
            return

        for cc in CCs:
            nearby_enemies = self.enemy_units.closer_than(20, cc)

            if not nearby_enemies:
                return

            for unit in self.units:
                if unit.type_id == UnitTypeId.SCV:
                    continue

                target = nearby_enemies.closest_to(cc)
                if not target:
                    return

                if unit.type_id == UnitTypeId.SIEGETANK:
                    if target.is_flying:
                        continue

                unit.attack(target)

    async def expand(self):
        if self.destructables:
            for cc in self.townhalls.ready:
                des = self.destructables.closest_to(cc)
                if des.distance_to(self.enemy_start_locations[0]) < 35:
                    continue

                for unit in self.units.idle:
                    if unit.type_id == UnitTypeId.SCV:
                        continue

                    unit.attack(des)

        if self.already_pending(UnitTypeId.COMMANDCENTER):
            return

        if not self.can_afford(UnitTypeId.COMMANDCENTER):
            return

        try:
            if self.townhalls.amount < 2:
                await self.expand_now()
            elif self.minerals >= 400 and self.townhalls.amount < 5:
                await self.expand_now()
        except:
            return

    async def attack(self):
        enemies = self.enemy_units.filter(
            lambda unit: unit.type_id != UnitTypeId.SCV
        )

        for unit in self.units:
            if unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC} or not unit.is_idle:
                continue

            if not enemies:
                continue

            in_range = enemies.in_attack_range_of(unit)
            if in_range:
                scvs = in_range({UnitTypeId.SCV})
                if scvs:
                    in_range = scvs

                e_min_hp = min(in_range,
                               key=lambda e: (e.health + e.shield, e.tag))

                if unit.type_id == UnitTypeId.SIEGETANK:
                    unit(AbilityId.SIEGEMODE_SIEGEMODE)
                    continue

                unit.attack(e_min_hp)
            else:
                friends = self.units.filter(
                    lambda unit: not (
                        unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC})
                ).closer_than(10, unit)
                if friends.amount < 5:
                    unit.move(self.units.filter(
                        lambda u: u.tag != unit.tag).closest_to(unit))

                if unit.type_id == UnitTypeId.SIEGETANK:
                    if unit.is_using_ability(AbilityId.SIEGEMODE_SIEGEMODE):
                        unit(AbilityId.SIEGEBREAKERSIEGE_SIEGEMODE)
                        continue

                if friends.amount < 30:
                    continue

                unit.attack(enemies.closest_to(unit))

    async def army_strategy(self):
        for medivac in self.units(UnitTypeId.MEDIVAC):
            min_hp = min(self.units,
                         key=lambda e: (e.health + e.shield, e.tag))

            if not min_hp:
                break

            medivac.move(min_hp)

        for marine in self.units(UnitTypeId.MARINE):
            if marine.health_percentage > 70 and self.enemy_units.in_attack_range_of(marine) \
                    and marine.in_ability_cast_range(AbilityId.BARRACKSTECHLABRESEARCH_STIMPACK):
                marine(AbilityId.BARRACKSTECHLABRESEARCH_STIMPACK)
