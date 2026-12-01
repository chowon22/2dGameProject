"""그린 유닛·몬스터의 능력치와 원소 (PRD 4.2, 5장). pico2d 와 무관한 순수 로직 (tests/test_battle.py).

- 검정 잉크 1 = 능력치 1%: 체력·공격력·버프량 = 역할의 100% 능력치 x (검정 잉크 / 100).
  검정 1 이면 1%, 100 이면 100%(STANDARD 그대로), 200 이면 200%. 역할마다 100% 능력치가 다르다
  (탱커는 체력, 근딜·원딜은 공격력, 서포터는 버프량이 높다)
- 색을 칠하면 원소가 생긴다: 가장 많이 칠한 색 (빨강 불, 초록 풀, 파랑 물, 노랑 번개, 청록 얼음, 자홍 독, 하양 빛).
  그 색 잉크 1 = 상성 세기 1%, 100 이면 100%, 200 이면 200% (상한 없이 칠할수록 세다).
  100% 부터는 원소 효과도 나간다 (battle.EFFECT_STRENGTH)
- 체형: 작은 체형은 날렵하게(공격 조금 ↑, 체력 ↓), 큰 체형은 튼튼하게(체력 ↑, 공격 조금 ↓)
- 스피드: 역할마다 정해진 값 + 체형 (작은 체형 빠르게, 큰 체형 느리게). 같은 단계 행동은 빠른 유닛이 먼저
- 전투력(power) = 한눈에 비교하는 값 (체력 + 공격력·버프량 가중 합)
수치는 PRD 미정 사항이라 여기 상수로 모아 두고 나중에 맞춘다.
"""
ELEMENT_OF = {'red': 'fire', 'green': 'grass', 'blue': 'water',
              'yellow': 'lightning', 'cyan': 'ice', 'magenta': 'poison', 'white': 'light'}   # 섞은 잉크는 조합 원소 (PRD 5장)
ELEMENT_NAMES = {'fire': '불', 'grass': '풀', 'water': '물', 'lightning': '번개', 'ice': '얼음', 'poison': '독',
                 'light': '빛', None: '없음'}
BEATS = {   # 원소 → 이기는 원소들. 불 > 풀 > 물 > 불, 번개 > 얼음 > 독 > 번개, 조합 원소는 기본 원소 하나씩도 이긴다.
            # 빛은 조합 원소 셋을 다 이기고 빛을 이기는 원소는 없다 (재료가 셋이고 절반만 나오는 만큼)
    'fire': {'grass'}, 'grass': {'water'}, 'water': {'fire'},
    'lightning': {'water', 'ice'}, 'ice': {'fire', 'poison'}, 'poison': {'grass', 'lightning'},
    'light': {'lightning', 'ice', 'poison'},
}

STANDARD = {   # 역할마다 100% 능력치 (체력, 공격력, 버프량) = 검정 잉크 100 을 썼을 때
    'tank': (80, 8, 0), 'melee': (48, 18, 0), 'ranged': (40, 12, 0), 'support': (44, 6, 8),
}
BASE = STANDARD               # (예전 이름)
INK_PER_PERCENT = 1           # 검정 잉크 이만큼 = 능력치 1%
SPEED = {'tank': 3, 'melee': 5, 'ranged': 4, 'support': 6}
BODY_SPEED = {'small': 2, 'medium': 0, 'large': -2}
BODY_MUL = {'small': (0.85, 1.1), 'medium': (1.0, 1.0), 'large': (1.2, 0.92)}   # (체력, 공격력)
ELEMENT_MIN_SHARE = 0.08      # 색이 칠한 픽셀의 이만큼은 넘어야 원소가 생긴다
ELEMENT_FULL = 100            # 원소 색 잉크 이만큼 = 상성 세기 100% (검정처럼 잉크 1 = 1%, 100% 넘게도 오른다)
LOSE_MUL_MIN = 0.5            # 지는 원소를 칠 때 배율은 이 밑으로는 안 내려간다


def power(hp, atk, buff=0):
    return round(hp + atk * 5 + buff * 4)


def unit_stats(unit):
    """그린 유닛 → {'role', 'hp', 'atk', 'buff', 'speed', 'element', 'strength', 'power'}."""
    role = unit.get('frame') if unit.get('frame') in BASE else 'melee'
    counts = unit.get('counts', {})
    black = counts.get('black', 0)
    percent = unit.get('ink', {}).get('black', 0) / INK_PER_PERCENT        # 검정 잉크 1 = 1%
    hp, atk, buff = (v * percent / 100 for v in STANDARD[role])
    mh, ma = BODY_MUL.get(unit.get('body', 'medium'), (1.0, 1.0))
    hp, atk = hp * mh, atk * ma
    colors = {c: counts.get(c, 0) for c in ELEMENT_OF}
    total = black + sum(colors.values())
    best = max(colors, key=colors.get)
    element, strength = None, 0.0
    if total and colors[best] >= total * ELEMENT_MIN_SHARE:
        element = ELEMENT_OF[best]
        strength = unit.get('ink', {}).get(best, 0) / ELEMENT_FULL
    hp, atk, buff = max(1, round(hp)), round(atk, 1), round(buff, 1)   # 체력은 적어도 1
    speed = SPEED[role] + BODY_SPEED.get(unit.get('body', 'medium'), 0)
    return {'role': role, 'hp': hp, 'atk': atk, 'buff': buff, 'speed': speed, 'element': element, 'strength': strength,
            'power': power(hp, atk, buff)}


def element_mul(attacker, defender):
    """상성 배율 (세기 s, 1 = 100%): 이기는 원소면 1.25 + 0.25s (100% 1.5, 200% 1.75 …),
    지는 원소면 0.8 - 0.1s (100% 0.7, 200% 0.6 … LOSE_MUL_MIN 까지), 아니면 1. 칠할수록 크게 이기고 크게 진다."""
    a, d = attacker.get('element'), defender.get('element')
    s = attacker.get('strength', 0.5)
    if a and d in BEATS.get(a, ()):
        return 1.25 + 0.25 * s
    if d and a in BEATS.get(d, ()):
        return max(LOSE_MUL_MIN, 0.8 - 0.1 * s)
    return 1.0


HURT_MAX, HURT_MIN = 0.8, 0.15   # 다친 그림 투명도: 거의 가득 → 거의 없음 (PRD 1.4: 그림이 곧 체력)


def hurt_alpha(frac):
    """남은 체력 비율 → 그림 투명도. 가득이면 1, 한 번이라도 다치면 바로 반투명, 쓰러지면 아주 흐리게."""
    if frac >= 1:
        return 1.0
    if frac <= 0:
        return 0.12
    return HURT_MIN + (HURT_MAX - HURT_MIN) * frac


def team_power(stats_list):
    return sum(s['power'] for s in stats_list)
