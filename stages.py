"""월드·스테이지·몬스터 데이터 (data/stages.json, data/monsters.json — PRD 9.2 #11). pico2d 와 무관한 순수 로직.

- 월드 0 ~ 7, 월드마다 스테이지 'w-1' ~ 'w-7' (아직 데이터가 없는 월드는 '준비 중')
- 스테이지 열림: 월드의 첫 스테이지는 그 월드가 열리면, 다음 스테이지는 앞 스테이지를 깨면. 월드 w 는 월드 w-1 의 마지막 스테이지를 깨면
  (세이브에 unlock_all 이 켜져 있으면 다 열린다)
- 잉크 드롭: monsters.json drop x DROP_RATE
- 난이도: 에피 2 부터 적 체력·공격에 hard(에피) 를 곱한다
- enemies(sid): 스테이지 적들 (몬스터 능력치 x 스테이지 level, 자리 0~5 — 내 유닛 자리와 같은 배치)
- add_ink(data, drop): 몬스터를 쓰러뜨릴 때마다 떨어뜨린 잉크를 바로 더한다
- clear(data, sid): 깬 스테이지를 적는다. 처음 깼으면 첫 클리어 보너스 잉크를 더 준다
- 부위 보스: 부위마다 monsters.json 의 몬스터 하나 (battle.py 부위 보스, image/boss — tools/gen_boss.py)
"""
import json
import os

import stats

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
STAGES_PER_WORLD = 7
FIRST_CLEAR_BONUS = 0.5                    # 첫 클리어 보너스: 스테이지 전체 드롭의 이만큼 더
DROP_RATE = 0.5                            # 몬스터가 떨어뜨리는 잉크 배율 (monsters.json drop x 이만큼)
HARD_FROM, HARD_STEP = 2, 0.2              # 에피 2 부터 적 체력·공격 x (1 + HARD_STEP x (에피 - 1)): 2 는 1.2, 7 은 2.2
_data = {}


def _load(name):
    if name not in _data:
        with open(os.path.join(DIR, name + '.json'), encoding='utf-8') as f:
            _data[name] = json.load(f)
    return _data[name]


def worlds():
    return _load('stages')['worlds']


def stage_ids(world):
    return [f'{world}-{i}' for i in range(1, STAGES_PER_WORLD + 1)]


def stage(sid):
    """스테이지 데이터 (없으면 None — 아직 준비 중)."""
    return _load('stages')['stages'].get(sid)


def monster(mid):
    return _load('monsters')[mid]


def enemies(sid):
    """[{'mid', 'name', 'image', 'scale', 'slot', 'hp', 'atk', 'speed', 'reach', 'element', 'strength', 'drop', 'power',
    'attack', 'pattern', 'passive', 'boss', 'boss_name', 'core', 'guard', 'part', 'stack', 'dist'}].
    at: 칸 자리 대신 정한 화면 자리, behind: 보스 뒤에 그린다 (7-7 남자).
    부위 보스의 부위는 boss(보스 이름)·core(핵)·guard(핵을 감싼 팔)·stack(탑 칸, 아래부터)·dist(거리, 0 이면 근거리로 닿는다)·part(그림 겹치기: pivot·point·hit·z·center, PIL 좌표)가 있다."""
    st = stage(sid)
    if not st:
        return []
    level = st.get('level', 1.0) * hard(int(sid.split('-')[0]))
    out = []
    for mid, slot in st['enemies']:
        m = monster(mid)
        hp, atk = round(m['hp'] * level), round(m['atk'] * level, 1)
        out.append({'mid': mid, 'name': m['name'], 'image': tuple(m['image']), 'scale': m.get('scale', 1.0),
                    'slot': slot, 'hp': hp, 'atk': atk, 'buff': round(m.get('buff', 0) * level, 1), 'speed': m.get('speed', 5),
                    'reach': m.get('reach', 'near'), 'element': m.get('element'), 'strength': 0.5,
                    'drop': {c: max(1, round(n * DROP_RATE)) for c, n in m.get('drop', {}).items()}, 'power': stats.power(hp, atk), 'role': m.get('role', 'monster'),
                    'attack': m.get('attack', 'basic'), 'pattern': m.get('pattern'), 'passive': m.get('passive', False),
                    'boss': m.get('boss'), 'core': m.get('core', False), 'guard': m.get('guard', False),
                    'part': m.get('part'), 'stack': m.get('stack'), 'dist': m.get('dist'), 'boss_name': m.get('boss_name'),
                    'at': tuple(m['at']) if m.get('at') else None, 'behind': m.get('behind', False)})
    return out


def hard(world):
    """에피 난이도 배율 (적 체력·공격에 곱한다). 에피 0·1 은 1."""
    return 1 + HARD_STEP * (world - 1) if world >= HARD_FROM else 1.0


def cleared(data):
    return data.setdefault('cleared', [])


def is_cleared(data, sid):
    return sid in cleared(data)


def current_world(data):
    """지금 에피: 마지막 스테이지를 아직 못 깬 첫 에피 (다 깼으면 마지막 에피). 준비 화면 배경을 고른다."""
    ws = [w['id'] for w in worlds()]
    return next((w for w in ws if not is_cleared(data, f'{w}-{STAGES_PER_WORLD}')), ws[-1])


def world_unlocked(data, world):
    return world == 0 or data.get('unlock_all') or is_cleared(data, f'{world - 1}-{STAGES_PER_WORLD}')


def unlocked(data, sid):
    world, n = (int(x) for x in sid.split('-'))
    if not world_unlocked(data, world) or stage(sid) is None:
        return False
    return n == 1 or bool(data.get('unlock_all')) or is_cleared(data, f'{world}-{n - 1}')


def drops(sid):
    """스테이지 적들을 다 쓰러뜨리면 받는 잉크 합."""
    total = {}
    for e in enemies(sid):
        for c, n in e['drop'].items():
            total[c] = total.get(c, 0) + n
    return total


def add_ink(data, drop):
    """잉크를 더한다 (몬스터를 쓰러뜨린 그 순간). 더한 잉크를 돌려준다."""
    for c, n in drop.items():
        data['ink'][c] = data['ink'].get(c, 0) + n
    return dict(drop)


def first_clear_bonus(sid):
    """처음 깨면 더 받는 잉크 (스테이지 전체 드롭 x FIRST_CLEAR_BONUS)."""
    return {c: round(n * FIRST_CLEAR_BONUS) for c, n in drops(sid).items() if round(n * FIRST_CLEAR_BONUS) > 0}


def clear(data, sid):
    """깬 스테이지를 적는다. 처음 깼으면 보너스 잉크를 더하고 돌려준다 (다시 깨면 {})."""
    if sid in cleared(data):
        return {}
    cleared(data).append(sid)
    return add_ink(data, first_clear_bonus(sid))
