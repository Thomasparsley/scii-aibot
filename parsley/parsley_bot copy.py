import time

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

FRIENDS_RADIUS = 7
UNIT_MOVE_DISTANCE = 0.1


class ParsleyBotCopy(BotAI):

    async def on_step(self, iteration):
        self.army_training()

        if iteration % 5 == 0:
            self.army_attack()
            self.army_strategy()

        if iteration % 10 == 0:
            await self.supply_depot_build()
            self.supply_depot_lower()
            await self.build_factory()
            await self.build_barracks()
            await self.build_starport()
            await self.build_engineering_bay()
            self.research()

        self.train_scv()
        self.refinery_build()

        if iteration % 25 == 0:
            await self.expand()

        if iteration % 100 == 0:
            self.refinery_gather()
            self.minerals_gather()
            await self.distribute_workers(0.2)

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

    async def supply_depot_build(self):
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

        cc_ammount = self.townhalls.amount
        barracks_amount = self.structures(UnitTypeId.BARRACKS).amount

        if self.tech_requirement_progress(UnitTypeId.BARRACKS) != 1:
            return

        if self.minerals <= 250:
            return

        if barracks_amount >= 3 and cc_ammount == 1:
            return

        if barracks_amount >= 6:
            return

        if not self.can_afford(UnitTypeId.BARRACKS) or self.already_pending(UnitTypeId.BARRACKS):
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

        cc_ammount = self.townhalls.amount
        factory_amount = self.structures(UnitTypeId.FACTORY).amount

        if self.tech_requirement_progress(UnitTypeId.FACTORY) != 1:
            return

        if self.minerals <= 250:
            return

        if factory_amount >= 2 and cc_ammount == 1:
            return

        if factory_amount >= 4:
            return

        if not self.can_afford(UnitTypeId.FACTORY) or self.already_pending(UnitTypeId.FACTORY):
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

        starport_amount = self.structures(UnitTypeId.STARPORT).amount

        if self.tech_requirement_progress(UnitTypeId.STARPORT) != 1:
            return

        if self.minerals <= 250:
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
        position = cc.position.towards(map_center, distance=8)

        await self.build(UnitTypeId.STARPORT, near=position, placement_step=8)

    async def build_engineering_bay(self):
        if self.workers.amount < 1:
            return

        engineering_bay_amount = self.structures(
            UnitTypeId.ENGINEERINGBAY).amount

        if self.tech_requirement_progress(UnitTypeId.ENGINEERINGBAY) != 1:
            return

        if self.minerals <= 250:
            return

        if engineering_bay_amount >= 1:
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

    async def expand(self):
        if self.destructables:
            for cc in self.townhalls.ready:
                des = self.destructables.closest_to(cc)
                if des.distance_to(self.enemy_start_locations[0]) < 25:
                    continue

                for unit in self.units.idle:
                    if unit.type_id == UnitTypeId.SCV:
                        continue

                    unit.attack(des)

        if not self.can_afford(UnitTypeId.COMMANDCENTER):
            return

        try:
            if self.townhalls.amount < 2:
                await self.expand_now()
            elif self.minerals >= 300 and self.townhalls.amount <= 5:
                await self.expand_now()
        except:
            return

    def army_training_barracks(self):
        if self.barracks_amount() > 0:
            if self.can_afford(UnitTypeId.MARAUDER):
                self.train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARAUDER)

            if self.can_afford(UnitTypeId.MARINE):
                self.train_unit(UnitTypeId.BARRACKS, UnitTypeId.MARINE)

    def army_training_factory(self):
        if self.factory_amount() > 0:
            if self.can_afford(UnitTypeId.SIEGETANK):
                self.train_unit(UnitTypeId.FACTORY, UnitTypeId.SIEGETANK)

    def army_training_starport(self):
        medivac_amount = self.units(UnitTypeId.MEDIVAC).amount

        if self.starport_amount() > 0:
            if medivac_amount <= 5 and self.can_afford(UnitTypeId.MEDIVAC):
                self.train_unit(UnitTypeId.STARPORT, UnitTypeId.MEDIVAC)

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
            min_hp = min(self.units.filter(lambda unit: not (
                unit.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC})),
                key=lambda e: (e.health + e.shield, e.tag))

            if not min_hp:
                break

            medivac.move(min_hp)

        for marine in self.units(UnitTypeId.MARINE):
            if marine.health_percentage > 70 and self.enemy_units.in_attack_range_of(marine) \
                    and marine.in_ability_cast_range(AbilityId.BARRACKSTECHLABRESEARCH_STIMPACK):
                marine(AbilityId.BARRACKSTECHLABRESEARCH_STIMPACK)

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
            ).closer_than(FRIENDS_RADIUS, unit)

            move = None
            enemy_atack = None
            cc_defense = False
            friends_amount = friends.amount

            if enemies.amount > 0:
                in_range = enemies.in_attack_range_of(unit)
                if in_range.amount > 0:

                    e_min_hp = min(in_range,
                                key=lambda e: (e.health + e.shield, e.tag))

                    if unit.type_id == UnitTypeId.SIEGETANK and not unit.is_using_ability(AbilityId.SIEGEMODE_SIEGEMODE):
                        unit(AbilityId.SIEGEMODE_SIEGEMODE)
                        continue

                    enemy_atack = e_min_hp
                else:
                    if unit.type_id == UnitTypeId.SIEGETANKSIEGED:
                        unit(AbilityId.UNSIEGE_UNSIEGE)
                        continue

                    # CCs defense
                    for cc in self.townhalls:
                        nearby_enemies_cc = self.enemy_units.closer_than(20, cc)

                        if nearby_enemies_cc.amount == 0:
                            continue

                        target = nearby_enemies_cc.closest_to(cc)
                        if not target:
                            continue

                        cc_defense = True
                        move = target.position

                        if cc_defense:
                            break

                    if not cc_defense and friends_amount > 5:
                        enemy_atack = enemies.closest_to(unit)
            else:
                if unit.type_id == UnitTypeId.SIEGETANKSIEGED:
                    unit(AbilityId.UNSIEGE_UNSIEGE)
                    continue

                if friends_amount < 20:
                    try:
                        not_self = self.units.filter(
                            lambda u: u.tag != unit.tag)

                        f = not_self.filter(
                            lambda u: not(
                                u.type_id in {UnitTypeId.SCV, UnitTypeId.MEDIVAC}))

                        move = f.further_than(
                            FRIENDS_RADIUS, unit).closest_to(unit).position
                    except:
                        pass
                
                if friends_amount >= 20:
                    nearest_enemy_structures = self.enemy_structures

                    if nearest_enemy_structures:
                        position = nearest_enemy_structures.closest_to(
                            unit).position
                    else:
                        position = self.enemy_start_locations[0]

                    if unit.distance_to(position) < 10:
                        nearby_structures = self.enemy_structures.closer_than(unit.radar_range)
                        
                        if nearby_structures.amount <= 0:
                            move = self.expansion_locations.closest_to(unit).position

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

# TODO:
# Also build missile turrent
# Also start producing helion, max 10
#
# class ParsleyBot(BotAI):
#
#
#    async def bay_build(self):
#        """Method for building engineering bay."""
#        bay = self.structures(UnitTypeId.ENGINEERINGBAY).amount
#
#        if self.townhalls.amount < 2:
#            return
#
#        if self.tech_requirement_progress(UnitTypeId.ENGINEERINGBAY) != 1:
#            return
#
#        if bay >= 1:
#            return
#
#        if not self.can_afford(UnitTypeId.ENGINEERINGBAY) or self.already_pending(UnitTypeId.ENGINEERINGBAY):
#            return
#
#        for cc in self.townhalls.ready:
#            position = None
#
#            if bay <= self.townhalls.ready.amount:
#                position = cc.position.towards(self.game_info.map_center, 7)
#                position = await self.find_placement(UnitTypeId.ENGINEERINGBAY, near=position, placement_step=6)
#            else:
#                break
#
#            if not position:
#                continue
#
#            if self.structures.closest_distance_to(position) < 5:
#                continue
#
#            await self.build(UnitTypeId.ENGINEERINGBAY, near=position)
