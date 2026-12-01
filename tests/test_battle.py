"""stats · stages · battle 테스트.  실행: python -m unittest discover tests"""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import battle  # noqa: E402
import save_data  # noqa: E402
import stages  # noqa: E402
import stats  # noqa: E402


def unit(frame, black=0, red=0, green=0, blue=0, body='medium', ink=None):
    """black…blue 는 칠한 픽셀 수, ink 는 검정 잉크 (안 주면 픽셀 50 = 잉크 1)."""
    return {'id': 1, 'frame': frame, 'body': body, 'counts': {'black': black, 'red': red, 'green': green, 'blue': blue},
            'ink': {'black': black // 50 if ink is None else ink}}


class StatsTest(unittest.TestCase):
    def test_black_ink_is_percent(self):
        for role, (hp, atk, buff) in stats.STANDARD.items():
            full = stats.unit_stats(unit(role, ink=100))          # 검정 100 = 100%
            self.assertEqual((full['hp'], full['atk'], full['buff']), (hp, atk, buff))
            half = stats.unit_stats(unit(role, ink=50))           # 50 = 50%
            self.assertEqual(half['hp'], round(hp / 2))
            self.assertAlmostEqual(half['atk'], round(atk / 2, 1))
            double = stats.unit_stats(unit(role, ink=200))        # 200 = 200%
            self.assertEqual(double['hp'], hp * 2)
            one = stats.unit_stats(unit(role, ink=1))             # 1 = 1%
            self.assertEqual(one['hp'], max(1, round(hp / 100)))
            self.assertAlmostEqual(one['atk'], round(atk / 100, 1))
            self.assertLess(one['power'], half['power'])
            self.assertLess(half['power'], full['power'])
        self.assertEqual(stats.unit_stats(unit('tank', ink=0))['hp'], 1)    # 체력은 적어도 1
        self.assertGreater(stats.STANDARD['tank'][0], stats.STANDARD['melee'][0])   # 역할마다 다르다
        self.assertGreater(stats.STANDARD['melee'][1], stats.STANDARD['tank'][1])

    def test_color_makes_element(self):
        self.assertIsNone(stats.unit_stats(unit('melee', 3000))['element'])           # 검정뿐: 원소 없음
        self.assertIsNone(stats.unit_stats(unit('melee', 3000, red=50))['element'])   # 조금은 아직
        st = stats.unit_stats(unit('melee', 3000, red=900))
        self.assertEqual(st['element'], 'fire')
        self.assertEqual(stats.unit_stats(unit('melee', 0, red=100, blue=400))['element'], 'water')

    def test_element_matchup(self):
        fire, grass, water = ({'element': e, 'strength': 1.0} for e in ('fire', 'grass', 'water'))
        self.assertGreater(stats.element_mul(fire, grass), 1)
        self.assertLess(stats.element_mul(fire, water), 1)
        self.assertEqual(stats.element_mul({'element': None}, grass), 1.0)
        e = lambda el: {'element': el, 'strength': 0.5}   # 조합 원소: 번개 > 얼음 > 독 > 번개, 기본 원소도 하나씩
        for a, d in (('lightning', 'ice'), ('ice', 'poison'), ('poison', 'lightning'), ('lightning', 'water'),
                     ('ice', 'fire'), ('poison', 'grass')):
            self.assertGreater(stats.element_mul(e(a), e(d)), 1, (a, d))
            self.assertLess(stats.element_mul(e(d), e(a)), 1, (d, a))
        self.assertEqual(stats.unit_stats({'frame': 'melee', 'counts': {'black': 100, 'cyan': 400}})['element'], 'ice')
        st = lambda n: stats.unit_stats({'frame': 'melee', 'counts': {'black': 100, 'red': n * 50},
                                         'ink': {'black': 2, 'red': n}})['strength']   # 원소 색 잉크 1 = 1%
        self.assertEqual((st(1), st(50), st(100), st(250)), (0.01, 0.5, 1.0, 2.5))   # 100% 넘게도 오른다
        weak, big = {'element': 'fire', 'strength': 0.0}, {'element': 'fire', 'strength': 2.0}
        self.assertLess(stats.element_mul(weak, grass), stats.element_mul(fire, grass))   # 많이 칠할수록 세게
        self.assertLess(stats.element_mul(fire, grass), stats.element_mul(big, grass))    # 100% 넘어서도
        self.assertAlmostEqual(stats.element_mul(big, grass), 1.75)
        self.assertEqual(stats.element_mul(big, water), stats.LOSE_MUL)                     # 약하면 세기와 상관없이
        self.assertEqual(stats.element_mul(weak, water), stats.LOSE_MUL)
        light = {'element': 'light', 'strength': 1.0}
        for d in ('fire', 'grass', 'water', 'lightning', 'ice', 'poison'):
            self.assertGreater(stats.element_mul(light, {'element': d}), 1, d)

    def test_body_type(self):
        small, large = stats.unit_stats(unit('tank', ink=150, body='small')), stats.unit_stats(unit('tank', ink=150, body='large'))
        self.assertGreater(large['hp'], small['hp'])
        self.assertGreater(small['atk'], large['atk'])


class StagesTest(unittest.TestCase):
    def test_worlds_and_stages(self):
        self.assertEqual([w['id'] for w in stages.worlds()], list(range(8)))
        self.assertEqual(stages.stage_ids(0), [f'0-{i}' for i in range(1, 8)])
        for sid in stages.stage_ids(0):
            es = stages.enemies(sid)
            self.assertTrue(es, sid)
            self.assertTrue(all(0 <= e['slot'] < save_data.PARTY_MAX for e in es), sid)
            self.assertEqual(len({e['slot'] for e in es}), len(es), sid)   # 한 자리에 하나
        self.assertIsNone(stages.stage('8-1'))                             # 없는 스테이지

    def test_unlock_and_clear(self):
        data = save_data.blank(1, now=0)
        self.assertTrue(stages.unlocked(data, '0-1'))
        self.assertFalse(stages.unlocked(data, '0-2'))
        self.assertFalse(stages.world_unlocked(data, 1))
        before = dict(data['ink'])
        got = stages.clear(data, '0-1')
        self.assertEqual(got, stages.first_clear_bonus('0-1'))
        self.assertTrue(got)
        for c, n in got.items():
            self.assertEqual(data['ink'][c], before.get(c, 0) + n)   # 첫 클리어 보너스
        after = dict(data['ink'])
        self.assertEqual(stages.clear(data, '0-1'), {})               # 다시 깨면 보너스 없음
        self.assertEqual(data['ink'], after)
        self.assertTrue(stages.unlocked(data, '0-2'))
        for sid in stages.stage_ids(0):
            stages.clear(data, sid)
        self.assertTrue(stages.world_unlocked(data, 1))
        self.assertTrue(stages.unlocked(data, '1-1'))                 # 에피 1 첫 스테이지가 열린다
        self.assertFalse(stages.unlocked(data, '1-2'))


    def test_add_ink_on_kill(self):
        data = save_data.blank(1, now=0)
        before = dict(data['ink'])
        drop = stages.enemies('0-1')[0]['drop']
        self.assertEqual(stages.add_ink(data, drop), drop)
        for c, n in drop.items():
            self.assertEqual(data['ink'][c], before.get(c, 0) + n)   # 쓰러뜨린 순간 바로


class BattleTest(unittest.TestCase):
    def make(self, ally_stats, enemy_stats, ally_slots=None, enemy_slots=None):
        allies = [battle.Fighter('ally', (ally_slots or range(6))[i], s) for i, s in enumerate(ally_stats)]
        enemies = [battle.Fighter('enemy', (enemy_slots or range(6))[i], s) for i, s in enumerate(enemy_stats)]
        return battle.Battle(allies, enemies, random.Random(1))

    def play(self, b):
        """한 턴 해내기. 해낸 행동들을 (유닛, 종류) 로 돌려준다."""
        done = []
        for a in b.queue():
            a, _ = b.prepare(a)
            if a:
                b.execute(a)
                done.append((a['actor'], a['kind']))
        b.end_round()
        return done

    def test_neighbors(self):
        self.assertEqual(battle.neighbors(0), [1, 3, 4])                # 대각선도
        self.assertEqual(battle.neighbors(4), [0, 1, 2, 3, 5])
        self.assertEqual(battle.neighbors(2), [1, 4, 5])

    def test_reach(self):
        b = self.make([{'hp': 10, 'atk': 1, 'role': 'melee'}, {'hp': 10, 'atk': 1, 'role': 'ranged'}],
                      [{'hp': 10, 'atk': 1}, {'hp': 10, 'atk': 1}], enemy_slots=[1, 4])
        melee, ranged = b.allies
        front, back = b.enemies
        self.assertEqual(b.targets(melee), [front])                # 근거리는 앞줄만
        self.assertEqual(b.targets(ranged), [front, back])         # 원거리는 모든 칸
        front.hp = 0
        self.assertEqual(b.targets(melee), [])                     # 앞줄이 비어도 뒷줄은 못 친다
        self.assertNotIn('attack', b.kinds(melee))
        self.assertFalse(b.plan(melee, 'attack', back))

    def test_melee_reaches_near_lanes(self):
        foes = [{'hp': 10, 'atk': 1}] * 3
        for slot, lanes in ((0, {0, 1}), (1, {0, 1, 2}), (2, {1, 2}), (5, set())):
            b = self.make([{'hp': 10, 'atk': 1, 'role': 'melee'}], foes, ally_slots=[slot])
            self.assertEqual({e.slot for e in b.targets(b.allies[0])}, lanes, slot)   # 가장자리면 2칸, 뒷줄 근거리는 못 친다
        b = self.make([{'hp': 10, 'atk': 1, 'role': 'ranged'}], foes, ally_slots=[0])
        self.assertEqual(len(b.targets(b.allies[0])), 3)                               # 원거리는 다

    def test_range_shortfall(self):
        foes = [{'hp': 10, 'atk': 1}] * 2
        b = self.make([{'hp': 10, 'atk': 1, 'role': 'melee'}, {'hp': 10, 'atk': 1, 'role': 'ranged'}], foes,
                      ally_slots=[3, 5], enemy_slots=[0, 3])
        melee, archer = b.allies
        front, back = b.enemies
        self.assertEqual(b.shortfall(melee, front), 1)          # 뒷줄이라 사거리 -1
        self.assertEqual(b.shortfall(melee, back), 2)
        self.assertEqual(b.distance(archer, back), 1 + 1 + 1)   # 뒷줄 + 뒷줄 + 두 줄 옆
        self.assertEqual(b.shortfall(archer, back), 0)          # 원거리는 다 닿는다
        melee.slot = 0
        self.assertEqual(b.shortfall(melee, front), 0)
        self.assertEqual(b.shortfall(melee, back), 1)

    def test_plan_and_undo(self):
        b = self.make([{'hp': 10, 'atk': 1, 'role': 'melee'}, {'hp': 10, 'atk': 1, 'role': 'tank'}],
                      [{'hp': 10, 'atk': 1}])
        a0, a1 = b.allies
        self.assertIs(b.planner(), a0)
        self.assertFalse(b.plan(a0, 'move', 1))                    # 다른 아군이 선 칸
        self.assertTrue(b.plan(a0, 'move', 3))
        self.assertIs(b.planner(), a1)
        self.assertIs(b.unplan(), a0)
        self.assertIs(b.planner(), a0)
        b.plan(a0, 'defend')
        b.plan(a1, 'wait')
        self.assertTrue(b.ready())

    def test_share(self):
        b = self.make([{'hp': 100, 'atk': 1, 'role': 'support'}, {'hp': 100, 'atk': 1, 'role': 'tank'},
                       {'hp': 100, 'atk': 1, 'role': 'melee'}], [{'hp': 10, 'atk': 1}])
        sup, tank, melee = b.allies
        tank.hp, melee.hp = 40, 90
        self.assertIn('skill', b.kinds(sup))
        self.assertTrue(b.plan(sup, 'skill', None, 'share'))
        b.plan(tank, 'wait')
        b.plan(melee, 'wait')
        r = next(b.execute(a) for a in b.queue() if a['actor'] is sup)
        self.assertEqual(r['cost'], 50)                                # 체력 100 의 절반을 깎고
        self.assertEqual(sup.hp, 50)
        self.assertEqual((tank.hp, melee.hp), (65, 100))               # 깎은 양의 절반(25)씩, 최대 체력까지
        self.assertEqual(dict(r['healed']), {tank: 25, melee: 10})
        for rnd in (1, 2):                                             # 3턴에 한 번
            b.end_round()
            self.assertFalse(b.usable(sup, 'share'), rnd)
            self.assertEqual(b.cooldown(sup, 'share'), 3 - rnd)
            self.assertFalse(b.plan(sup, 'skill', None, 'share'))
        b.end_round()
        self.assertTrue(b.usable(sup, 'share'))
        sup.hp = 1
        self.assertFalse(b.usable(sup, 'share'))                       # 깎을 체력이 없으면 못 쓴다

    def test_scatter(self):
        foe = {'hp': 100, 'atk': 1, 'passive': True}
        b = self.make([{'hp': 10, 'atk': 20, 'role': 'ranged'}], [foe, foe, foe], enemy_slots=[0, 2, 4])
        archer = b.allies[0]
        self.assertEqual(archer.skills, ['scatter', 'aim'])
        self.assertFalse(b.plan(archer, 'skill', b.enemies[0], 'scatter'))   # 범위라 대상 없이
        self.assertTrue(b.plan(archer, 'skill', None, 'scatter'))
        r = next(b.execute(a) for a in b.queue() if a['actor'] is archer)
        self.assertEqual(r['kind'], 'area')
        self.assertEqual([e.hp for e in b.enemies], [90, 90, 90])            # 닿는 적 모두 평타의 절반
        b.end_round()
        self.assertFalse(b.usable(archer, 'scatter'))                        # 2턴에 한 번
        b.end_round()
        self.assertTrue(b.usable(archer, 'scatter'))

    def test_aim(self):
        foe = {'hp': 100, 'atk': 1, 'passive': True}
        b = self.make([{'hp': 10, 'atk': 20, 'role': 'ranged'}], [foe, foe])
        archer = b.allies[0]
        e0, e1 = b.enemies
        self.assertFalse(b.plan(archer, 'skill', e1, 'aim'))                 # 처음엔 대상 없이 모은다
        self.assertTrue(b.plan(archer, 'skill', None, 'aim'))
        self.assertEqual(b.plans[archer]['kind'], 'charge')
        self.play(b)
        self.assertEqual(archer.charging, 'aim')
        self.assertEqual((e0.hp, e1.hp), (100, 100))
        self.assertFalse(b.plan(archer, 'skill', None, 'aim'))               # 다음 턴엔 적 하나를 골라 쏜다
        self.assertTrue(b.plan(archer, 'skill', e1, 'aim'))
        self.play(b)
        self.assertEqual(e1.hp, 50)                                          # 평타의 2.5배
        self.assertIsNone(archer.charging)
        b.plan(archer, 'skill', None, 'aim')                                 # 모은 뒤 다른 행동을 하면 흩어진다
        self.play(b)
        b.plan(archer, 'defend')
        self.play(b)
        self.assertIsNone(archer.charging)

    def test_swap(self):
        b = self.make([{'hp': 10, 'atk': 1, 'role': 'tank'}, {'hp': 10, 'atk': 1, 'role': 'ranged'},
                       {'hp': 10, 'atk': 1, 'role': 'support'}], [{'hp': 10, 'atk': 1, 'passive': True}],
                      ally_slots=[0, 3, 4])
        tank, archer, sup = b.allies
        self.assertIn('swap', sup.skills)
        self.assertFalse(b.plan(sup, 'skill', tank, 'swap'))                  # 둘을 골라야
        self.assertFalse(b.plan(sup, 'skill', tank, 'swap', tank))            # 서로 다른 둘
        self.assertFalse(b.plan(sup, 'skill', tank, 'swap', b.enemies[0]))    # 아군끼리만
        self.assertTrue(b.plan(sup, 'skill', tank, 'swap', archer))
        self.assertEqual(b.step(b.plans[sup]), battle.STEP['move'])           # 이동 단계에
        b.plan(tank, 'wait')
        b.plan(archer, 'wait')
        self.play(b)
        self.assertEqual((tank.slot, archer.slot), (3, 0))
        self.assertTrue(b.usable(sup, 'swap'))                                # 쿨다운 없음

    def test_cleanse(self):
        b = self.make([{'hp': 100, 'atk': 1, 'role': 'support'}, {'hp': 100, 'atk': 1, 'role': 'melee'}],
                      [{'hp': 10, 'atk': 1, 'passive': True}])
        sup, melee = b.allies
        foe = b.enemies[0]
        melee.frozen, melee.poison, melee.bound = True, [[3, 5]], b.round + 1
        b.rng = random.Random()
        b.rng.random = lambda: 0.59                                           # 60% 안: 모두 풀린다
        r = b.cleanse(melee)
        self.assertFalse(r['failed'])
        self.assertEqual(melee.statuses(b.round), [])
        melee.frozen, melee.poison = True, [[3, 5]]
        b.rng.random = lambda: 0.6                                            # 60% 밖: 하나도 안 풀린다
        r = b.cleanse(melee)
        self.assertTrue(r['failed'])
        self.assertEqual(set(melee.statuses(b.round)), {'freeze', 'poison'})
        melee.frozen, melee.poison = False, []
        b.rng.random = lambda: 0.0                                            # 면역 중엔 덩굴에 맞아도 안 묶인다
        h = b.hit(foe, melee, 'vine')
        self.assertGreater(h['dmg'], 0)
        self.assertEqual((h['statuses'], b.held(melee)), ([], False))
        b.end_round()
        self.assertFalse(b.hit(foe, melee, 'vine')['statuses'])               # 2턴째도
        b.end_round()
        self.assertEqual(b.hit(foe, melee, 'vine')['statuses'], ['bind'])     # 3턴째부터 다시 걸린다

    def test_cleanse_plan(self):
        b = self.make([{'hp': 100, 'atk': 1, 'role': 'support'}, {'hp': 100, 'atk': 1, 'role': 'melee'}],
                      [{'hp': 10, 'atk': 1, 'passive': True}])
        sup, melee = b.allies
        self.assertFalse(b.plan(sup, 'skill', b.enemies[0], 'cleanse'))      # 아군에게만
        self.assertTrue(b.plan(sup, 'skill', melee, 'cleanse'))
        b.plan(melee, 'wait')
        self.play(b)
        self.assertTrue(b.warded(melee))
        for rnd in (1, 2):                                                    # 3턴에 한 번
            self.assertFalse(b.usable(sup, 'cleanse'), rnd)
            b.end_round()
        self.assertTrue(b.usable(sup, 'cleanse'))

    def test_plan_any_order(self):
        b = self.make([{'hp': 10, 'atk': 1, 'role': 'melee'}, {'hp': 10, 'atk': 1, 'role': 'tank'},
                       {'hp': 10, 'atk': 1, 'role': 'ranged'}], [{'hp': 10, 'atk': 1}])
        a0, a1, a2 = b.allies
        b.select(a2)                                                  # 셋째부터 골라도 된다
        self.assertIs(b.planner(), a2)
        b.plan(a2, 'defend')
        self.assertIs(b.planner(), a0)                                # 다음은 안 고른 첫 아군
        b.plan(a0, 'wait')
        b.select(a2)                                                  # 고른 아군을 다시 골라 바꾼다
        self.assertIs(b.planner(), a2)
        self.assertFalse(b.ready())                                   # a1 이 아직
        b.plan(a2, 'wait')
        self.assertEqual(b.plans[a2]['kind'], 'wait')
        self.assertIs(b.planner(), a1)
        b.plan(a1, 'defend')
        self.assertTrue(b.ready())

    def test_order_move_defend_attack_by_speed(self):
        b = self.make([{'hp': 50, 'atk': 1, 'role': 'melee', 'speed': 2},
                       {'hp': 50, 'atk': 1, 'role': 'ranged', 'speed': 9},
                       {'hp': 50, 'atk': 1, 'role': 'tank', 'speed': 1}],
                      [{'hp': 99, 'atk': 1, 'speed': 5}])
        slow, fast, tank = b.allies
        e = b.enemies[0]
        b.plan(slow, 'attack', e)
        b.plan(fast, 'attack', e)
        self.assertTrue(b.plan(tank, 'move', 5))
        order = [(a['actor'], a['kind']) for a in b.queue()]
        self.assertEqual(order[0], (tank, 'move'))                 # 이동이 먼저 (스피드가 가장 느려도)
        attackers = [f for f, k in order if k == 'attack']
        self.assertEqual(attackers, [fast, e, slow])               # 공격은 스피드 순 (아군·적 섞어서)

    def test_fast_kill_stops_enemy(self):
        b = self.make([{'hp': 5, 'atk': 50, 'role': 'melee', 'speed': 9}], [{'hp': 10, 'atk': 99, 'speed': 1}])
        b.plan(b.allies[0], 'attack', b.enemies[0])
        self.play(b)
        self.assertEqual(b.result(), 'win')
        self.assertEqual(b.allies[0].hp, 5)                        # 먼저 쓰러져서 때리지 못함

    def test_defend_halves_damage(self):
        b = self.make([{'hp': 100, 'atk': 1, 'role': 'melee'}], [{'hp': 100, 'atk': 20}])
        b.plan(b.allies[0], 'defend')
        self.play(b)
        self.assertEqual(b.allies[0].hp, 100 - round(20 * battle.DEFEND_MUL))
        self.assertFalse(b.allies[0].defending)                    # 수비는 그 턴만

    def test_attack_hits_cell(self):
        b = self.make([{'hp': 100, 'atk': 5, 'role': 'melee', 'speed': 1}, {'hp': 100, 'atk': 5, 'role': 'ranged'}],
                      [{'hp': 100, 'atk': 1, 'speed': 9}, {'hp': 100, 'atk': 1, 'speed': 9}], enemy_slots=[0, 1])
        a, r = b.allies
        e0, e1 = b.enemies
        b.plan(a, 'attack', e0)
        planned = b.plans[a]
        self.assertEqual(planned['cell'], 0)                      # 유닛이 아니라 칸을 노린다
        e0.slot = 3                                               # 뒤로 피하면
        act, _ = b.prepare(planned)
        self.assertIsNone(act['target'])
        self.assertTrue(b.execute(act)['miss'])                   # 빗나감
        e1.slot = 0                                               # 다른 적이 그 칸에 들어오면
        act, _ = b.prepare(planned)
        self.assertIs(act['target'], e1)                          # 그 적이 맞는다

    def test_move_dodges_enemy(self):
        b = self.make([{'hp': 100, 'atk': 1, 'role': 'melee'}], [{'hp': 100, 'atk': 30, 'reach': 'far'}])
        a = b.allies[0]
        b.plan(a, 'move', 3)                                      # 적이 노린 칸에서 비켜난다
        self.play(b)
        self.assertEqual(a.hp, 100)
        self.assertEqual(a.slot, 3)

    def test_lose(self):
        b = self.make([{'hp': 5, 'atk': 1, 'role': 'melee'}], [{'hp': 100, 'atk': 10}])
        b.plan(b.allies[0], 'wait')
        self.play(b)
        self.assertEqual(b.result(), 'lose')

    def test_taunt_and_support(self):
        b = self.make([{'hp': 50, 'atk': 2, 'role': 'tank'}, {'hp': 20, 'atk': 2, 'role': 'melee'},
                       {'hp': 20, 'atk': 2, 'buff': 5, 'role': 'support'}], [{'hp': 100, 'atk': 1}])
        e = b.enemies[0]
        hits = [b.pick_target(e).role for _ in range(200)]
        self.assertGreater(hits.count('tank'), 100)               # 탱커가 공격을 끌어온다
        melee = b.allies[1]
        melee.hp = 5
        self.assertIn('support', b.kinds(b.allies[2]))
        self.assertNotIn('support', b.kinds(melee))
        healed, _ = b.support(b.allies[2], melee)
        self.assertGreater(healed, 0)
        self.assertTrue(melee.boost)
        self.assertGreater(b.damage(melee, e), 2)                 # 힘을 받은 공격

    def test_support_spends_ink(self):
        allies = [battle.Fighter('ally', 0, {'hp': 100, 'atk': 1, 'role': 'melee'}, {'ink': {'black': 100, 'red': 40}}),
                  battle.Fighter('ally', 1, {'hp': 40, 'atk': 1, 'buff': 10, 'role': 'support'}, {'ink': {'black': 50}})]
        b = battle.Battle(allies, [battle.Fighter('enemy', 0, {'hp': 10, 'atk': 1})], random.Random(1), ink={'black': 30, 'red': 4})
        melee, sup = b.allies
        melee.hp = 50
        self.assertEqual(b.support_heal(sup, melee), 12)                # 2 + 버프 10 x 1
        self.assertEqual(b.support_cost(sup, melee), {'black': 12, 'red': 5})   # 그린 잉크 x 채운 비율 12% (올림)
        self.assertFalse(b.plan(sup, 'support', melee))                # 빨강이 모자라 고를 수 없다
        b.ink['red'] = 20
        self.assertTrue(b.plan(sup, 'support', melee))
        healed, cost = b.support(sup, melee)
        self.assertEqual((healed, melee.hp), (12, 62))
        self.assertEqual(b.ink, {'black': 18, 'red': 15})                # 잉크를 썼다
        melee.hp = melee.max_hp
        self.assertEqual(b.support_cost(sup, melee), {})                # 다친 데가 없으면 공짜 (힘만 보탠다)
        b.ink = {'black': 0, 'red': 0}
        melee.hp = 90
        self.assertEqual(b.support(sup, melee), (0, None))              # 고른 뒤 모자라졌으면 힘만
        self.assertTrue(melee.boost)

    def test_drain(self):
        b = self.make([{'hp': 100, 'atk': 20, 'role': 'melee'}], [{'hp': 100, 'atk': 1}, {'hp': 4, 'atk': 1}],
                      enemy_slots=[1, 0])
        melee = b.allies[0]
        small, big = b.enemies                                         # 칸 순서 (0: 체력 4, 1: 체력 100)
        melee.hp = 50
        self.assertIn('drain', melee.skills)
        self.assertIn('skill', b.kinds(melee))
        r = b.hit(melee, big, 'drain')
        self.assertEqual(r['dmg'], 10)                                 # 평타의 절반
        self.assertEqual((r['drained'], melee.hp), (5, 55))            # 넣은 딜의 절반을 체력으로
        r = b.hit(melee, small, 'drain')
        self.assertEqual(r['drained'], 2)                              # 남은 체력(4)만큼만 깎였으니 그 절반
        melee.hp = melee.max_hp
        self.assertEqual(b.hit(melee, big, 'drain')['drained'], 0)     # 최대 체력을 넘지 않는다

    def test_bind_holds_a_turn(self):
        b = self.make([{'hp': 99, 'atk': 1, 'role': 'melee'}, {'hp': 99, 'atk': 1, 'role': 'tank'}],
                      [{'hp': 99, 'atk': 5, 'attack': 'vine'}])
        melee, tank = b.allies
        r = b.hit(b.enemies[0], melee, 'vine')
        self.assertIn('bind', r['statuses'])
        b.end_round()
        self.assertTrue(b.held(melee))
        self.assertEqual(b.kinds(melee), ['wait'])                     # 다음 턴은 아무 행동도 못 한다
        self.assertTrue(b.plans[melee].get('held'))                    # 고르기 없이 넘어간다
        self.assertIs(b.planner(), tank)
        b.select(melee)
        self.assertIs(b.planner(), tank)                               # 묶인 아군은 고를 수 없다
        b.plan(tank, 'wait')
        self.assertTrue(b.ready())
        b.queue()
        b.end_round()
        self.assertFalse(b.held(melee))                                # 한 턴만
        self.assertIn('attack', b.kinds(melee))

    def test_taunt_skill(self):
        b = self.make([{'hp': 100, 'atk': 1, 'role': 'tank', 'speed': 1}, {'hp': 30, 'atk': 1, 'role': 'melee'},
                       {'hp': 30, 'atk': 1, 'role': 'ranged'}],
                      [{'hp': 999, 'atk': 5, 'speed': 9}, {'hp': 999, 'atk': 5, 'speed': 9}])
        tank, melee, ranged = b.allies
        self.assertIn('taunt', tank.skills)
        self.assertNotIn('taunt', melee.skills)
        self.assertIn('skill', b.kinds(tank))
        ranged.skills = []
        self.assertNotIn('skill', b.kinds(ranged))                # 스킬이 없으면 스킬 행동도 없다
        self.assertFalse(b.plan(tank, 'attack', None, 'taunt'))   # 도발은 공격이 아니라 스킬
        self.assertFalse(b.plan(tank, 'skill', b.enemies[0], 'taunt'))   # 도발은 대상 없이
        self.assertTrue(b.plan(tank, 'skill', None, 'taunt'))
        b.plan(melee, 'wait')
        b.plan(ranged, 'wait')
        q = b.queue()
        self.assertEqual(q[0]['skill'], 'taunt')                  # 스피드가 느려도 공격보다 먼저
        for a in q:
            a, _ = b.prepare(a)
            if a:
                b.execute(a)
        self.assertEqual((melee.hp, ranged.hp), (30, 30))         # 공격이 모두 탱커에게
        self.assertEqual(tank.hp, 100 - 2 * round(5 * battle.TAUNT_GUARD))   # 도발 중엔 피해 절반
        b.end_round()
        self.assertFalse(b.taunting(tank))                        # 도발은 그 턴만

    def test_taunt_out_of_reach(self):
        b = self.make([{'hp': 100, 'atk': 1, 'role': 'tank'}, {'hp': 30, 'atk': 1, 'role': 'melee'}],
                      [{'hp': 999, 'atk': 5}], ally_slots=[3, 0])
        melee, tank = b.allies                                    # 칸 순서로 놓인다
        b.taunters['ally'] = tank                                 # 뒷줄 탱커는 근거리 적에게 닿지 않는다
        a, _ = b.prepare(b.action(b.enemies[0], 'attack', melee))
        self.assertIs(a['target'], melee)

    def test_speed_stat(self):
        fast = stats.unit_stats({'frame': 'ranged', 'body': 'small', 'ink': {'black': 100}})
        slow = stats.unit_stats({'frame': 'tank', 'body': 'large', 'ink': {'black': 100}})
        self.assertGreater(fast['speed'], slow['speed'])
        self.assertTrue(all('speed' in e for e in stages.enemies('0-1')))



class BossTest(unittest.TestCase):
    """부위 보스: 0-7 최종보스 운반자 대장."""

    def make(self, ally_stats, ally_slots):
        allies = [battle.Fighter('ally', ally_slots[i], s) for i, s in enumerate(ally_stats)]
        enemies = [battle.Fighter('enemy', e['slot'], e, e) for e in stages.enemies('0-7')]
        b = battle.Battle(allies, enemies, random.Random(3))
        parts = {e.ref['mid']: e for e in b.enemies}
        return b, parts

    def test_boss_data(self):
        es = stages.enemies('0-7')
        self.assertEqual(sum(e['core'] for e in es), 1)
        self.assertTrue(all(e['boss'] == 'chief' and e['part'] for e in es))
        self.assertEqual({e['element'] for e in es}, {'fire', 'grass', 'water'})   # 부위마다 원소가 다르다

    def test_core_locked_until_others_gone(self):
        b, p = self.make([{'hp': 99, 'atk': 999, 'role': 'ranged'}], [1])
        archer = b.allies[0]
        core = p['chief_core']
        self.assertTrue(core.locked)
        self.assertFalse(b.can_hit(archer, core))
        self.assertNotIn(core, b.targets(archer))
        self.assertIn(p['chief_wings'], b.targets(archer))             # 날개(뒷줄)는 원딜만
        p['chief_flame'].hp = 0
        self.assertTrue(core.locked)                                    # 팔이 하나라도 남으면
        p['chief_vine'].hp = 0
        self.assertTrue(core.locked)                                    # 날개도 남아 있으면
        p['chief_wings'].hp = 0
        self.assertFalse(core.locked)                                   # 다른 부위를 다 없애면 드러난다
        self.assertTrue(b.can_hit(archer, core))

    def test_melee_cannot_reach_wings(self):
        b, p = self.make([{'hp': 99, 'atk': 5, 'role': 'melee'}], [1])
        self.assertNotIn(p['chief_wings'], b.targets(b.allies[0]))

    def test_wings_come_closer(self):
        b, p = self.make([{'hp': 99, 'atk': 5, 'role': 'melee'}], [1])
        wings = p['chief_wings']
        self.assertEqual(b.boss_dist(wings), 1)
        p['chief_flame'].hp = 0
        self.assertEqual(b.boss_dist(wings), 1)                         # 거리 0 인 덩굴 팔이 남았다
        p['chief_vine'].hp = 0                                           # 잠긴 핵은 셈하지 않는다
        self.assertEqual(b.boss_dist(wings), 0)                         # 거리 0 이 다 없어지면 다가온다
        self.assertEqual(b.targets(b.allies[0]), [wings])               # 근딜도 날개를 친다

    def test_melee_reaches_every_front_part(self):
        b, p = self.make([{'hp': 99, 'atk': 5, 'role': 'melee'}], [0])   # 맨 위 줄에서도 아래 덩굴 팔까지
        p['chief_flame'].hp = 0
        self.assertIn(p['chief_vine'], b.targets(b.allies[0]))
        self.assertNotIn(p['chief_wings'], b.targets(b.allies[0]))      # 날개는 원딜만
        p['chief_vine'].hp = p['chief_wings'].hp = 0
        self.assertIn(p['chief_core'], b.targets(b.allies[0]))          # 드러난 핵은 근딜도

    def test_core_falls_with_boss(self):
        b, p = self.make([{'hp': 99, 'atk': 9999, 'role': 'ranged'}], [1])
        p['chief_flame'].hp = p['chief_vine'].hp = p['chief_wings'].hp = 0
        r = b.hit(b.allies[0], p['chief_core'], 'basic')
        self.assertTrue(r['killed'])
        self.assertEqual(b.result(), 'win')

    def test_core_does_nothing(self):
        b, p = self.make([{'hp': 99, 'atk': 1, 'role': 'melee'}], [1])
        b.plan(b.allies[0], 'wait')
        b.queue()
        self.assertNotIn(p['chief_core'], b.plans)
        self.assertEqual(b.plans[p['chief_flame']]['skill'], 'flame')

    def test_splash_hits_everyone(self):
        b, p = self.make([{'hp': 99, 'atk': 1, 'role': 'tank'}, {'hp': 99, 'atk': 1, 'role': 'melee'},
                          {'hp': 99, 'atk': 1, 'role': 'ranged'}], [0, 2, 4])
        wings = p['chief_wings']
        a, _ = b.prepare(b.action(wings, 'skill', None, 'splash'))
        r = b.execute(a)
        self.assertEqual(r['kind'], 'area')
        self.assertEqual({h['target'] for h in r['hits']}, set(b.allies))
        self.assertTrue(all(f.hp < 99 for f in b.allies))

    def test_vine_binds_next_turn(self):
        b, p = self.make([{'hp': 99, 'atk': 1, 'role': 'melee'}], [2])
        hero = b.allies[0]
        a, _ = b.prepare(b.action(p['chief_vine'], 'skill', hero, 'vine'))
        r = b.execute(a)
        self.assertTrue(r['bound'])
        b.end_round()
        self.assertEqual(b.move_slots(hero), [])                       # 다음 턴은 움직이지 못한다
        self.assertNotIn('move', b.kinds(hero))
        b.end_round()
        self.assertTrue(b.move_slots(hero))                            # 그다음 턴엔 풀린다

    def test_dead_arm_stops_attacking(self):
        b, p = self.make([{'hp': 99, 'atk': 1, 'role': 'melee'}], [1])
        p['chief_flame'].hp = 0
        b.plan(b.allies[0], 'wait')
        b.queue()
        self.assertNotIn(p['chief_flame'], b.plans)


class PatternTest(unittest.TestCase):
    """보스 패턴·힘 모으기·상태 이상."""

    def make(self, sid, ally_stats, ally_slots):
        allies = [battle.Fighter('ally', ally_slots[i], s) for i, s in enumerate(ally_stats)]
        enemies = [battle.Fighter('enemy', e['slot'], e, e) for e in stages.enemies(sid)]
        b = battle.Battle(allies, enemies, random.Random(7))
        return b, {e.ref['mid']: e for e in b.enemies}

    def round_(self, b):
        for f in b.alive('ally'):
            b.plan(f, 'defend')
        for a in b.queue():
            a, _ = b.prepare(a)
            if a:
                b.execute(a)
        b.end_round()

    def test_pattern_cycles(self):
        b, p = self.make('0-7', [{'hp': 999, 'atk': 1, 'role': 'tank'}], [1])
        used = []
        for _ in range(4):
            b.plan(b.allies[0], 'defend')
            b.queue()
            used.append(b.plans[p['chief_flame']]['skill'])
            b.plans, b.planned, b.phase = {}, [], 'plan'
        self.assertEqual(used, ['flame', 'flame_wave', 'flame', 'flame_wave'])

    def test_charge_then_release(self):
        b, p = self.make('0-4', [{'hp': 999, 'atk': 1, 'role': 'tank'}, {'hp': 999, 'atk': 1, 'role': 'melee'}], [1, 0])
        red = p['tower_red']
        red.pi = 2                                                      # 다음은 쿵쿵 밟기 (힘 모으기)
        b.plan(b.allies[0], 'defend'); b.plan(b.allies[1], 'defend')
        b.queue()
        self.assertEqual(b.plans[red]['kind'], 'charge')               # 이번 턴은 예고만
        for a in sorted(b.plans.values(), key=b.order_key):
            a, _ = b.prepare(a)
            if a:
                b.execute(a)
        self.assertEqual(red.charging, 'stomp')
        b.end_round()
        b.plan(b.allies[0], 'defend'); b.plan(b.allies[1], 'defend')
        b.queue()
        self.assertEqual(b.plans[red]['skill'], 'stomp')
        a, _ = b.prepare(b.plans[red])
        r = b.execute(a)
        self.assertEqual(r['kind'], 'area')
        self.assertEqual({h['target'] for h in r['hits']}, set(b.allies))   # 앞줄 모두
        self.assertIsNone(red.charging)

    def test_core_wakes_when_revealed(self):
        b, p = self.make('0-7', [{'hp': 999, 'atk': 1, 'role': 'tank'}], [1])
        core = p['chief_core']
        p['chief_flame'].hp = p['chief_vine'].hp = p['chief_wings'].hp = 0
        b.plan(b.allies[0], 'defend')
        b.queue()
        self.assertEqual(b.plans[core]['kind'], 'charge')              # 드러나면 세 색 폭발을 모은다
        self.assertEqual(b.plans[core]['skill'], 'burst')

    def test_burn_ticks(self):
        b, p = self.make('0-7', [{'hp': 100, 'atk': 1, 'role': 'tank'}], [0])
        hero, flame = b.allies[0], p['chief_flame']
        r = b.hit(flame, hero, 'flame')
        self.assertIn('burn', r['statuses'])
        hp = hero.hp
        b.end_round()
        self.assertLess(hero.hp, hp)                                    # 턴이 끝나면 화상
        self.assertEqual(b.end_burns[0][0], hero)
        hp = hero.hp
        b.end_round()
        self.assertLess(hero.hp, hp)                                    # 2턴 동안
        hp = hero.hp
        b.end_round()
        self.assertEqual(hero.hp, hp)                                   # 그다음엔 끝
        self.assertNotIn('burn', hero.statuses(b.round))

    def test_weak_lowers_damage(self):
        b, p = self.make('0-7', [{'hp': 100, 'atk': 20, 'role': 'melee'}], [0])
        hero, flame = b.allies[0], p['chief_flame']
        normal = b.damage(hero, flame)
        b.hit(p['chief_wings'], hero, 'drip')
        self.assertEqual(b.damage(hero, flame), normal)                 # 이번 턴은 아직
        b.end_round()
        self.assertIn('weak', hero.statuses(b.round))
        self.assertLess(b.damage(hero, flame), normal)                  # 다음 턴 약화
        b.end_round()
        self.assertEqual(b.damage(hero, flame), normal)


class TowerTest(unittest.TestCase):
    """0-4 중간보스 운반자 탑: 아래 칸이 쓰러지면 위 칸들이 내려앉는다."""

    def make(self, ally_stats, ally_slots):
        allies = [battle.Fighter('ally', ally_slots[i], s) for i, s in enumerate(ally_stats)]
        enemies = [battle.Fighter('enemy', e['slot'], e, e) for e in stages.enemies('0-4')]
        b = battle.Battle(allies, enemies, random.Random(5))
        return b, {e.ref['mid']: e for e in b.enemies}

    def test_tower_data(self):
        es = stages.enemies('0-4')
        self.assertTrue(stages.stage('0-4').get('boss'))
        self.assertEqual(sorted(e['stack'] for e in es), [0, 1, 2])
        self.assertTrue(all(e['boss'] == 'tower' and e['part'] and not e['core'] for e in es))
        bottom = next(e for e in es if e['stack'] == 0)
        self.assertIn(bottom['slot'], battle.FRONT)                     # 맨 아래만 앞줄

    def test_melee_reaches_only_bottom(self):
        b, p = self.make([{'hp': 99, 'atk': 1, 'role': 'melee'}], [1])
        self.assertEqual(b.targets(b.allies[0]), [p['tower_red']])
        b2, p2 = self.make([{'hp': 99, 'atk': 1, 'role': 'ranged'}], [1])
        self.assertEqual(len(b2.targets(b2.allies[0])), 3)              # 원딜은 어느 칸이든

    def test_tower_sinks(self):
        b, p = self.make([{'hp': 99, 'atk': 9999, 'role': 'melee'}], [1])
        red, green, blue = p['tower_red'], p['tower_green'], p['tower_blue']
        slots = (red.slot, green.slot, blue.slot)
        r = b.hit(b.allies[0], red, 'basic')
        self.assertEqual(r['sunk'], [green, blue])                     # 위 칸들이 내려앉는다
        self.assertEqual((green.slot, blue.slot), slots[:2])
        self.assertEqual((b.level(green), b.level(blue)), (0, 1))
        self.assertEqual(b.targets(b.allies[0]), [green])               # 이제 초록이 맨 아래
        self.assertEqual((b.boss_dist(green), b.boss_dist(blue)), (0, 1))   # 거리도 한 칸씩 다가온다
        r = b.hit(b.allies[0], green, 'basic')
        self.assertEqual(r['sunk'], [blue])
        self.assertEqual(blue.slot, slots[0])
        self.assertIsNone(b.result())
        b.hit(b.allies[0], blue, 'basic')
        self.assertEqual(b.result(), 'win')

    def test_top_falls_without_sinking(self):
        b, p = self.make([{'hp': 99, 'atk': 9999, 'role': 'ranged'}], [1])
        r = b.hit(b.allies[0], p['tower_blue'], 'basic')                # 맨 위가 쓰러지면 아무도 안 움직인다
        self.assertEqual(r['sunk'], [])

    def test_pieces_stay_put(self):
        b, p = self.make([{'hp': 99, 'atk': 1, 'role': 'tank'}], [3])     # 닿는 아군이 없어도 앞으로 나오지 않는다
        p['tower_red'].hp = 0
        b.sink(p['tower_red'])
        b.plan(b.allies[0], 'wait')
        b.queue()
        self.assertTrue(all(a['kind'] != 'move' for a in b.plans.values()))


class ElementEffectTest(unittest.TestCase):
    """원소 효과: 아군이 칠 때만. 불 바로 화상, 번개 징징, 얼음 얼림."""
    def make(self, element, enemy_slots, hp=100, seed=1):
        hero = battle.Fighter('ally', 0, {'hp': 100, 'atk': 20, 'role': 'ranged', 'element': element, 'strength': 1.0})
        foes = [battle.Fighter('enemy', s, {'hp': hp, 'atk': 1}) for s in enemy_slots]
        return battle.Battle([hero], foes, random.Random(seed)), hero, foes

    def test_fire_scorches_right_after(self):
        b, hero, (foe,) = self.make('fire', [1])
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertEqual(r['dmg'], 20)
        self.assertEqual(r['scorch'], round(20 * battle.BURN_RATE))
        self.assertEqual(foe.hp, 100 - 20 - r['scorch'])                # 원래 피해 + 바로 화상
        self.assertNotIn('burn', foe.statuses(b.round))                 # 턴 끝 화상은 아니다

    def test_fire_scorch_can_finish(self):
        b, hero, (foe,) = self.make('fire', [1], hp=22)
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertTrue(r['killed'])
        self.assertEqual((foe.hp, r['scorch']), (0, 2))                 # 남은 체력만큼만

    def test_fire_scorch_deferred(self):
        b, hero, (foe,) = self.make('fire', [1])
        b.defer_scorch = True                                          # 전투 화면: 화상 피해는 잠깐 뒤에
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertTrue(r['scorch_due'])
        self.assertNotIn('scorch', r)
        self.assertEqual(foe.hp, 80)                                    # 아직 첫 피해만
        s = b.scorch(hero, foe)
        self.assertEqual((s['scorch'], foe.hp), (7, 73))
        foe.hp = 0
        self.assertIsNone(b.scorch(hero, foe))                          # 이미 쓰러졌으면 없음

    def test_deferred_scorch_breaks_core(self):
        b, p = BossTest.make(self, [{'hp': 100, 'atk': 20, 'role': 'ranged', 'element': 'fire', 'strength': 1.0}], [0])
        b.defer_scorch = True
        hero, core = b.allies[0], p['chief_core']
        p['chief_flame'].hp = p['chief_vine'].hp = p['chief_wings'].hp = 0
        core.hp = 2
        r = b.execute(b.action(hero, 'attack', core))
        self.assertTrue(r['killed'])                                    # 첫 피해로 끝났으면 화상은 없다
        self.assertIsNone(b.scorch(hero, core))
        b, p = BossTest.make(self, [{'hp': 100, 'atk': 20, 'role': 'ranged', 'element': 'fire', 'strength': 1.0}], [0])
        b.defer_scorch = True
        hero, core = b.allies[0], p['chief_core']
        p['chief_flame'].hp = p['chief_vine'].hp = 0
        core.hp = 25
        b.execute(b.action(hero, 'attack', core))
        s = b.scorch(hero, core)                                        # 화상 피해로 핵이 쓰러지면 남은 부위도 무너진다
        self.assertTrue(s['killed'])
        self.assertEqual(s['fallen'], [p['chief_wings']])

    def test_effect_needs_full_strength(self):
        b, hero, (foe,) = self.make('fire', [1])
        hero.strength = 0.99                                            # 원소 세기 100% 가 안 되면 원소 효과는 없다
        self.assertIsNone(b.effect(hero))
        hero.strength = 1.0
        self.assertEqual(b.effect(hero), 'fire')
        self.assertIsNone(b.effect(foe))                                # 적은 원소 효과가 없다

    def test_grass_grows_each_round(self):
        b, hero, (foe,) = self.make('grass', [1])
        hero.hp = 50
        b.end_round()
        self.assertEqual(hero.hp, 58)                                   # 최대 체력 100 의 8%
        self.assertEqual(b.end_grows, [(hero, 8)])
        hero.hp = 97
        b.end_round()
        self.assertEqual((hero.hp, b.end_grows), (100, [(hero, 3)]))    # 최대 체력까지만
        b.end_round()
        self.assertEqual(b.end_grows, [])                               # 다 찼으면 없음

    def test_water_weakens_and_slows(self):
        b, hero, (foe, other) = self.make('water', [1, 2])
        foe.speed = other.speed = 9
        foe.atk = other.atk = 20
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertEqual(set(r['statuses']), {'weak', 'slow'})
        normal = b.damage(other, hero)
        b.end_round()
        self.assertLess(b.damage(foe, hero), normal)                    # 다음 턴 약화
        self.assertEqual(b.damage(other, hero), normal)
        acts = sorted([b.action(foe, 'attack', hero), b.action(other, 'attack', hero), b.action(hero, 'attack', foe)],
                      key=b.order_key)
        self.assertIs(acts[-1]['actor'], foe)                           # 느려져서 맨 뒤 (빠르기 9 인데도)
        b.end_round()
        self.assertNotIn('slow', foe.statuses(b.round))                 # 한 턴만

    def test_poison_ticks_three_rounds(self):
        b, hero, (foe,) = self.make('poison', [1])
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertIn('poison', r['statuses'])
        b.execute(b.action(hero, 'attack', foe))                        # 겹쳐 걸린다
        hp = foe.hp
        b.end_round()
        self.assertEqual(b.end_poisons, [(foe, 10)])                    # 공격력 20 x 0.25 = 5, 두 겹
        self.assertEqual(foe.hp, hp - 10)
        b.end_round()
        b.end_round()
        self.assertEqual(len(b.end_poisons), 1)                         # 3턴째까지
        b.end_round()
        self.assertEqual(b.end_poisons, [])
        self.assertNotIn('poison', foe.statuses(b.round))

    def test_light_blinds_next_round(self):
        b, hero, (foe,) = self.make('light', [1])
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertIn('blind', r['statuses'])
        self.assertEqual(foe.blind, b.round + 1)                        # 다음 턴에 헛친다
        b.end_round()
        self.assertIn('blind', foe.statuses(b.round))
        hero.hp = 1000
        misses = 0
        for _ in range(400):                                            # 반쯤 헛친다
            a, why = b.prepare(b.action(foe, 'attack', hero))
            if a is None:
                self.assertEqual(why, battle.STATUS_NAMES['blind'])
                misses += 1
        self.assertTrue(120 < misses < 280)
        foe.charging = 'eruption'                                       # 모으던 힘도 흩어진다
        while b.prepare(b.action(foe, 'attack', hero))[0] is not None:
            foe.charging = 'eruption'
        self.assertIsNone(foe.charging)
        a, why = b.prepare(b.action(foe, 'defend'))                     # 치는 행동이 아니면 그대로
        self.assertIsNotNone(a)
        b.end_round()
        self.assertNotIn('blind', foe.statuses(b.round))                # 한 턴만
        self.assertIsNotNone(b.prepare(b.action(foe, 'attack', hero))[0])

    def test_light_needs_full_strength(self):
        b, hero, (foe,) = self.make('light', [1])
        hero.strength = 0.9
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertNotIn('blind', r['statuses'])

    def test_light_raises_damage(self):
        b, hero, (foe,) = self.make('light', [1])
        full = b.damage(hero, foe)
        hero.strength = 0.9                                             # 세기 100% 가 안 되면 공격력은 그대로
        self.assertAlmostEqual(full / b.damage(hero, foe), battle.LIGHT_POWER, delta=0.1)

    def test_no_effect_when_weak(self):
        b, hero, (foe,) = self.make('fire', [1])
        foe.element = 'water'                                           # 불은 물에 약하다: 원소 효과 없음
        self.assertIsNone(b.effect(hero, foe))
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertNotIn('scorch', r)
        self.assertNotIn('scorch_due', r)
        foe.element = 'grass'
        self.assertEqual(b.effect(hero, foe), 'fire')

    def test_poison_kill_breaks_core(self):
        b, p = BossTest.make(self, [{'hp': 100, 'atk': 20, 'role': 'ranged', 'element': 'poison', 'strength': 1.0}], [0])
        core = p['chief_core']
        core.poison = [[3, 5]]
        core.hp = 5
        b.end_round()
        self.assertFalse(core.alive)
        self.assertEqual({x for x in b.end_fallen}, {x for x in b.enemies if x is not core})   # 남은 부위도 무너진다

    def test_enemy_element_has_no_effect(self):
        b, hero, (foe,) = self.make(None, [1])
        foe.element, foe.atk = 'fire', 10
        r = b.hit(foe, hero, 'basic')
        self.assertNotIn('scorch', r)                                   # 적은 원소 효과 없음

    def test_lightning_chains_to_neighbor(self):
        b, hero, (foe, side, far) = self.make('lightning', [0, 1, 5])  # 0 옆은 1·3·4, 5 는 멀다
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertEqual(r['dmg'], 20)
        self.assertIs(r['chain']['target'], side)
        self.assertEqual(r['chain']['dmg'], round(20 * battle.CHAIN_POWER))
        self.assertEqual(far.hp, 100)

    def test_lightning_alone_hits_twice(self):
        b, hero, (foe,) = self.make('lightning', [1])
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertIs(r['chain']['target'], foe)                        # 옆에 아무도 없으면 대상에게 두 번
        self.assertEqual(foe.hp, 100 - 20 - round(20 * battle.CHAIN_POWER))

    def test_lightning_chain_after_kill(self):
        b, hero, (foe, side) = self.make('lightning', [1, 0], hp=10)
        r = b.execute(b.action(hero, 'attack', foe))
        self.assertTrue(r['killed'])
        self.assertIs(r['chain']['target'], side)                       # 쓰러져도 옆으로는 튄다
        b2, hero2, (lone,) = self.make('lightning', [1], hp=10)
        self.assertIsNone(b2.execute(b2.action(hero2, 'attack', lone))['chain'])

    def test_ice_freezes_sometimes(self):
        frozen = 0
        for seed in range(400):
            b, hero, (foe,) = self.make('ice', [1], seed=seed)
            r = b.execute(b.action(hero, 'attack', foe))
            frozen += foe.frozen
            self.assertEqual(foe.frozen, 'freeze' in r['statuses'])
        self.assertTrue(0.3 < frozen / 400 < 0.5)                       # 40%

    def test_frozen_thaws_on_own_turn(self):
        acted = 0
        for seed in range(400):
            b, hero, (foe,) = self.make(None, [1], seed=seed)
            foe.frozen = True
            a, why = b.prepare(b.action(foe, 'attack', hero))
            if a:
                acted += 1
                self.assertTrue(a['thawed'])
                self.assertFalse(foe.frozen)                            # 깨면 풀린다
            else:
                self.assertEqual(why, '얼림')
                self.assertTrue(foe.frozen)                             # 못 깨면 그대로
        self.assertTrue(0.4 < acted / 400 < 0.6)                        # 50%



class BossSkillEffectTest(unittest.TestCase):
    """에피 1~7 보스 스킬 효과: 얼림(확률)·독(턴 수)·느려짐."""

    def make(self, seed=1):
        boss = battle.Fighter('enemy', 0, {'hp': 100, 'atk': 20, 'boss': 'x', 'dist': 0})
        hero = battle.Fighter('ally', 0, {'hp': 500, 'atk': 1, 'role': 'tank'})
        return battle.Battle([hero], [boss], random.Random(seed)), boss, hero

    def test_skill_effects_are_listed(self):
        for sk in battle.SKILLS.values():
            self.assertIn('name', sk)
            if 'freeze' in sk:
                self.assertTrue(0 < sk['freeze'] <= 1)

    def test_poison_skill(self):
        b, boss, hero = self.make()
        r = b.hit(boss, hero, 'venom')
        self.assertIn('poison', r['statuses'])
        self.assertEqual(hero.poison, [[3, round(20 * battle.POISON_RATE)]])
        hp = hero.hp
        b.end_round()
        self.assertEqual(hero.hp, hp - round(20 * battle.POISON_RATE))   # 턴 끝 독 피해

    def test_slow_skill(self):
        b, boss, hero = self.make()
        r = b.hit(boss, hero, 'spark')
        self.assertIn('slow', r['statuses'])
        self.assertIn('slow', hero.statuses(b.round + 1))   # 다음 턴 느려짐

    def test_freeze_skill_chance(self):
        frozen = 0
        for seed in range(200):
            b, boss, hero = self.make(seed)
            frozen += 'freeze' in b.hit(boss, hero, 'frost_pinch')['statuses']
        self.assertTrue(70 < frozen < 130)                   # 50%

    def test_tidal_weak_and_slow(self):
        b, boss, hero = self.make()
        r = b.hit(boss, hero, 'tidal')
        self.assertIn('weak', r['statuses'])
        self.assertIn('slow', r['statuses'])

    def test_devour_drains(self):
        b, boss, hero = self.make()
        boss.hp = 50
        r = b.hit(boss, hero, 'devour')
        self.assertEqual(r['drained'], round(r['dmg'] * 0.5))
        self.assertEqual(boss.hp, 50 + r['drained'])


class EpisodeDataTest(unittest.TestCase):
    """에피 1~7: 스테이지 7개, N-4 중간보스·N-7 최종보스, 보스마다 생김새(boss)가 다르다, 그림·스킬이 있다."""

    def test_every_episode(self):
        bosses = []
        for w in range(1, 8):
            for sid in stages.stage_ids(w):
                st = stages.stage(sid)
                self.assertIsNotNone(st, sid)
                es = stages.enemies(sid)
                self.assertTrue(es, sid)
                self.assertEqual(len({e['slot'] for e in es}), len(es), sid)
                n = int(sid.split('-')[1])
                self.assertEqual(bool(st.get('boss')), n in (4, 7), sid)
                self.assertEqual(bool(st.get('final')), n == 7, sid)
                if n in (4, 7):
                    helpers = [e for e in es if e['role'] == 'support']           # 7-7 남자 (보스를 고치는 적 서포터)
                    es = [e for e in es if e['role'] != 'support']
                    self.assertEqual(len(helpers), 1 if sid == '7-7' else 0, sid)
                    names = {e['boss'] for e in es}
                    self.assertEqual(len(names), 1, sid)
                    self.assertTrue(all(e['part'] for e in es), sid)
                    self.assertLessEqual(sum(e['core'] for e in es), 1, sid)
                    if any(e['core'] for e in es):
                        self.assertTrue(any(e['guard'] for e in es), sid)   # 핵을 감싼 부위가 있다
                    self.assertTrue(any(e['dist'] == 0 for e in es), sid)   # 근거리로 칠 부위가 있다
                    bosses += list(names)
                for e in es:
                    self.assertTrue(os.path.exists(os.path.join(os.path.dirname(stages.DIR), 'image', *e['image'])), e['mid'])
                    for sk in e['pattern'] or [e['attack']]:
                        self.assertIn(sk, battle.SKILLS, e['mid'])
        self.assertEqual(len(bosses), 14)
        self.assertEqual(len(set(bosses + ['tower', 'chief'])), 16)          # 모두 다른 보스

    def test_episode_mobs_differ(self):
        forms = set()
        for w in range(1, 8):
            mobs = {e['mid'].split('_')[0] for sid in stages.stage_ids(w) for e in stages.enemies(sid)
                    if not e['part'] and e['role'] != 'support'}
            self.assertEqual(len(mobs), 1, w)                                # 에피 안에서는 한 생김새
            forms |= mobs
        self.assertEqual(len(forms), 7)                                      # 에피마다 다른 잡몹

    def test_boss_battles_run(self):
        """에피 1~7 보스와 몇 턴 싸워도 규칙이 깨지지 않는다."""
        for w in range(1, 8):
            for sid in (f'{w}-4', f'{w}-7'):
                allies = [battle.Fighter('ally', s, {'hp': 4000, 'atk': 80, 'role': r})
                          for s, r in ((0, 'tank'), (1, 'melee'), (3, 'ranged'), (4, 'support'))]
                enemies = [battle.Fighter('enemy', e['slot'], e, e) for e in stages.enemies(sid)]
                b = battle.Battle(allies, enemies, random.Random(w))
                for _ in range(120):
                    if b.result():
                        break
                    for f in b.alive('ally'):
                        if f in b.plans:
                            continue
                        tg = b.targets(f)
                        if tg:
                            b.plan(f, 'attack', tg[0])
                        else:
                            b.plan(f, 'defend')
                    for a in b.queue():
                        a, _ = b.prepare(a)
                        if a:
                            b.execute(a)
                    b.end_round()
                self.assertEqual(b.result(), 'win', sid)


class DifficultyUnlockTest(unittest.TestCase):
    def test_harder_from_episode_two(self):
        self.assertEqual(stages.hard(0), 1.0)
        self.assertEqual(stages.hard(1), 1.0)
        self.assertAlmostEqual(stages.hard(2), 1 + stages.HARD_STEP)
        self.assertGreater(stages.hard(7), stages.hard(6))
        m = stages.monster('frog_green')
        e = stages.enemies('2-1')[0]
        self.assertEqual(e['hp'], round(m['hp'] * stages.hard(2)))
        self.assertEqual(stages.enemies('1-1')[0]['hp'], stages.monster('ember_red')['hp'])   # 에피 1 은 그대로

    def test_unlock_all(self):
        data = save_data.blank(1, now=0)
        self.assertFalse(stages.unlocked(data, '5-3'))
        data['unlock_all'] = True
        self.assertTrue(all(stages.unlocked(data, sid) for w in range(8) for sid in stages.stage_ids(w)))
        self.assertFalse(stages.is_cleared(data, '5-3'))                     # 깬 것으로 치지는 않는다 (첫 클리어 보너스 그대로)


class EnemySupportTest(unittest.TestCase):
    """7-7 남자: 적 서포터. 공격하지 않고 가장 다친 편을 잉크 없이 고치고 힘을 보탠다. 쓰러뜨릴 수 있다."""

    def make(self):
        allies = [battle.Fighter('ally', 3, {'hp': 500, 'atk': 30, 'role': 'ranged'}),
                  battle.Fighter('ally', 0, {'hp': 500, 'atk': 30, 'role': 'melee'})]
        enemies = [battle.Fighter('enemy', e['slot'], e, e) for e in stages.enemies('7-7')]
        b = battle.Battle(allies, enemies, random.Random(2), ink={})
        return b, {e.ref['mid']: e for e in b.enemies}

    def test_man_in_final(self):
        es = {e['mid']: e for e in stages.enemies('7-7')}
        man = es['ink_man']
        self.assertEqual(man['role'], 'support')
        self.assertGreater(man['buff'], 0)
        self.assertTrue(man['behind'])

    def test_man_mends_most_hurt(self):
        b, p = self.make()
        man, pen = p['ink_man'], p['ink_pen']
        pen.hp = pen.max_hp // 3
        p['ink_brush'].hp = p['ink_brush'].max_hp - 1
        self.assertIs(b.mend_target(man), pen)
        b.plan_enemies()
        a = b.plans[man]
        self.assertEqual((a['kind'], a['target']), ('support', pen))
        before = pen.hp
        r = b.execute(a)
        self.assertEqual(r['healed'], pen.hp - before)
        self.assertGreater(r['healed'], 0)
        self.assertEqual(r['cost'], {})                                 # 잉크를 쓰지 않는다
        self.assertTrue(pen.boost)                                      # 힘도 보탠다

    def test_man_can_be_defeated(self):
        b, p = self.make()
        melee, archer = b.allies                                       # 칸 순서 (0 근딜, 3 원딜)
        man = p['ink_man']
        self.assertIn(man, b.targets(archer))                          # 원거리로 친다
        self.assertNotIn(man, b.targets(melee))                        # 뒷줄이라 근거리는 못 친다
        man.hp = 1
        b.hit(archer, man, 'basic')
        self.assertFalse(man.alive)
        self.assertNotIn(man, [x for x in b.alive('enemy')])


if __name__ == '__main__':
    unittest.main()
