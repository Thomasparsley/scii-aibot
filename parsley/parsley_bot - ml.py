from re import U
import time
import random

import cv2
import numpy as np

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

LINE_MULTIPLIER = 30
UNIT_MOVE_DISTANCE = 0.1
DRAWING_DATA = [
    {
        "id": UnitTypeId.COMMANDCENTER,
        "size": 10,
        "color": (0, 255, 110),
    },
    {
        "id": UnitTypeId.REFINERY,
        "size": 4,
        "color": (255, 255, 0),
    },
    {
        "id": UnitTypeId.SUPPLYDEPOT,
        "size": 3,
        "color": (0, 255, 0),
    },
    {
        "id": UnitTypeId.BARRACKS,
        "size": 5,
        "color": (0, 255, 255),
    },
    {
        "id": UnitTypeId.FACTORY,
        "size": 5,
        "color": (0, 225, 255),
    },
    {
        "id": UnitTypeId.STARPORT,
        "size": 5,
        "color": (0, 225, 255),
    },
    {
        "id": UnitTypeId.ENGINEERINGBAY,
        "size": 5,
        "color": (0, 225, 255),
    },
    {
        "id": UnitTypeId.SCV,
        "size": 2,
        "color": (255, 0, 255),
    },
    {
        "id": UnitTypeId.MARINE,
        "size": 2,
        "color": (255, 255, 0),
    },
    {
        "id": UnitTypeId.MARAUDER,
        "size": 2,
        "color": (255, 255, 0),
    },
    {
        "id": UnitTypeId.SIEGETANK,
        "size": 4,
        "color": (255, 255, 0),
    },
    {
        "id": UnitTypeId.MEDIVAC,
        "size": 4,
        "color": (255, 255, 0),
    },
]

# TODO:
# Also build missile turrent
# Also start producing helion, max 10
#


