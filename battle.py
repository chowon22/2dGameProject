"""턴제 전투 규칙 (PRD 6장). pico2d 와 무관한 순수 로직 (tests/test_battle.py). 화면은 battle_mode.

자리: 편마다 6칸 — 0·1·2 앞줄, 3·4·5 뒷줄 (칸 % 3 = 줄: 위·가운데·아래). 칸 s 의 바로 뒤는 s + 3.

한 턴 = 고르기 → 해내기
- 고르기: 살아 있는 아군마다 이번 턴 행동을 하나씩 고른다 (plan). 다 고르면 적도 고른다 (plan_enemies)
  · 이동: 붙은 빈칸(앞뒤·위아래 한 칸)으로
  · 수비: 이번 턴 받는 피해 x DEFEND_MUL
  · 공격: 평타로 적 하나. 근거리는 적 앞줄(0·1·2) 중 가까운 칸만 — 자기 줄과 바로 옆 줄 (가운데 줄이면 3칸,
    가장자리 줄이면 2칸). 원거리는 모든 칸
  · 스킬: 역할마다 가진 스킬(ROLE_SKILLS) 중 하나. 적에게 쓰는 스킬은 공격처럼 공격 단계에,
    자기에게 쓰는 스킬(self)은 대상 없이 수비 단계에 해낸다 — 탱커 도발: 이번 턴 적의 공격이 모두 탱커에게,
    도발한 탱커는 받는 피해 x TAUNT_GUARD
    (도발한 탱커에게 닿지 않는 적, 예를 들어 뒷줄 탱커와 근거리 적은 원래대로 친다)
  · 지원: 서포터만, 아군 하나를 치료 + 이번 턴 공격 힘 보태기
  · 넘기기: 아무것도 안 함
- 해내기 (queue 순서대로 prepare → execute): 이동 → 수비·지원 → 공격. 같은 단계 안에서는 스피드가 빠른 순
  (아군·적 섞어서. 같으면 아군 먼저, 그다음 칸 순). 먼저 쓰러진 유닛은 행동하지 못한다.
- 공격은 유닛이 아니라 칸을 노린다: 고를 때 누른 유닛이 서 있던 칸(cell)에, 칠 때 서 있는 유닛이 맞는다.
  이동으로 그 칸을 떠났으면 피하고(빗나감), 다른 유닛이 그 칸으로 들어왔으면 그 유닛이 맞는다.
  적도 아군이 고른 뒤 그때 아군이 서 있는 칸을 노리므로, 이동은 공격을 피하는 수가 된다 (도발은 예외: 탱커에게)
- 적: 닿는 아군이 있으면 공격 (탱커가 있으면 탱커 쪽으로 더 자주), 없으면 수비.
  근거리 적이 뒷줄에 있고 바로 앞 칸이 비었으면 ADVANCE 확률로 앞으로 나온다 (뒷줄에 숨어 버티지 않게)
- 적이 다 쓰러지면 승리, 아군이 다 쓰러지면 패배
"""
import random

import stats

SLOTS = 6
FRONT = (0, 1, 2)
POWER_UP = 1.3        # 서포터가 힘을 보탠 공격 배율
TAUNT = 0.6           # 닿는 탱커가 있으면 적이 탱커를 노릴 확률
DEFEND_MUL = 0.5      # 수비하면 받는 피해 배율
TAUNT_GUARD = 0.5     # 도발한 탱커가 받는 피해 배율
ADVANCE = 0.5         # 뒷줄 근거리 적이 앞 칸이 비었을 때 앞으로 나올 확률
STEP = {'move': 0, 'defend': 1, 'support': 1, 'attack': 2, 'skill': 2}   # 해내는 단계 (이동 → 수비·지원·자기 스킬 → 공격·스킬)
KINDS = ('move', 'defend', 'attack', 'skill', 'support', 'wait')

# 'basic' 은 공격(평타), 나머지는 스킬 행동에서 고른다. reach None = 쓰는 유닛의 사거리 ('near' 앞줄만 / 'far' 모든 칸)
# self True = 자기에게 쓰는 스킬 (대상 없음, 수비 단계)
SKILLS = {
    'basic': {'name': '평타', 'power': 1.0, 'reach': None},
    'taunt': {'name': '도발', 'self': True},
}
ROLE_SKILLS = {'tank': ['taunt']}   # 역할마다 쓸 수 있는 스킬 (평타는 빼고)


def neighbors(slot):
    """붙은 칸: 같은 줄 앞뒤, 같은 열 위아래."""
    row, lane = divmod(slot, 3)
    out = [(1 - row) * 3 + lane]
    for d in (-1, 1):
        if 0 <= lane + d < 3:
            out.append(row * 3 + lane + d)
    return sorted(out)


def reach_of(st):
    if st.get('reach'):
        return st['reach']
    return 'far' if st.get('role') == 'ranged' else 'near'


