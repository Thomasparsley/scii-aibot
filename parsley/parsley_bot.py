import time
import random
from turtle import position

import sc2
from sc2.bot_ai import BotAI
from sc2.data import Target
from sc2.player import Bot, Computer
from sc2.position import Point2, Pointlike

from sc2.ids.unit_typeid import UnitTypeId
from sc2.ids.ability_id import AbilityId
from sc2.ids.upgrade_id import UpgradeId

from sc2.unit import Unit
from sc2.units import Units

UNIT_MOVE_DISTANCE = 0.1

# TODO:
# Missile turrent
#


class ParsleyBot(BotAI):

    async def on_step(self, iteration):
        await self.research()
        self.army_training()
        self.army_attack()
        self.army_strategy()
        await self.expand()

        if iteration % 10 == 0:
            await self.supply_depot_build()
            await self.build_engineering_bay()
            await self.build_starport()
            await self.build_factory()
            await self.build_barracks()

        self.train_scv()
        self.build_refinery()

        if iteration % 150 == 0:
            self.supply_depot_lower()
            await self.distribute_workers(5)

    def train_scv(self):
        if self.workers.amount >= 80:
            return

        cc: 'Unit' = None
        try:
            cc = self.townhalls.ready.random
        except:
            return

        if not cc:
            return

        if not self.can_afford(UnitTypeId.SCV) or self.already_pending(UnitTypeId.SCV) or \
                not cc.is_idle:
            return

        cc_ammount = self.townhalls.amount
        if cc_ammount >= 3:
            cc_ammount = 3

        if self.supply_workers <= cc_ammount * (20 - cc_ammount):
            cc.train(UnitTypeId.SCV)

    def build_refinery(self):
        barracks_amount = self.structures(UnitTypeId.BARRACKS).ready.amount
        factory_amount = self.structures(UnitTypeId.FACTORY).ready.amount

        if barracks_amount < 2 and factory_amount < 1:
            return

        if not self.can_afford(UnitTypeId.REFINERY) or self.already_pending(UnitTypeId.REFINERY):
            return

        cc = None

        try:
            cc = self.townhalls.ready.random
        except:
            return

        if not cc:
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

    def minerals_gather(self):
        for scv in self.workers.idle:
            try:
                cc = self.townhalls.ready.closest_to(scv.position)
                if not cc:
                    continue

                scv.gather(self.mineral_field.closest_to(cc))
            except:
                return

    def refinery_gather(self):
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

    async def supply_depot_build(self):
        if self.workers.amount < 1:
            return

        if self.supply_left > 11 or self.supply_used >= 200:
            return

        if not self.can_afford(UnitTypeId.SUPPLYDEPOT) or \
                self.already_pending(UnitTypeId.SUPPLYDEPOT):
            return

        cc: 'Unit' = None
        try:
            cc = self.townhalls.ready.random
        except:
            return

        map_center = self.game_info.map_center
        position = cc.position.towards(map_center, distance=5)

        await self.build(UnitTypeId.SUPPLYDEPOT, near=position)

    def supply_depot_lower(self):
        for depot in self.structures(UnitTypeId.SUPPLYDEPOT).ready:
            depot(AbilityId.MORPH_SUPPLYDEPOT_LOWER)

    async def _build_building(self, building_type: 'UnitTypeId'):
        cc: 'Unit' = None
        try:
            cc = self.townhalls.ready.random
        except:
            return

        map_center = self.game_info.map_center
        position = cc.position.towards(map_center, distance=8)

        possible_position_offset = Point2((2.5, -0.5))
        possible_position: 'Point2' = position + possible_position_offset
        possible_position_points = [
            (possible_position + Point2((x - 0.25, y - 0.25))).rounded for x in range(0, 5) for y in range(0, 5)
        ]

        if all(
            self.in_map_bounds(point) and
            self.in_placement_grid(point) and
            self.in_pathing_grid(point) for point in possible_position_points
        ):
            await self.build(building_type, near=position, placement_step=10)

    async def build_barracks(self):
        if self.workers.amount < 1:
            return

        cc_ammount = self.townhalls.amount
        barracks_amount = self.structures(UnitTypeId.BARRACKS).amount

        if self.tech_requirement_progress(UnitTypeId.BARRACKS) != 1:
            return

        if cc_ammount == 1 and barracks_amount >= 4:
            return
        elif cc_ammount == 2 and barracks_amount >= 5:
            return
        elif barracks_amount >= 7:
            return

        if not self.can_afford(UnitTypeId.BARRACKS):
            return

        await self._build_building(UnitTypeId.BARRACKS)

    async def build_factory(self):
        if self.workers.amount < 1:
            return

        cc_ammount = self.townhalls.amount
        factory_amount = self.structures(UnitTypeId.FACTORY).amount

        if self.tech_requirement_progress(UnitTypeId.FACTORY) != 1:
            return

        if self.minerals <= 400:
            return

        if cc_ammount == 1 and factory_amount >= 3:
            return
        elif cc_ammount == 2 and factory_amount >= 4:
            return
        elif factory_amount >= 5:
            return

        if not self.can_afford(UnitTypeId.FACTORY) or self.already_pending(UnitTypeId.FACTORY):
            return

        await self._build_building(UnitTypeId.FACTORY)

    async def build_starport(self):
        if self.workers.amount < 1:
            return

        starport_amount = self.structures(UnitTypeId.STARPORT).amount

        if self.tech_requirement_progress(UnitTypeId.STARPORT) != 1:
            return

        if self.minerals <= 400:
            return

        if starport_amount >= 2:
            return

        if not self.can_afford(UnitTypeId.STARPORT) or self.already_pending(UnitTypeId.STARPORT):
            return

        cc: 'Unit' = None
        try:
            cc = self.townhalls.ready.random
        except:
            return

        map_center = self.game_info.map_center
        position = cc.position.towards(map_center, distance=7)

        await self.build(UnitTypeId.STARPORT, near=position, placement_step=6)

    async def build_engineering_bay(self):
        if self.workers.amount < 1:
            return

        engineering_bay_amount = self.structures(
            UnitTypeId.ENGINEERINGBAY).amount
        barracks_amount = self.structures(UnitTypeId.BARRACKS).ready.amount

        if self.tech_requirement_progress(UnitTypeId.ENGINEERINGBAY) != 1:
            return

        if self.minerals <= 250:
            return

        if engineering_bay_amount >= 1 or barracks_amount < 1:
            return

        if not self.can_afford(UnitTypeId.ENGINEERINGBAY) or self.already_pending(UnitTypeId.ENGINEERINGBAY):
            return

        await self._build_building(UnitTypeId.ENGINEERINGBAY)

    def barracks_amount(self):
        return self.structures(UnitTypeId.BARRACKS).ready.amount

    def factory_amount(self):
        return self.structures(UnitTypeId.BARRACKS).ready.amount

    def starport_amount(self):
        return self.structures(UnitTypeId.STARPORT).ready.amount

    def engineering_bay_amount(self):
        return self.structures(UnitTypeId.ENGINEERINGBAY).ready.amount

    async def _researching(self, addon: 'UnitTypeId', building_type: 'UnitTypeId', flying_building_type: 'UnitTypeId'):
        for structure in self.structures(building_type).ready.idle:
            if not self.can_afford(addon) or structure.add_on_tag:
                continue

            addon_offset = Point2((2.5, -0.5))
            addon_position: 'Point2' = structure.position + addon_offset
            addon_points = [
                (addon_position + Point2((x - 0.25, y - 0.25))).rounded for x in range(0, 5) for y in range(0, 5)
            ]

            if all(
                self.in_map_bounds(addon_point) and
                self.in_placement_grid(addon_point) and
                self.in_pathing_grid(addon_point) for addon_point in addon_points
            ):
                structure.build(addon, queue=True)
                return
            else:
                structure(AbilityId.LIFT)

        for structure in self.structures(flying_building_type).ready.idle:
            x = random.randrange(-7, 7)
            y = random.randrange(-7, 7)

            position = structure.position + Point2((x, y))
            placement = await self.find_placement(
                building_type, near=position)

            if not placement:
                continue

            if self.in_map_bounds(placement) and \
                    self.in_placement_grid(placement) and \
                    self.in_pathing_grid(placement):
                structure(AbilityId.LAND, placement)

    async def research_barracks(self):
        choise = random.randrange(0, 2)

        if choise == 0:
            await self._researching(UnitTypeId.BARRACKSTECHLAB, UnitTypeId.BARRACKS, UnitTypeId.BARRACKSFLYING)
        else:
            await self._researching(UnitTypeId.BARRACKSREACTOR, UnitTypeId.BARRACKS, UnitTypeId.BARRACKSFLYING)

    async def research_factory(self):
        await self._researching(UnitTypeId.FACTORYTECHLAB, UnitTypeId.FACTORY, UnitTypeId.FACTORYFLYING)

    async def research(self):
        await self.research_barracks()
        await self.research_factory()

    async def expand(self):
        if self.destructables:
            for cc in self.townhalls.ready:
                des = self.destructables.closest_to(cc)
                if des.distance_to(self.enemy_start_locations[0]) < 30:
                    continue

                for unit in self.units.idle:
                    if unit.type_id == UnitTypeId.SCV:
                        continue

                    unit.attack(des)

        if not self.can_afford(UnitTypeId.COMMANDCENTER):
            return

        if self.townhalls.amount == 2 and self.supply_used < 60:
            return

        if self.townhalls.amount == 3 and self.supply_used < 80:
            return

        if self.townhalls.amount >= 4:
            return

        await self.expand_now()

    def army_training_barracks(self):
        if self.barracks_amount() > 0:
            if self.can_afford(UnitTypeId.MARAUDER):
                self._train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARAUDER)

            if self.can_afford(UnitTypeId.MARINE):
                self._train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARINE)

    def army_training_factory(self):
        if self.factory_amount() > 0:
            if self.can_afford(UnitTypeId.SIEGETANK):
                self._train_unit(UnitTypeId.FACTORY, UnitTypeId.SIEGETANK)

    def army_training_starport(self):
        medivac_amount = self.units(UnitTypeId.MEDIVAC).amount

        if self.starport_amount() > 0:
            if medivac_amount <= 5 and self.can_afford(UnitTypeId.MEDIVAC):
                self._train_unit(UnitTypeId.STARPORT, UnitTypeId.MEDIVAC)

    def army_training(self):
        self.army_training_factory()
        self.army_training_barracks()
        self.army_training_starport()

    def _train_unit(self, from_structure, unit):
        try:
            structure = self.structures(from_structure).idle.random
            structure.train(unit)
        except:
            pass

    def army_strategy(self):
        for medivac in self.units(UnitTypeId.MEDIVAC):
            try:
                min_hp = min(self.units.filter(lambda unit: not (
                    unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC})),
                    key=lambda e: (e.health + e.shield, e.tag))

                if not min_hp:
                    break

                medivac.move(min_hp)
            except:
                pass

        for marine in self.units(UnitTypeId.MARINE):
            if marine.health_percentage > 70 and self.enemy_units.in_attack_range_of(marine) \
                    and marine.in_ability_cast_range(AbilityId.BARRACKSTECHLABRESEARCH_STIMPACK):
                marine(AbilityId.BARRACKSTECHLABRESEARCH_STIMPACK)

    def random_location_variance(self, position):
        x = position[0]
        y = position[1]

        x += ((random.randrange(-20, 20))/100) * position[0]
        y += ((random.randrange(-20, 20))/100) * position[1]

        if x < 0:
            x = 0
        if y < 0:
            y = 0

        if x > self.game_info.map_size[0]:
            x = self.game_info.map_size[0]
        if y > self.game_info.map_size[1]:
            y = self.game_info.map_size[1]

        return Point2((x, y))

    def army_attack(self):
        enemies = self.enemy_units

        for unit in self.units:
            if unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC}:
                continue

            cc_defense = False

            if enemies.amount > 0:
                in_sight = enemies.closer_than(unit.sight_range, unit)
                if in_sight.amount > 0:
                    if not unit.is_idle:
                        continue

                    if unit.type_id == UnitTypeId.SIEGETANK:
                        unit(AbilityId.SIEGEMODE_SIEGEMODE)

                    e_min_hp: 'Unit' = min(in_sight,
                                           key=lambda e: (e.health + e.shield, e.tag))

                    if e_min_hp.is_flying and not unit.can_attack_air:
                        unit.attack(in_sight.random)
                        continue

                    try:
                        unit.attack(e_min_hp)
                    except:
                        unit.attack(in_sight.random)
                else:
                    if unit.type_id == UnitTypeId.SIEGETANKSIEGED:
                        unit(AbilityId.UNSIEGE_UNSIEGE)
                        continue

                    # CCs defense
                    for cc in self.townhalls:
                        nearby_enemies_cc = self.enemy_units.closer_than(
                            20, cc)

                        if nearby_enemies_cc.amount == 0:
                            continue

                        target = nearby_enemies_cc.closest_to(cc)
                        if not target:
                            continue

                        cc_defense = True
                        unit.attack(target)

                        if cc_defense:
                            break

                    if not cc_defense:
                        try:
                            unit.attack(enemies.closest_to(unit))
                        except:
                            pass
            else:
                if unit.type_id == UnitTypeId.SIEGETANKSIEGED:
                    unit(AbilityId.UNSIEGE_UNSIEGE)
                    continue

                if not unit.is_idle:
                    continue

                if self.army_count >= 20:
                    nearest_enemy_structures = self.enemy_structures

                    if nearest_enemy_structures:
                        position = nearest_enemy_structures.closest_to(
                            unit).position
                    else:
                        position = self.random_location_variance(
                            self.enemy_start_locations[0])

                    unit.attack(position)