class ParsleyBot(BotAI):

    """ scout_unit: 'Unit' = None """

    def __init__(self):
        super().__init__()

        self.train_data = []

    async def on_step(self, iteration):
        self.intel()

        # self.scout()
        self.research()

        self.army_strategy()

        if iteration % 10 == 0:
            self.supply_depot_lower()

        choice = random.randrange(0, 14)

        # build barracks
        if choice == 0:
            await self.build_barracks()

        # build factory
        elif choice == 1:
            await self.build_factory()

        # build starport
        elif choice == 2:
            await self.build_starport()

        # build engineering bay
        elif choice == 3:
            await self.build_engineering_bay()

        # build suply depot
        elif choice == 4:
            await self.build_supply_depot()

        # expand
        elif choice == 5:
            await self.expand()

        # attack destructables
        elif choice == 6:
            self.attack_destructables()

        # train marine
        elif choice == 7:
            self.train_marine()

        # train marauder
        elif choice == 8:
            self.train_marauder()

        # train siege tank
        elif choice == 9:
            self.train_siega_tank()

        # train medivac
        elif choice == 10:
            self.train_medivac()

        # army attack
        elif choice == 11:
            self.army_attack()

        # army group
        elif choice == 12:
            self.army_group()

        # army ccs defend
        elif choice == 13:
            self.army_ccs_defense()

        x = np.zeros(14)
        x[choice] = 1

        print(x)

        self.train_data.append([x, self.cv_data])

        self.train_scv()
        self.refinery_build()

        if iteration % 150 == 0:
            self.refinery_gather()
            self.minerals_gather()
            await self.distribute_workers(0.2)

    async def on_end(self, game_result):
        if game_result == sc2.Result.Victory:
            np.save(f"data/{str(int(time.time()))}.npy",
                    np.array(self.train_data))

    def intel(self):
        game_data = np.zeros(
            (self.game_info.map_size[1], self.game_info.map_size[0], 3), np.uint8)

        for structure_type in DRAWING_DATA:
            for structure in self.structures(structure_type["id"]):
                cv2.circle(game_data,
                           (int(structure.position[0]),
                            int(structure.position[1])),
                           structure_type["size"],
                           structure_type["color"],
                           -1)

        for unit_type in DRAWING_DATA:
            for unit in self.units(unit_type["id"]):
                cv2.circle(game_data,
                           (int(unit.position[0]),
                            int(unit.position[1])),
                           unit_type["size"],
                           unit_type["color"],
                           -1)

        for enemy_structures in self.enemy_structures:
            if enemy_structures.type_id == UnitTypeId.COMMANDCENTER:
                cv2.circle(game_data,
                           (int(enemy_structures.position[0]),
                            int(enemy_structures.position[1])),
                           10,
                           (0, 0, 255),
                           -1)
            else:
                cv2.circle(game_data,
                           (int(enemy_structures.position[0]),
                            int(enemy_structures.position[1])),
                           5,
                           (0, 0, 255),
                           -1)

        for enemy_unit in self.enemy_units:
            if enemy_unit.type_id == UnitTypeId.SCV:
                cv2.circle(game_data,
                           (int(enemy_unit.position[0]),
                            int(enemy_unit.position[1])),
                           1,
                           (0, 0, 255),
                           -1)
            else:
                cv2.circle(game_data,
                           (int(enemy_unit.position[0]),
                            int(enemy_unit.position[1])),
                           3,
                           (0, 0, 255),
                           -1)

        minerals = self.minerals
        minerals_ratio = minerals / 2200
        if minerals_ratio > 1.0:
            minerals_ratio = 1.0

        vespene = self.vespene
        vespene_ratio = vespene / 2200
        if vespene_ratio > 1.0:
            vespene_ratio = 1.0

        supply_left = self.supply_left
        supply_used = self.supply_used
        supply_cap = self.supply_cap
        creditable_supply = supply_cap / 200.0

        population_ratio = supply_left / supply_cap
        if population_ratio > 1.0:
            population_ratio = 1.0

        supply_ratio = supply_cap / (supply_left + 1)
        if supply_ratio > 1.0:
            supply_ratio = 1.0

        army_ammount = self.army_count
        army_ration = army_ammount / (supply_cap - supply_left)
        if army_ration > 1.0:
            army_ration = 1.0

        # minerals
        cv2.line(game_data, (0, 3),
                 (int(minerals / 20), 3), (0, 162, 255), 3)

        # minerals ratio
        cv2.line(game_data, (0, 7),
                 (int(LINE_MULTIPLIER*minerals_ratio), 7), (0, 132, 209), 3)

        # vespene
        cv2.line(game_data, (0, 11),
                 (int(vespene / 20), 11), (0, 255, 34), 3)

        # vespene ratio
        cv2.line(game_data, (0, 15),
                 (int(LINE_MULTIPLIER*vespene_ratio), 15), (0, 155, 21), 3)

        # supply left
        cv2.line(game_data, (0, 19),
                 (int(supply_left), 19), (100, 100, 100), 3)

        # supply used
        cv2.line(game_data, (0, 23),
                 (int(supply_used), 23), (120, 120, 120), 3)

        # supply cap
        cv2.line(game_data, (0, 27),
                 (int(supply_cap), 27), (140, 140, 140), 3)

        # creditable supply
        cv2.line(game_data, (0, 31),
                 (int(LINE_MULTIPLIER*creditable_supply), 31), (160, 160, 160), 3)

        # population ratio
        cv2.line(game_data, (0, 35),
                 (int(LINE_MULTIPLIER*population_ratio), 35), (180, 180, 180), 3)

        # supply ratio
        cv2.line(game_data, (0, 39),
                 (int(LINE_MULTIPLIER*supply_ratio), 39), (200, 200, 200), 3)

        # army ammount
        cv2.line(game_data, (0, 43),
                 (int(army_ammount / 5), 43), (220, 220, 220), 3)

        # army ration
        cv2.line(game_data, (0, 47),
                 (int(LINE_MULTIPLIER*army_ration), 47), (240, 240, 240), 3)

        self.cv_data = cv2.flip(game_data, 0)

        if True:
            resized_screen = cv2.resize(self.cv_data, dsize=None, fx=4, fy=4)
            cv2.imshow("Intel", resized_screen)
            cv2.waitKey(1)

    def scout(self):
        scvs = self.units(UnitTypeId.SCV)

        if scvs.amount < 1:
            return

        if self.scout_unit:
            tag = self.scout_unit.tag

            for scv in scvs:
                if scv.tag == tag:
                    self.scout_unit = scv
                    break
                else:
                    self.scout_unit = None

        if self.scout_unit == None:
            self.scout_unit = scvs.first

        enemies = self.enemy_units

        enemy_in_range = False
        for enemy in enemies:
            p: Point2 = enemy.position
            if p.distance_to(self.scout_unit) < self.scout_unit.sight_range:
                enemy_in_range = True

        if self.scout_unit.is_moving and not enemy_in_range:
            return

        enemy_location = self.enemy_start_locations[0]
        move = self.random_location_variance(enemy_location)
        self.scout_unit.move(move)

    def random_location_variance(self, location):
        x = location[0]
        y = location[1]

        x += ((random.randrange(-55, 55))/100) * x
        y += ((random.randrange(-55, 55))/100) * y

        if x < 0:
            x = 0
        if y < 0:
            y = 0

        if x > self.game_info.map_size[0]:
            x = self.game_info.map_size[0]
        if y > self.game_info.map_size[1]:
            y = self.game_info.map_size[1]

        go_to = Point2(Pointlike((x, y)))
        return go_to

    def train_scv(self):
        if self.workers.amount >= 70:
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

        if self.supply_workers <= cc_ammount * (19 - cc_ammount):
            cc.train(UnitTypeId.SCV)

    def refinery_build(self):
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

    async def build_supply_depot(self):
        if self.workers.amount < 1:
            return

        if self.supply_left > 12 or self.supply_used >= 200:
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
        position = cc.position.towards(map_center, distance=7)

        await self.build(UnitTypeId.SUPPLYDEPOT, near=position, placement_step=2)

    def supply_depot_lower(self):
        for depot in self.structures(UnitTypeId.SUPPLYDEPOT).ready:
            depot(AbilityId.MORPH_SUPPLYDEPOT_LOWER)

    async def build_barracks(self):
        if self.workers.amount < 1:
            return

        if self.tech_requirement_progress(UnitTypeId.BARRACKS) != 1:
            return

        if not self.can_afford(UnitTypeId.BARRACKS):
            return

        cc: 'Unit' = None
        try:
            cc = self.townhalls.ready.random
        except:
            return

        map_center = self.game_info.map_center
        position = cc.position.towards(map_center, distance=8)

        await self.build(UnitTypeId.BARRACKS, near=position, placement_step=6)

    async def build_factory(self):
        if self.workers.amount < 1:
            return

        if self.tech_requirement_progress(UnitTypeId.FACTORY) != 1:
            return

        if not self.can_afford(UnitTypeId.FACTORY):
            return

        cc: 'Unit' = None
        try:
            cc = self.townhalls.ready.random
        except:
            return

        map_center = self.game_info.map_center
        position = cc.position.towards(map_center, distance=8)

        await self.build(UnitTypeId.FACTORY, near=position, placement_step=8)

    async def build_starport(self):
        if self.workers.amount < 1:
            return

        if self.tech_requirement_progress(UnitTypeId.STARPORT) != 1:
            return

        if not self.can_afford(UnitTypeId.STARPORT):
            return

        cc: 'Unit' = None
        try:
            cc = self.townhalls.ready.random
        except:
            return

        map_center = self.game_info.map_center
        position = cc.position.towards(map_center, distance=7)

        await self.build(UnitTypeId.STARPORT, near=position, placement_step=8)

    async def build_engineering_bay(self):
        if self.workers.amount < 1:
            return

        if self.tech_requirement_progress(UnitTypeId.ENGINEERINGBAY) != 1:
            return

        if self.structures(UnitTypeId.ENGINEERINGBAY).amount >= 1:
            return

        if not self.can_afford(UnitTypeId.ENGINEERINGBAY) or self.already_pending(UnitTypeId.ENGINEERINGBAY):
            return

        cc: 'Unit' = None
        try:
            cc = self.townhalls.ready.random
        except:
            return

        map_center = self.game_info.map_center
        position = cc.position.towards(map_center, distance=8)

        await self.build(UnitTypeId.ENGINEERINGBAY, near=position, placement_step=8)

    def barracks_amount(self):
        return self.structures(UnitTypeId.BARRACKS).ready.amount

    def factory_amount(self):
        return self.structures(UnitTypeId.BARRACKS).ready.amount

    def starport_amount(self):
        return self.structures(UnitTypeId.STARPORT).ready.amount

    def engineering_bay_amount(self):
        return self.structures(UnitTypeId.ENGINEERINGBAY).ready.amount

    def research_barracks(self):
        if self.barracks_amount() > 0:
            for barrack in self.structures(UnitTypeId.BARRACKS).idle:
                if self.can_afford(UnitTypeId.BARRACKSTECHLAB):
                    barrack.train(UnitTypeId.BARRACKSTECHLAB)

    def research_factory(self):
        if self.factory_amount() > 0:
            for factory in self.structures(UnitTypeId.FACTORY).idle:
                if self.can_afford(UnitTypeId.FACTORYTECHLAB):
                    factory.train(UnitTypeId.FACTORYTECHLAB)

    def research(self):
        self.research_barracks()
        self.research_factory()

        for techlab in self.structures(UnitTypeId.BARRACKSTECHLAB).ready.idle:
            try:
                if self.can_afford(UpgradeId.STIMPACK):
                    techlab.research(UpgradeId.STIMPACK)
                    continue
            except:
                pass

            try:
                if self.can_afford(UpgradeId.COMBATSHIELD):
                    techlab.research(UpgradeId.COMBATSHIELD)
                    continue
            except:
                pass

        """ if await self.bay_amount() > 0:
            for bay in self.structures(UnitTypeId.ENGINEERINGBAY).idle:
                if self.can_afford(UpgradeId.TERRANINFANTRYWEAPONSLEVEL1):
                    bay.research(UpgradeId.TERRANINFANTRYWEAPONSLEVEL1)
                    continue

                if self.can_afford(UpgradeId.TERRANINFANTRYARMORSLEVEL1):
                    bay.research(UpgradeId.TERRANINFANTRYARMORSLEVEL1)
                    continue """

    def attack_destructables(self):
        if self.destructables:
            for cc in self.townhalls.ready:
                des = self.destructables.closest_to(cc)
                if des.distance_to(self.enemy_start_locations[0]) < 30:
                    continue

                for unit in self.units.idle:
                    if unit.type_id == UnitTypeId.SCV:
                        continue

                    unit.attack(des)

    async def expand(self):
        if not self.can_afford(UnitTypeId.COMMANDCENTER) or self.already_pending(UnitTypeId.COMMANDCENTER):
            return

        try:
            if self.townhalls.amount < 5:
                await self.expand_now()
        except:
            return

    def train_marine(self):
        if self.barracks_amount() > 0:
            if self.can_afford(UnitTypeId.MARINE):
                self.train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARINE)

    def train_marauder(self):
        if self.barracks_amount() > 0:
            if self.can_afford(UnitTypeId.MARAUDER):
                self.train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARAUDER)

    def army_training_barracks(self):
        self.train_marauder()
        self.train_marine()

    def train_siega_tank(self):
        if self.factory_amount() > 0:
            if self.can_afford(UnitTypeId.SIEGETANK):
                self.train_unit(UnitTypeId.FACTORY, UnitTypeId.SIEGETANK)

    def army_training_factory(self):
        self.train_siega_tank()

    def train_medivac(self):
        if self.starport_amount() > 0:
            if self.can_afford(UnitTypeId.MEDIVAC):
                self.train_unit(UnitTypeId.STARPORT, UnitTypeId.MEDIVAC)

    def army_training_starport(self):
        self.train_medivac()

    def army_training(self):
        if self.minerals < 150:
            return

        self.army_training_factory()
        self.army_training_barracks()
        self.army_training_starport()

    def train_unit(self, from_structure, unit):
        try:
            self.structures(from_structure).idle.random.train(unit)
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

    def army_group(self):
        for unit in self.units:
            if unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC}:
                continue

            friends = self.units.filter(
                lambda u: not(
                    u.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC})
            ).closer_than(unit.sight_range, unit)
            friends_amount = friends.amount

            if friends_amount < 20:
                try:
                    not_self = self.units.filter(
                        lambda u: u.tag != unit.tag)

                    f = not_self.filter(
                        lambda u: not(
                            u.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC}))

                    unit.move(
                        f.further_than(
                            unit.sight_range, unit).closest_to(unit).position)
                except:
                    pass

    def army_ccs_defense(self):
        for unit in self.units:
            if unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC}:
                continue

            for cc in self.townhalls:
                nearby_enemies_cc = self.enemy_units.closer_than(
                    20, cc)

                if nearby_enemies_cc.amount == 0:
                    continue

                target = nearby_enemies_cc.closest_to(cc)
                if not target:
                    continue

                unit.attack(target)

    def army_attack(self):
        enemies = self.enemy_units

        for unit in self.units:
            if not unit:
                continue

            if unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC}:
                continue

            friends = self.units.filter(
                lambda u: not(
                    u.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC})
            ).closer_than(unit.sight_range, unit)

            move = None
            enemy_atack = None
            friends_amount = friends.amount

            if enemies.amount > 0:
                in_sight = enemies.closer_than(unit.sight_range, unit)
                if in_sight.amount > 0:
                    if unit.type_id == UnitTypeId.SIEGETANK:
                        unit(AbilityId.SIEGEMODE_SIEGEMODE)
                        continue

                    e_min_hp = min(in_sight,
                                   key=lambda e: (e.health + e.shield, e.tag))

                    enemy_atack = e_min_hp
                else:
                    if unit.type_id == UnitTypeId.SIEGETANKSIEGED:
                        unit(AbilityId.UNSIEGE_UNSIEGE)
                        continue

                    enemy_atack = enemies.closest_to(unit)
            else:
                if unit.type_id == UnitTypeId.SIEGETANKSIEGED:
                    unit(AbilityId.UNSIEGE_UNSIEGE)
                    continue

                if not unit.is_idle:
                    continue

                if friends_amount >= 20:
                    nearest_enemy_structures = self.enemy_structures

                    if nearest_enemy_structures:
                        position = nearest_enemy_structures.closest_to(
                            unit).position
                    else:
                        position = self.enemy_start_locations[0]

                    move = position

            if enemy_atack:
                try:
                    unit.attack(enemy_atack)
                except:
                    pass
                continue

            if move:
                try:
                    unit.move(move.towards(
                        unit.position, distance=UNIT_MOVE_DISTANCE))
                except:
                    pass
                continue
