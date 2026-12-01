"""전체 밸런스 시뮬레이션: 처음 하는 플레이어가 0-1 부터 7-7 까지 차례로 깨 나갈 때 스테이지마다 이길 확률.

플레이어 모델 (단순하게, 사람보다 조금 서툴게):
- 처음 잉크는 save_data.START_INK (검정만). 이기면 몬스터 드롭(stages.DROP_RATE) + 첫 클리어 보너스를 받는다.
- 잉크는 놓을 때 예약될 뿐 줄지 않으므로(save_data.ink_left), 가진 잉크 안에서 파티를 짠다.
  유닛 하나에 칠하는 양 = 틀이 받는 최대 잉크(CAP, 보통 체형) x fill (플레이어 유형: 꼼꼼 1.0 / 보통 0.5 / 대충 0.25),
  그중 80% 를 검정에. 검정이 되는 만큼 유닛 수를 늘린다 (1~6). 역할은 PARTY 순서, 체형은 보통.
  색 잉크는 그 스테이지 적 체력이 가장 많은 원소를 이기는 원소 색을 골라 공격 유닛들에 고루 칠한다
  (그 색이 모자라면 가진 색 중 가장 많은 것). 칠한 비율만큼 counts 도 잡는다.
- 매 전투 체력 가득으로 시작 (치료해 두었다고 친다). 지원 치료 잉크는 예약 안 된 잉크만.
- 검정의 RESERVE 만큼은 칠하지 않고 남겨 지원 치료에 쓴다. 유닛은 적어도 둘.
- 아군 AI (예고를 보고 버티는 정도의 사람): 적이 범위 큰 기술을 모았으면(예고) 서포터 빼고 모두 수비.
  그 밖엔 탱커 도발(적이 둘 넘으면 한 턴 걸러)·공격, 근딜은 닿으면 치고(체력 절반 아래면 흡혈) 못 닿으면 닿는 칸으로, 원딜은 조준 사격을 모아 쏘거나
  셋 넘게 닿으면 흩뿌리기, 서포터는 다친 아군 치료(60% 아래) 아니면 근딜·원딜에 힘 보태기.
  대상은 상성 좋은 적 → 체력 적은 적.
- 50% 넘게 이기지 못하면 지금까지 깬 스테이지 중 잉크를 가장 많이 주는 곳을 다시 돌아(파밍) 잉크를 모은다.
  다시 돈 판 수를 '파밍' 으로 적는다.

실행:  python tools/balance_sim.py [판 수(기본 200)]
"""
import os
import random
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)
import battle  # noqa: E402
import save_data  # noqa: E402
import stages  # noqa: E402
import stats  # noqa: E402

PARTY = (('tank', 1), ('melee', 0), ('ranged', 4), ('support', 3), ('melee', 2), ('ranged', 5))
CAP = {'tank': 1211, 'melee': 1060, 'ranged': 1156, 'support': 1099}   # 보통 체형 틀이 받는 최대 잉크 (칠할 자리 / PIXELS_PER_INK)
PLAYERS = {'꼼꼼': 1.0, '보통': 0.5, '대충': 0.25}
MAX_ROUNDS = 40
WIN_GOAL = 0.5
RESERVE = 0.1             # 검정 중 칠하지 않고 남기는 몫 (치료용)
COUNTER = {d: [a for a, beats in stats.BEATS.items() if d in beats and a != 'light'] for d in stats.ELEMENT_OF.values()}
COLOR_OF = {e: c for c, e in stats.ELEMENT_OF.items()}