class Fighter:
    def __init__(self, side, slot, st, ref=None):
        self.side, self.slot, self.ref = side, slot, ref
        self.home = slot                      # 전투를 시작한 칸 (세이브의 자리)
        self.role = st.get('role')
        self.max_hp = self.hp = max(1, round(st['hp']))
        self.atk = st['atk']
        self.buff = st.get('buff', 0)
        self.speed = st.get('speed', 5)
        self.reach = reach_of(st)
        self.skills = list(st.get('skills') or ROLE_SKILLS.get(self.role, []))   # 스킬 (평타 빼고)
        self.element = st.get('element')
        self.strength = st.get('strength', 0.5)
        self.boost = False
        self.defending = False

    @property
    def alive(self):
        return self.hp > 0

    def info(self):
        return {'element': self.element, 'strength': self.strength}


def _element_mul(a, d):
    return stats.element_mul(a.info(), d.info())


class Battle:
    def __init__(self, allies, enemies, rng=None):
        self.allies = sorted(allies, key=lambda f: f.slot)
        self.enemies = sorted(enemies, key=lambda f: f.slot)
        self.rng = rng or random.Random()
        self.round = 1
        self.phase = 'plan'                   # 'plan' 고르기 / 'run' 해내기
        self.plans = {}                       # Fighter → 행동 {'actor', 'kind', 'target', 'skill'}
        self.taunters = {}                    # 편 → 이번 턴 도발한 유닛
        self.planned = []                     # 고른 순서 (되돌리기용)

    # ------------------------------------------------------------ 상태
    def side(self, side):
        return self.allies if side == 'ally' else self.enemies

    def alive(self, side):
        return [f for f in self.side(side) if f.alive]

    def foe_side(self, f):
        return 'enemy' if f.side == 'ally' else 'ally'

    def at(self, side, slot):
        """그 칸에 서 있는 (살아 있는) 유닛."""
        return next((f for f in self.side(side) if f.alive and f.slot == slot), None)

    def result(self):
        if not self.alive('enemy'):
            return 'win'
        if not self.alive('ally'):
            return 'lose'
        return None

    # ------------------------------------------------------------ 사거리
    def skill_reach(self, f, skill='basic'):
        return SKILLS[skill]['reach'] or f.reach

    def can_hit(self, f, target, skill='basic'):
        if not target or not target.alive or target.side == f.side:
            return False
        if self.skill_reach(f, skill) == 'far':
            return True
        return target.slot in FRONT and abs(target.slot % 3 - f.slot % 3) <= 1   # 가까운 앞줄 (옆 줄까지)

    def targets(self, f, skill='basic'):
        return [t for t in self.alive(self.foe_side(f)) if self.can_hit(f, t, skill)]

    def self_skill(self, skill):
        return SKILLS[skill].get('self', False)

    def usable(self, f, skill):
        """스킬을 지금 쓸 수 있는지 (자기 스킬은 언제나, 공격 스킬은 닿는 적이 있으면)."""
        return self.self_skill(skill) or bool(self.targets(f, skill))

    def taunting(self, f):
        return self.taunters.get(f.side) is f and f.alive

    def move_slots(self, f):
        return [s for s in neighbors(f.slot) if self.at(f.side, s) is None]

    # ------------------------------------------------------------ 고르기
    def planner(self):
        """지금 행동을 고를 아군 (다 골랐으면 None)."""
        if self.phase != 'plan':
            return None
        return next((f for f in self.allies if f.alive and f not in self.plans), None)

    def kinds(self, f):
        """f 가 고를 수 있는 행동."""
        out = []
        if self.move_slots(f):
            out.append('move')
        out.append('defend')
        if self.targets(f):
            out.append('attack')
        if any(self.usable(f, s) for s in f.skills):
            out.append('skill')
        if f.role == 'support':
            out.append('support')
        out.append('wait')
        return out

    def valid(self, f, kind, target=None, skill='basic'):
        if kind not in self.kinds(f):
            return False
        if kind == 'move':
            return target in self.move_slots(f)
        if kind == 'attack':
            return skill == 'basic' and self.can_hit(f, target)
        if kind == 'skill':
            if skill not in f.skills:
                return False
            return target is None if self.self_skill(skill) else self.can_hit(f, target, skill)
        if kind == 'support':
            return target is not None and target.alive and target.side == f.side
        return True

    def plan(self, f, kind, target=None, skill='basic'):
        """행동을 고른다. 고를 수 없는 행동이면 False."""
        if not self.valid(f, kind, target, skill):
            return False
        self.plans[f] = self.action(f, kind, target, skill)
        if f not in self.planned:
            self.planned.append(f)
        return True

    def action(self, f, kind, target=None, skill='basic'):
        """행동 기록. 공격·적에게 쓰는 스킬은 노린 칸(cell)도 적어 둔다."""
        a = {'actor': f, 'kind': kind, 'target': target, 'skill': skill}
        if kind in ('attack', 'skill') and target is not None:
            a['cell'] = target.slot
        return a

    def unplan(self):
        """마지막에 고른 아군의 행동을 지운다. 그 아군을 돌려준다 (없으면 None)."""
        while self.planned:
            f = self.planned.pop()
            if self.plans.pop(f, None):
                return f
        return None

    def ready(self):
        return self.phase == 'plan' and self.planner() is None

    def plan_enemies(self):
        reserved = set()
        for e in self.alive('enemy'):
            front = e.slot - 3
            if (e.reach == 'near' and e.slot >= 3 and self.at('enemy', front) is None and front not in reserved
                    and self.rng.random() < ADVANCE):
                reserved.add(front)
                self.plans[e] = {'actor': e, 'kind': 'move', 'target': front, 'skill': 'basic'}
                continue
            target = self.pick_target(e)
            if target:
                self.plans[e] = self.action(e, 'attack', target)
            else:
                self.plans[e] = {'actor': e, 'kind': 'defend', 'target': None, 'skill': 'basic'}

    def pick_target(self, e, skill='basic'):
        tgts = self.targets(e, skill)
        if not tgts:
            return None
        tanks = [a for a in tgts if a.role == 'tank']
        if tanks and self.rng.random() < TAUNT:
            return self.rng.choice(tanks)
        return self.rng.choice(tgts)

    # ------------------------------------------------------------ 해내기
    def step(self, a):
        if a['kind'] == 'skill' and self.self_skill(a['skill']):
            return STEP['defend']
        return STEP[a['kind']]

    def order_key(self, a):
        f = a['actor']
        return self.step(a), -f.speed, f.side != 'ally', f.slot

    def queue(self):
        """적도 고르고, 이번 턴 해낼 행동들을 순서대로 (이동 → 수비·지원 → 공격, 단계마다 스피드 순)."""
        self.plan_enemies()
        self.phase = 'run'
        acts = [a for a in self.plans.values() if a['kind'] in STEP]
        return sorted(acts, key=self.order_key)

    def prepare(self, a):
        """해내기 직전 확인: (해낼 행동 또는 None, 못 할 때 까닭).
        공격은 노린 칸에 지금 서 있는 유닛이 대상 (아무도 없으면 target None = 빗나감). 도발한 탱커가 있으면 탱커."""
        f = a['actor']
        if not f.alive:
            return None, None
        kind = a['kind']
        if kind == 'move':
            if self.at(f.side, a['target']) is not None:
                return None, '길이 막혔어요'
            return a, None
        if kind == 'support':
            if not a['target'] or not a['target'].alive:
                return None, None
            return a, None
        if kind == 'skill' and self.self_skill(a['skill']):
            return a, None
        if kind in ('attack', 'skill'):
            lure = self.taunters.get(self.foe_side(f))
            if lure is not None and self.can_hit(f, lure, a['skill']):
                return dict(a, target=lure, lured=lure.slot != a['cell']), None   # 도발에 끌려간다
            return dict(a, target=self.at(self.foe_side(f), a['cell'])), None
        return a, None

    def execute(self, a):
        """행동을 해낸다. 결과 {'kind', ...}."""
        f, kind, t = a['actor'], a['kind'], a['target']
        if kind == 'move':
            old, f.slot = f.slot, t
            return {'kind': kind, 'from': old, 'to': t}
        if kind == 'defend':
            f.defending = True
            return {'kind': kind}
        if kind == 'support':
            return {'kind': kind, 'healed': self.support(f, t)}
        if kind == 'skill' and self.self_skill(a['skill']):
            if a['skill'] == 'taunt':
                self.taunters[f.side] = f
            return {'kind': a['skill']}
        if t is None:   # 노린 칸이 비었다 (이동해서 피함)
            f.boost = False
            return {'kind': 'attack', 'miss': True, 'cell': a['cell']}
        dmg, mul = self.attack(f, t, a['skill'])
        return {'kind': 'attack', 'dmg': dmg, 'mul': mul, 'target': t, 'killed': not t.alive}

    def end_round(self):
        for f in self.allies + self.enemies:
            f.defending = False
        self.plans, self.planned = {}, []
        self.taunters = {}
        self.round += 1
        self.phase = 'plan'

    # ------------------------------------------------------------ 계산
    def damage(self, attacker, target, skill='basic'):
        mul = _element_mul(attacker, target) * SKILLS[skill]['power']
        if attacker.boost:
            mul *= POWER_UP
        if target.defending:
            mul *= DEFEND_MUL
        if self.taunting(target):
            mul *= TAUNT_GUARD
        return max(1, round(attacker.atk * mul))

    def attack(self, attacker, target, skill='basic'):
        """피해를 주고 (피해, 상성 배율) 을 돌려준다."""
        dmg = self.damage(attacker, target, skill)
        target.hp = max(0, target.hp - dmg)
        attacker.boost = False
        return dmg, _element_mul(attacker, target)

    def support(self, supporter, ally):
        """서포터: 아군 치료 + 이번 턴 공격 힘 보태기. 치료한 양."""
        amount = round(3 + supporter.buff * 2)
        before = ally.hp
        ally.hp = min(ally.max_hp, ally.hp + amount)
        ally.boost = True
        return ally.hp - before