def build_party(ink, enemies, fill):
    black = int(ink.get('black', 0) * (1 - RESERVE))
    target = 0.8 * fill * sum(CAP.values()) / len(CAP)
    n = max(2, min(6, int(black // target)))
    roles = PARTY[:n]
    # 적 원소별 체력 → 가장 많은 원소를 이기는 색
    by_el = {}
    for e in enemies:
        by_el[e['element']] = by_el.get(e['element'], 0) + e['hp']
    color = None
    for el in sorted(by_el, key=by_el.get, reverse=True):
        for a in COUNTER.get(el, []):
            if ink.get(COLOR_OF[a], 0) >= 40:
                color = COLOR_OF[a]
                break
        if color:
            break
    if color is None:
        colored = {c: n for c, n in ink.items() if c != 'black' and n >= 40}
        color = max(colored, key=colored.get) if colored else None
    attackers = [i for i, (r, _) in enumerate(roles) if r != 'support']
    units = []
    for i, (role, slot) in enumerate(roles):
        budget = CAP[role] * fill
        b = int(min(budget * 0.8, black // n))
        used = {'black': b}
        if color and i in attackers:
            used[color] = int(min(budget - b, ink[color] // len(attackers)))
        counts = {c: v * 50 for c, v in used.items()}
        unit = {'frame': role, 'body': 'medium', 'ink': used, 'counts': counts}
        units.append((slot, unit))
    spent = {}
    for _, u in units:
        for c, v in u['ink'].items():
            spent[c] = spent.get(c, 0) + v
    left = {c: ink.get(c, 0) - spent.get(c, 0) for c in ink}
    return units, left, color


def score(b, f, t, skill='basic'):
    mul = stats.element_mul(f.info(), t.info())
    return (mul, -t.hp)


def best_target(b, f, skill='basic'):
    tg = b.targets(f, skill)
    return max(tg, key=lambda t: score(b, f, t, skill)) if tg else None


def danger(b):
    """적이 지난 턴 모은 범위 큰 기술을 이번 턴에 쓴다 (예고가 떠 있다)."""
    return any(e.charging and battle.SKILLS[e.charging].get('area') for e in b.alive('enemy'))


def plan_ally(b, f):
    if b.held(f):
        return
    if danger(b) and f.role != 'support' and f.charging != 'aim':
        b.plan(f, 'defend')
        return
    if f.role == 'tank':
        many = len(b.alive('enemy')) >= 2 and len(b.alive('ally')) >= 2
        if many and b.round % 2 == 1 and b.plan(f, 'skill', None, 'taunt'):
            return
        t = best_target(b, f)
        if t and b.plan(f, 'attack', t):
            return
        b.plan(f, 'defend')
        return
    if f.role == 'support':
        mates = [x for x in b.alive('ally') if x is not f]
        hurt = sorted((x for x in mates if x.hp < x.max_hp * 0.6), key=lambda x: x.hp / x.max_hp)
        for x in hurt:
            if b.plan(f, 'support', x):
                return
        hitters = sorted((x for x in mates if x.role in ('melee', 'ranged')), key=lambda x: -x.atk)
        for x in hitters:
            if b.plan(f, 'support', x):
                return
        t = best_target(b, f)
        if t and b.plan(f, 'attack', t):
            return
        b.plan(f, 'defend')
        return
    t = best_target(b, f)
    if f.role == 'ranged':
        if f.charging == 'aim' and t and b.plan(f, 'skill', t, 'aim'):
            return
        if len(b.targets(f, 'scatter')) >= 3 and b.plan(f, 'skill', None, 'scatter'):
            return
        if t and t.hp > f.atk * 3 and b.plan(f, 'skill', None, 'aim'):
            return
    if f.role == 'melee' and t and f.hp < f.max_hp * 0.5 and b.plan(f, 'skill', t, 'drain'):
        return
    if t and b.plan(f, 'attack', t):
        return
    if f.role in ('melee', 'tank'):   # 못 닿으면 닿는 칸으로 (없으면 앞줄로)
        def reach_from(s):
            old, f.slot = f.slot, s
            n = len(b.targets(f))
            f.slot = old
            return n
        spots = sorted(b.move_slots(f), key=lambda s: (-reach_from(s), s not in battle.FRONT))
        if spots and (reach_from(spots[0]) or spots[0] in battle.FRONT) and b.plan(f, 'move', spots[0]):
            return
    b.plan(f, 'defend')


def fight(units, left, sid, rng):
    allies = [battle.Fighter('ally', slot, stats.unit_stats(u), u) for slot, u in units]
    enemies = [battle.Fighter('enemy', e['slot'], e, e) for e in stages.enemies(sid)]
    b = battle.Battle(allies, enemies, rng=rng, ink=left)
    for _ in range(MAX_ROUNDS):
        b.hold_bound()
        for f in b.alive('ally'):
            if f not in b.plans:
                plan_ally(b, f)
        for a in b.queue():
            a, _ = b.prepare(a)
            if a:
                b.execute(a)
            r = b.result()
            if r:
                return r, b.round
        b.end_round()
        r = b.result()
        if r:
            return r, b.round
    return 'timeout', b.round


def win_rate(ink, sid, n, seed, fill):
    units, left, color = build_party(ink, stages.enemies(sid), fill)
    rng = random.Random(seed)
    wins = rounds = 0
    for _ in range(n):
        r, k = fight(units, left, sid, rng)
        wins += r == 'win'
        rounds += k
    power = sum(stats.unit_stats(u)['power'] for _, u in units)
    return wins / n, rounds / n, power, len(units), color


def add(ink, drop):
    for c, v in drop.items():
        ink[c] = ink.get(c, 0) + v


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    for name, fill in PLAYERS.items():
        print(f'== 플레이어: {name} (유닛마다 틀의 {fill:.0%}) ==')
        run(n, fill)


def run(n, fill):
    ink = {'black': save_data.START_INK}
    cleared = []
    rows = []
    total_farm = 0
    for w in stages.worlds():
        for sid in stages.stage_ids(w['id']):
            st = stages.stage(sid)
            farm = 0
            rate, rnd, power, size, color = win_rate(ink, sid, n, sum(map(ord, sid)), fill)
            first = rate
            while rate < WIN_GOAL and cleared and farm < 200:
                spot = max(cleared, key=lambda s: sum(stages.drops(s).values()))
                add(ink, stages.drops(spot))
                farm += 1
                if farm % 3 == 0:
                    rate, rnd, power, size, color = win_rate(ink, sid, n // 2, farm, fill)
            if rate < WIN_GOAL:
                rate, rnd, power, size, color = win_rate(ink, sid, n, 7, fill)
            enemy_power = sum(e['power'] for e in stages.enemies(sid))
            tag = ('최종' if st.get('final') else '중간') if st.get('boss') else ''
            rows.append((sid, tag, first, rate, farm, size, power, enemy_power, rnd, color, ink.get('black', 0)))
            total_farm += farm
            add(ink, stages.drops(sid))
            add(ink, stages.first_clear_bonus(sid))
            cleared.append(sid)
    print(f'{"stage":6}{"보스":4}{"첫판":>6}{"파밍후":>7}{"파밍":>5}{"유닛":>5}{"아군력":>7}{"적력":>7}{"턴":>5}  색       검정')
    for sid, tag, first, rate, farm, size, power, ep, rnd, color, black in rows:
        print(f'{sid:6}{tag:4}{first:6.0%}{rate:7.0%}{farm:5}{size:5}{power:7}{ep:7}{rnd:5.1f}  {str(color):8}{black}')
    print('파밍 합계', total_farm, '| 끝 잉크', {c: v for c, v in ink.items() if v})


if __name__ == '__main__':
    main()
