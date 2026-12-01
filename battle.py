"""턴제 전투 규칙 (PRD 6장). pico2d 와 무관한 순수 로직 (tests/test_battle.py). 화면은 battle_mode.

자리: 편마다 6칸 — 0·1·2 앞줄, 3·4·5 뒷줄 (칸 % 3 = 줄: 위·가운데·아래). 칸 s 의 바로 뒤는 s + 3.

한 턴 = 고르기 → 해내기
- 고르기: 살아 있는 아군마다 이번 턴 행동을 하나씩 고른다 (plan). 순서는 자유 (select 로 아무 아군이나, 고른 아군도 다시).
  다 고르면 적도 고른다 (plan_enemies)
  · 이동: 붙은 빈칸(앞뒤·위아래·대각선 한 칸)으로
  · 수비: 이번 턴 받는 피해 x DEFEND_MUL
  · 공격: 평타로 적 하나. 사거리(RANGE: 근거리 0, 원거리 3) 안의 적만. 거리(distance) = 내 줄(앞 0, 뒤 1)
    + 상대 줄(앞 0, 뒤 1, 보스 부위는 그 부위 거리) + 옆으로 두 줄 떨어졌으면 1.
    그래서 근거리는 앞줄에서만, 적 앞줄 중 자기 줄과 바로 옆 줄(보스는 거리 0 부위)을 친다. 뒷줄 근거리는 이동해야 친다
  · 스킬: 역할마다 가진 스킬(ROLE_SKILLS) 중 하나. 적에게 쓰는 스킬은 공격처럼 공격 단계에,
    자기에게 쓰는 스킬(self)은 대상 없이 수비 단계에 해낸다 — 탱커 도발: 이번 턴 적의 공격이 모두 탱커에게,
    도발한 탱커는 받는 피해 x TAUNT_GUARD
    (도발한 탱커에게 닿지 않는 적, 예를 들어 뒷줄 탱커와 근거리 적은 원래대로 친다)
  · 지원: 서포터만, 아군 하나를 치료 + 이번 턴 공격 힘 보태기. 치료는 잉크를 쓴다 (PRD 6.4: 복원한 선만큼):
    색마다 그 아군을 그린 그 색 잉크 x 채운 체력 비율 (올림). 남은 잉크(ink)가 모자라면 고를 수 없다
  · 근딜 흡혈(스킬, 적에게): 평타의 DRAIN_POWER 피해, 실제로 깎은 체력의 DRAIN_RATE 만큼 자기 체력 회복
  · 서포터 생명 나눔(스킬, 자기에게): 지금 체력의 SHARE_COST 를 깎고, 깎은 양의 SHARE_GIVE 만큼 다른 아군 모두를 치료.
    SHARE_COOLDOWN 턴에 한 번 (cooldown 스킬은 쓴 턴부터 그만큼 지나야 다시 쓴다)
  · 원딜 흩뿌리기(스킬, 범위): 닿는 적 모두에게 평타의 SCATTER_POWER. SCATTER_COOLDOWN 턴에 한 번
  · 원딜 조준 사격(스킬, 모으기): 고른 턴은 대상 없이 힘을 모으고(수비 단계), 다음 턴 스킬로 적 하나를 골라
    평타의 AIM_POWER. 모은 뒤 다른 행동을 하거나 눈부심으로 헛치면 힘이 흩어진다
  · 서포터 씻어내기(스킬, 아군에게): CLEANSE_CHANCE 로 그 아군의 상태 이상을 모두 풀고, 풀었든 못 풀었든
    쓴 턴부터 WARD_TURNS 턴 동안 상태 이상을 받지 않는다 (피해는 그대로). CLEANSE_COOLDOWN 턴에 한 번
  · 서포터 자리 바꾸기(스킬, 아군 둘): 아무 아군 둘의 칸을 이동 단계에 맞바꾼다. 적은 칸을 노리므로
    맞바꾸면 그 칸에 들어간 아군이 대신 맞는다
  · 넘기기: 아무것도 안 함
- 해내기 (queue 순서대로 prepare → execute): 이동 → 수비·지원 → 공격. 같은 단계 안에서는 스피드가 빠른 순
  (아군·적 섞어서. 같으면 아군 먼저, 그다음 칸 순). 먼저 쓰러진 유닛은 행동하지 못한다.
- 공격은 유닛이 아니라 칸을 노린다: 고를 때 누른 유닛이 서 있던 칸(cell)에, 칠 때 서 있는 유닛이 맞는다.
  이동으로 그 칸을 떠났으면 피하고(빗나감), 다른 유닛이 그 칸으로 들어왔으면 그 유닛이 맞는다.
  적도 아군이 고른 뒤 그때 아군이 서 있는 칸을 노리므로, 이동은 공격을 피하는 수가 된다 (도발은 예외: 탱커에게)
- 적: 닿는 아군이 있으면 공격 (탱커가 있으면 탱커 쪽으로 더 자주), 없으면 수비.
  적 서포터(role 'support', 7-7 남자)는 공격 대신 가장 다친 편을 고치고(잉크 없이) 힘을 보탠다 (mend_target)
  근거리 적이 뒷줄에 있고 바로 앞 칸이 비었으면 ADVANCE 확률로 앞으로 나온다 (뒷줄에 숨어 버티지 않게)
- 적이 다 쓰러지면 승리, 아군이 다 쓰러지면 패배

부위 보스 (PRD 6.3, 7.2): 부위 하나하나가 적 칸 하나를 차지하는 Fighter (같은 boss 이름으로 묶인다)
- 부위마다 체력·원소·공격이 따로. 부위가 쓰러지면 그 부위의 공격도 사라진다
- 핵(core)은 감싼 부위(guard: 대장은 두 팔과 날개)가 하나라도 남아 있으면 칠 수 없다 (locked). 다 없애면 드러난다
- 핵이 쓰러지면 남은 부위도 함께 무너진다 (fallen)
- 보스 공격 스킬: 몬스터마다 attack 에 적힌 스킬로 친다. area 스킬은 닿는 아군 모두를 (도발에 끌리지 않는다),
  bind 스킬은 맞은 아군을 묶어 다음 턴 아무 행동도 못 하게 한다 (고르기 없이 '묶임'으로 넘어간다).
  에피 1~7 보스 스킬은 맞은 아군을 얼리거나(freeze: 확률), 독을 걸거나(poison: 턴 수), 느려지게(slow) 하기도 한다
- 탑(stack): 부위가 아래(0)부터 쌓여 있다. 아래 칸이 쓰러지면 남은 칸들이 한 칸씩 내려앉아 아래 칸들의 자리를
  차지한다 (sunk)
- 거리(dist): 부위마다 0, 1, 2… 근거리는 앞줄에서 거리 0 인 부위만 친다. 거리 0 부위가 다 없어지면
  (잠긴 핵은 셈하지 않는다) 남은 부위가 한 칸씩 다가온다 (거리 -1). 원거리는 다 닿는다.
  부위가 칠 때는 부위 자리와 상관없이 앞으로 뻗어 친다 (부위의 줄은 거리에 더하지 않는다)
  대장은 팔·핵 0, 날개 1 (팔을 다 부수면 날개가 다가온다). 탑은 아래 칸부터 0, 1, 2
- 부위는 자리를 스스로 옮기지 않는다 (뒷줄 근거리 적이 앞으로 나오는 ADVANCE 를 하지 않는다)
- 보스 패턴: 부위마다 pattern 의 스킬을 차례로 쓴다. charge 스킬은 한 턴 힘을 모으고(예고) 다음 턴에 쓴다.
  감싸인 핵은 잠자코 있다가 팔이 다 없어져 드러나면 깨어나 제 패턴대로 움직인다
- 상태 이상: 묶임(다음 턴 행동 못 함), 화상(정한 턴 동안 턴이 끝날 때마다 피해, 겹쳐 걸린다), 약화(다음 턴 주는 피해 x WEAK_MUL),
  얼림(풀릴 때까지: 제 차례마다 THAW_CHANCE 로 깨고 움직이고, 못 깨면 그 행동을 못 한다)

원소 효과 (아군이 칠 때만, PRD 5장):
- 불: 원래 피해를 주고 이어서 화상 피해(공격력 x BURN_RATE)가 한 번 더.
  defer_scorch 가 True 면(전투 화면) 화상 피해는 미뤄 두고(r['scorch_due']) 화면이 잠깐 뒤에 scorch() 로 준다
- 번개: 징징 두 번. 대상을 치고, 대상 옆 칸(neighbors)의 적 하나를 골라 CHAIN_POWER 로 한 번 더.
  옆에 아무도 없으면 두 번째 징도 대상에게
- 얼음: 맞히면 FREEZE_CHANCE 로 얼린다
- 풀: 턴이 끝날 때마다 자기 체력을 최대 체력 x GROW_RATE 만큼 채운다
- 물: 맞은 적은 다음 턴 약화(주는 피해 x WEAK_MUL) + 느려짐(같은 단계에서 맨 뒤에 움직인다)
- 독: 맞은 적은 POISON_TURNS 턴 동안 턴이 끝날 때마다 독 피해(공격력 x POISON_RATE). 다시 맞으면 겹쳐 걸린다
- 빛: 맞은 적은 다음 턴 눈부심. 그 턴에 상대를 치는 행동(공격·스킬·범위, 모아 둔 한 방도)이 BLIND_MISS 확률로 빗나간다
  (빗나가면 그 행동은 통째로 날아가고, 모으던 힘도 흩어진다)
- 화상·독으로 턴 끝에 쓰러진 탑 칸·핵도 칠 때처럼 내려앉고 무너진다 (end_fallen / end_sunk)
"""
import math
import random

import stats

SLOTS = 6
FRONT = (0, 1, 2)
POWER_UP = 1.3        # 서포터가 힘을 보탠 공격 배율
HEAL_BASE, HEAL_PER_BUFF = 2, 1.0   # 지원 치료량 = HEAL_BASE + 버프량 x HEAL_PER_BUFF (검정 100% 서포터 10)
TAUNT = 0.6           # 닿는 탱커가 있으면 적이 탱커를 노릴 확률
DEFEND_MUL = 0.5      # 수비하면 받는 피해 배율
TAUNT_GUARD = 0.5     # 도발한 탱커가 받는 피해 배율
ADVANCE = 0.5         # 뒷줄 근거리 적이 앞 칸이 비었을 때 앞으로 나올 확률
RANGE = {'near': 0, 'far': 3}   # 사거리: 거리(distance)가 이만큼까지 닿는다
STEP = {'move': 0, 'defend': 1, 'support': 1, 'charge': 1, 'attack': 2, 'skill': 2}   # 해내는 단계 (이동 → 수비·지원·자기 스킬·힘 모으기 → 공격·스킬)
KINDS = ('move', 'defend', 'attack', 'skill', 'support', 'wait')
WEAK_MUL = 0.7        # 약화: 주는 피해 배율
DRAIN_POWER = 0.5     # 흡혈: 평타의 이만큼 피해를 주고
DRAIN_RATE = 0.5      # 실제로 깎은 체력의 이만큼을 자기 체력으로
SHARE_COST = 0.5      # 생명 나눔: 지금 체력의 이만큼을 깎고
SHARE_GIVE = 0.5      # 깎은 양의 이만큼을 다른 아군 모두에게 채운다 (체력 100 → 50 깎고 모두 25)
SHARE_COOLDOWN = 3    # 쓴 턴부터 이만큼 턴이 지나야 다시 (3턴에 한 번)
SCATTER_POWER = 0.5   # 원딜 흩뿌리기: 닿는 적 모두에게 평타의 이만큼
SCATTER_COOLDOWN = 2  # 흩뿌리기: 2턴에 한 번
AIM_POWER = 2.5       # 원딜 조준 사격: 한 턴 모으고 다음 턴 평타의 이만큼
CLEANSE_CHANCE = 0.6  # 서포터 씻어내기: 이 확률로 걸린 상태 이상을 모두 푼다
WARD_TURNS = 2        # 씻어내기: (풀었든 못 풀었든) 쓴 턴부터 이만큼 턴 동안 상태 이상을 받지 않는다
CLEANSE_COOLDOWN = 3  # 씻어내기: 3턴에 한 번
BURN_RATE = 0.35      # 화상: 턴이 끝날 때마다 (건 상대 공격력 x 이만큼) 피해. 불 원소 공격의 바로 잇는 화상 피해도
CHAIN_POWER = 0.5     # 번개: 두 번째 징의 피해 배율 (첫 번째는 원래대로)
FREEZE_CHANCE = 0.4   # 얼음: 맞히면 얼릴 확률
THAW_CHANCE = 0.5     # 얼림: 제 차례에 얼음을 깨고 움직일 확률
EFFECT_STRENGTH = 1.0  # 원소 효과는 원소 세기가 이만큼(100%)은 돼야 나간다 (상성 배율은 세기와 상관없이)
GROW_RATE = 0.08      # 풀: 턴이 끝날 때마다 최대 체력의 이만큼 회복
POISON_TURNS = 3      # 독: 이만큼 턴 동안
POISON_RATE = 0.25    # 독: 턴이 끝날 때마다 (건 아군 공격력 x 이만큼) 피해
BLIND_MISS = 0.5      # 빛: 눈부신 턴에 상대를 치는 행동이 빗나갈 확률
LIGHT_POWER = 1.5     # 빛: 공격 피해 배율

# 'basic' 은 공격(평타), 나머지는 스킬 행동에서 고른다. reach None = 쓰는 유닛의 사거리 ('near' 앞줄만 / 'far' 모든 칸)
# self True = 자기에게 쓰는 스킬 (대상 없음, 수비 단계)
# 보스 부위 스킬 (몬스터 pattern 을 차례로 돈다):
#   area: 'all' 닿는 상대 모두 / 'front' 상대 앞줄 모두 (도발에 끌리지 않는다)
#   charge: 한 턴 힘을 모으고(예고) 다음 턴에 쓴다. 그 사이 수비로 버틸 수 있다
#   bind: 다음 턴 행동 못 함 / burn: (턴 수) 턴이 끝날 때마다 화상 피해 / weak: 다음 턴 주는 피해 x WEAK_MUL
SKILLS = {
    'basic': {'name': '평타', 'power': 1.0, 'reach': None},
    'taunt': {'name': '도발', 'self': True},
    'drain': {'name': '흡혈', 'power': DRAIN_POWER, 'reach': None, 'drain': DRAIN_RATE},
    'share': {'name': '생명 나눔', 'self': True, 'cooldown': SHARE_COOLDOWN},
    'scatter': {'name': '흩뿌리기', 'power': SCATTER_POWER, 'reach': None, 'area': 'all', 'cooldown': SCATTER_COOLDOWN},
    'aim': {'name': '조준 사격', 'power': AIM_POWER, 'reach': None, 'charge': True},
    # ally True = 아군에게 쓰는 스킬 (대상이 아군). pair True = 아군 둘을 고른다
    'cleanse': {'name': '씻어내기', 'ally': True, 'cooldown': CLEANSE_COOLDOWN},
    'swap': {'name': '자리 바꾸기', 'ally': True, 'pair': True},
    'flame': {'name': '불꽃 휘두르기', 'power': 1.0, 'reach': None, 'burn': 2},
    'flame_wave': {'name': '불길 휩쓸기', 'power': 0.7, 'reach': None, 'area': 'front', 'burn': 1},
    'vine': {'name': '덩굴 묶기', 'power': 0.8, 'reach': None, 'bind': True},
    'thorn': {'name': '가시 덩굴', 'power': 1.1, 'reach': None, 'weak': True},
    'splash': {'name': '물방울 뿌리기', 'power': 0.5, 'reach': 'far', 'area': 'all'},
    'drip': {'name': '물방울 떨구기', 'power': 1.0, 'reach': 'far', 'weak': True},
    'tackle': {'name': '쿵 박치기', 'power': 1.0, 'reach': None},
    'stomp': {'name': '쿵쿵 밟기', 'power': 0.9, 'reach': None, 'area': 'front', 'charge': True},
    'burst': {'name': '세 색 폭발', 'power': 1.4, 'reach': 'far', 'area': 'all', 'charge': True},
    # 에피 1~7 보스 스킬. freeze: 맞히면 얼릴 확률 / poison: (턴 수) 턴이 끝날 때마다 독 피해 / slow: 다음 턴 느려짐
    # 에피 1 불타던 언덕
    'bite': {'name': '물어뜯기', 'power': 1.2, 'reach': None},
    'lava': {'name': '용암 뱉기', 'power': 0.9, 'reach': 'far', 'burn': 2},
    'eruption': {'name': '화산 분화', 'power': 1.0, 'reach': 'far', 'area': 'all', 'charge': True, 'burn': 1},
    'shell_spin': {'name': '껍질 회전', 'power': 1.0, 'reach': None, 'area': 'front', 'charge': True},
    'peck': {'name': '쪼기', 'power': 1.1, 'reach': None},
    'dive': {'name': '급강하', 'power': 1.8, 'reach': None, 'charge': True},
    'feather': {'name': '불깃 쏘기', 'power': 0.9, 'reach': 'far', 'burn': 1},
    'spark': {'name': '찌릿 번개', 'power': 1.0, 'reach': 'far', 'slow': True},
    'thunder': {'name': '천둥 내리치기', 'power': 1.1, 'reach': 'far', 'area': 'all', 'charge': True},
    'phoenix': {'name': '잿불 폭발', 'power': 1.3, 'reach': 'far', 'area': 'all', 'charge': True, 'burn': 2},
    # 에피 2 덩굴 늪
    'tail_whip': {'name': '꼬리 후려치기', 'power': 0.8, 'reach': None, 'area': 'front'},
    'squeeze': {'name': '휘감아 조이기', 'power': 0.9, 'reach': None, 'bind': True},
    'venom': {'name': '독 이빨', 'power': 1.0, 'reach': None, 'poison': 3},
    'leaf_blade': {'name': '잎날 베기', 'power': 0.8, 'reach': None, 'area': 'front', 'weak': True},
    'spore': {'name': '독 꽃가루', 'power': 0.5, 'reach': 'far', 'area': 'all', 'poison': 2},
    'devour': {'name': '통째로 삼키기', 'power': 1.6, 'reach': None, 'charge': True, 'drain': 0.5},
    # 에피 3 얼어붙은 호수
    'pinch': {'name': '집게 집기', 'power': 1.3, 'reach': None},
    'frost_pinch': {'name': '서리 집게', 'power': 1.0, 'reach': None, 'freeze': 0.5},
    'bubble': {'name': '거품 방울', 'power': 0.5, 'reach': 'far', 'area': 'all', 'slow': True},
    'sting': {'name': '얼음 침', 'power': 1.0, 'reach': None, 'freeze': 0.4},
    'wave': {'name': '물결 휩쓸기', 'power': 0.8, 'reach': None, 'area': 'front', 'slow': True},
    'blizzard': {'name': '눈보라', 'power': 1.1, 'reach': 'far', 'area': 'all', 'charge': True, 'freeze': 0.3},
    # 에피 4 바람 골짜기
    'gust': {'name': '돌풍', 'power': 0.7, 'reach': None, 'area': 'front', 'weak': True},
    'gale': {'name': '대폭풍', 'power': 1.3, 'reach': 'far', 'area': 'all', 'charge': True, 'weak': True},
    'smash': {'name': '내려찍기', 'power': 1.3, 'reach': None},
    'quake': {'name': '땅 울림', 'power': 1.1, 'reach': None, 'area': 'front', 'charge': True},
    # 에피 5 모래 들판
    'sand_sweep': {'name': '모래 휩쓸기', 'power': 0.8, 'reach': None, 'area': 'front', 'weak': True},
    'sand_storm': {'name': '모래 폭풍', 'power': 1.1, 'reach': 'far', 'area': 'all', 'charge': True, 'weak': True},
    'sand_slam': {'name': '모래 내려찍기', 'power': 1.2, 'reach': None},
    'time_slow': {'name': '시간 늦추기', 'power': 0.4, 'reach': 'far', 'area': 'all', 'slow': True},
    # 에피 6 구름 다리
    'drum': {'name': '천둥 북', 'power': 0.8, 'reach': None, 'area': 'front'},
    'hail': {'name': '우박', 'power': 1.1, 'reach': 'far', 'area': 'all', 'charge': True, 'freeze': 0.25},
    'fin_slap': {'name': '지느러미 치기', 'power': 1.2, 'reach': None},
    'geyser': {'name': '얼음 물기둥', 'power': 1.0, 'reach': 'far', 'freeze': 0.4},
    'tidal': {'name': '해일', 'power': 1.3, 'reach': 'far', 'area': 'all', 'charge': True, 'weak': True, 'slow': True},
    # 에피 7 남자의 작업실
    'stab': {'name': '콕 찌르기', 'power': 1.3, 'reach': None},
    'scribble': {'name': '낙서 난사', 'power': 0.9, 'reach': 'far', 'area': 'all', 'charge': True},
    'erase': {'name': '지우기', 'power': 1.0, 'reach': None, 'weak': True},
    'ruler': {'name': '자로 쓸기', 'power': 0.8, 'reach': None, 'area': 'front'},
    'paint_sweep': {'name': '물감 휩쓸기', 'power': 0.8, 'reach': None, 'area': 'front', 'burn': 1},
    'paint_rain': {'name': '물감 비', 'power': 0.5, 'reach': 'far', 'area': 'all', 'poison': 2},
    'ink_flood': {'name': '검정 잉크 범람', 'power': 1.5, 'reach': 'far', 'area': 'all', 'charge': True, 'weak': True},
}
STATUS_NAMES = {'bind': '묶임', 'burn': '화상', 'weak': '약화', 'freeze': '얼림', 'slow': '느려짐', 'poison': '독',
                'blind': '눈부심'}
ROLE_SKILLS = {'tank': ['taunt'], 'melee': ['drain'], 'support': ['share', 'cleanse', 'swap'],
               'ranged': ['scatter', 'aim']}   # 역할마다 쓸 수 있는 스킬 (평타는 빼고)


def neighbors(slot):
    """붙은 칸: 같은 줄 앞뒤, 같은 열 위아래, 대각선 (앞뒤 줄의 위아래)."""
    row, lane = divmod(slot, 3)
    out = [(1 - row) * 3 + lane]
    for d in (-1, 1):
        if 0 <= lane + d < 3:
            out.append(row * 3 + lane + d)
            out.append((1 - row) * 3 + lane + d)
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
        self.attack_skill = st.get('attack', 'basic')   # 적: 공격할 때 쓰는 스킬
        self.pattern = list(st.get('pattern') or [self.attack_skill])   # 적: 차례로 쓰는 스킬
        self.pi = 0                                    # 패턴에서 다음에 쓸 차례
        self.charging = None                           # 힘을 모으는 중인 스킬 (다음 턴에 쓴다)
        self.passive = st.get('passive', False)        # 적: 아무것도 하지 않는다
        self.burn = []                                 # 화상: [[남은 턴, 피해], ...]
        self.weak = 0                                  # 이 턴까지 약화 (주는 피해 x WEAK_MUL)
        self.slow = 0                                  # 이 턴에 느려짐 (같은 단계에서 맨 뒤에)
        self.poison = []                               # 독: [[남은 턴, 피해], ...]
        self.blind = 0                                 # 이 턴에 눈부심 (상대를 치는 행동이 BLIND_MISS 로 빗나간다)
        self.boss = st.get('boss')                     # 부위 보스 이름 (같은 보스의 부위끼리 같다)
        self.core = st.get('core', False)
        self.guard = st.get('guard', False)            # 핵을 감싸는 부위 (팔)
        self.guards = []                               # 핵: 감싸는 부위들 (Battle 이 채운다)
        self.stack = st.get('stack')                   # 탑: 아래부터 몇 번째 칸 (0 = 맨 아래)
        self.bound = 0                                 # 이 턴까지 묶여서 아무 행동도 못 한다
        self.frozen = False                            # 얼림: 깰 때까지 (제 차례마다 THAW_CHANCE)
        self.ready = {}                                # cooldown 스킬 → 다시 쓸 수 있는 턴
        self.ward = 0                                  # 이 턴까지 상태 이상을 받지 않는다 (씻어내기)
        self.dist = st.get('dist')                     # 부위 보스: 처음 거리 (0 이면 근거리로 닿는다)
        if self.dist is None and self.boss:
            self.dist = 0 if slot in FRONT else 1

    @property
    def locked(self):
        """핵을 감싼 부위가 아직 남아 있다 (칠 수 없다)."""
        return any(g.alive for g in self.guards)

    @property
    def alive(self):
        return self.hp > 0

    def info(self):
        return {'element': self.element, 'strength': self.strength}

    def statuses(self, rnd):
        """지금 걸린 상태 이상 이름들 (rnd: 지금 턴)."""
        out = []
        if self.bound >= rnd:
            out.append('bind')
        if self.burn:
            out.append('burn')
        if self.weak >= rnd:
            out.append('weak')
        if self.frozen:
            out.append('freeze')
        if self.slow >= rnd:
            out.append('slow')
        if self.poison:
            out.append('poison')
        if self.blind >= rnd:
            out.append('blind')
        return out


def _element_mul(a, d):
    return stats.element_mul(a.info(), d.info())


class Battle:
    def __init__(self, allies, enemies, rng=None, ink=None):
        self.allies = sorted(allies, key=lambda f: f.slot)
        self.enemies = sorted(enemies, key=lambda f: f.slot)
        self.rng = rng or random.Random()
        self.round = 1
        self.phase = 'plan'                   # 'plan' 고르기 / 'run' 해내기
        self.plans = {}                       # Fighter → 행동 {'actor', 'kind', 'target', 'skill'}
        self.taunters = {}                    # 편 → 이번 턴 도발한 유닛
        self.planned = []                     # 고른 순서 (되돌리기용)
        self.focus = None                     # 눌러서 고른, 지금 행동을 정하는 아군
        self.end_burns = []                   # 지난 턴 끝에 화상으로 입은 피해 [(유닛, 피해)]
        self.end_poisons, self.end_grows = [], []   # 지난 턴 끝 독 피해 / 풀 회복 [(유닛, 양)]
        self.end_fallen, self.end_sunk = [], []     # 지난 턴 끝 피해로 무너진 부위 / 내려앉은 탑 칸
        self.ink = dict(ink) if ink is not None else None   # 지원 치료에 쓸 수 있는 잉크 {색: 양} (None 이면 공짜)
        self.defer_scorch = False             # 불 원소 화상 피해를 미뤄 두고 scorch() 로 따로 줄지 (전투 화면)
        for c in self.enemies + self.allies:
            if c.core:
                c.guards = [g for g in self.side(c.side) if g.guard and g.boss == c.boss]

    def tower(self, f):
        """f 와 같은 탑의 칸들 (아래부터)."""
        return sorted((p for p in self.side(f.side) if p.boss == f.boss and p.stack is not None), key=lambda p: p.stack)

    def sink(self, f):
        """탑 칸 f 가 쓰러졌다: 남은 칸들이 아래부터 차곡차곡 내려앉는다. 내려앉은 칸들을 돌려준다."""
        pieces = self.tower(f)
        slots = [p.home for p in pieces]          # 처음 자리 = 아래부터 칸 자리
        moved = []
        for p, s in zip([p for p in pieces if p.alive], slots):
            if p.slot != s:
                p.slot = s
                moved.append(p)
        return moved

    def level(self, f):
        """탑 칸 f 가 지금 아래부터 몇 번째에 있는지 (내려앉은 뒤)."""
        return [p for p in self.tower(f) if p.alive].index(f) if f.alive else f.stack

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

    def distance(self, f, target):
        """f 에서 target 까지 거리: 내 줄(앞 0, 뒤 1) + 상대 줄(앞 0, 뒤 1, 보스 부위는 그 거리) + 두 줄 옆이면 1.
        보스 부위가 칠 때는 자기 줄을 더하지 않는다 (몸에서 앞으로 뻗어 친다)."""
        mine = 0 if f.boss else int(f.slot not in FRONT)
        if target.boss:
            return mine + self.boss_dist(target)
        side = max(0, abs(target.slot % 3 - f.slot % 3) - 1)
        return mine + int(target.slot not in FRONT) + side

    def shortfall(self, f, target, skill='basic'):
        """사거리가 모자란 만큼 (닿으면 0)."""
        return max(0, self.distance(f, target) - RANGE[self.skill_reach(f, skill)])

    def can_hit(self, f, target, skill='basic'):
        if not target or not target.alive or target.side == f.side or target.locked:
            return False
        return self.shortfall(f, target, skill) == 0

    def boss_dist(self, x):
        """부위 x 의 지금 거리: 처음 거리에서, 더 가까운 부위가 다 없어진 만큼 다가온다.
        (거리 0 부위가 다 없어지면 1 이상이 -1, 또 다 없어지면 또 -1 … 을 한 번에: 남은 칠 수 있는 부위 중 가장 가까운 거리를 뺀다)"""
        near = [p.dist for p in self.side(x.side) if p.boss == x.boss and p.alive and not p.locked]
        return max(0, x.dist - min(near, default=x.dist))

    def near(self, x):
        """근거리로 닿는 자리에 있다: 보스 부위는 거리 0, 그 밖은 앞줄."""
        return self.boss_dist(x) == 0 if x.boss else x.slot in FRONT

    def targets(self, f, skill='basic'):
        return [t for t in self.alive(self.foe_side(f)) if self.can_hit(f, t, skill)]

    def self_skill(self, skill):
        return SKILLS[skill].get('self', False)

    def ally_skill(self, skill):
        return SKILLS[skill].get('ally', False)

    def usable(self, f, skill):
        """스킬을 지금 쓸 수 있는지 (자기 스킬은 언제나, 공격 스킬은 닿는 적이 있으면)."""
        if self.cooldown(f, skill):
            return False
        if skill == 'share':   # 깎을 체력이 있어야
            return self.share_cost(f) > 0
        if self.ally_skill(skill):   # 자리 바꾸기는 아군이 둘은 있어야
            return len(self.alive(f.side)) >= (2 if SKILLS[skill].get('pair') else 1)
        return self.self_skill(skill) or bool(self.targets(f, skill))

    def charge_start(self, f, skill):
        """모으는 스킬을 이제 막 고른다 (아직 모으지 않았다): 이번 턴은 대상 없이 힘을 모은다."""
        return bool(SKILLS[skill].get('charge')) and f.charging != skill

    def cooldown(self, f, skill):
        """그 스킬을 다시 쓸 수 있을 때까지 남은 턴 (0 이면 지금 쓸 수 있다)."""
        return max(0, f.ready.get(skill, 0) - self.round)

    def share_cost(self, f):
        return int(f.hp * SHARE_COST)

    def taunting(self, f):
        return self.taunters.get(f.side) is f and f.alive

    def move_slots(self, f):
        if f.bound >= self.round:   # 덩굴에 묶였다
            return []
        return [s for s in neighbors(f.slot) if self.at(f.side, s) is None]

    def area(self, skill):
        return SKILLS[skill].get('area', False)

    def area_targets(self, f, skill):
        """범위 스킬이 맞히는 상대들: 'front' 앞줄 모두, 'all' 닿는 상대 모두."""
        if self.area(skill) == 'front':
            return [x for x in self.alive(self.foe_side(f)) if self.near(x)]
        return self.targets(f, skill)

    # ------------------------------------------------------------ 고르기
    def planner(self):
        """지금 행동을 고를 아군: 눌러서 고른 아군(focus, 이미 골랐어도 다시 고를 수 있다), 없으면 아직 안 고른 첫 아군.
        다 골랐으면 None."""
        if self.phase != 'plan':
            return None
        if self.focus is not None and self.focus.alive:
            return self.focus
        return next((f for f in self.allies if f.alive and f not in self.plans), None)

    def held(self, f):
        """덩굴에 묶여 이번 턴 아무 행동도 못 한다."""
        return f.bound >= self.round

    def hold_bound(self):
        """이번 턴 묶인 아군은 고르기 없이 넘기기 ('묶임')."""
        for f in self.alive('ally'):
            if self.held(f):
                self.plans[f] = {'actor': f, 'kind': 'wait', 'target': None, 'skill': 'basic', 'held': True}

    def select(self, f):
        """아군 f 의 행동을 지금 고르기로 (순서 없이, 이미 고른 아군도 다시). 묶인 아군은 고를 수 없다."""
        if self.phase == 'plan' and f.side == 'ally' and f.alive and not self.held(f):
            self.focus = f

    def kinds(self, f):
        """f 가 고를 수 있는 행동."""
        if self.held(f):
            return ['wait']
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

    def valid(self, f, kind, target=None, skill='basic', other=None):
        if kind not in self.kinds(f):
            return False
        if kind == 'move':
            return target in self.move_slots(f)
        if kind == 'attack':
            return skill == 'basic' and self.can_hit(f, target)
        if kind == 'skill':
            if skill not in f.skills or not self.usable(f, skill):
                return False
            if self.ally_skill(skill):   # 아군에게 (자리 바꾸기는 서로 다른 아군 둘)
                mates = self.alive(f.side)
                if target not in mates:
                    return False
                return (other in mates and other is not target) if SKILLS[skill].get('pair') else other is None
            if self.self_skill(skill) or self.charge_start(f, skill) or self.area(skill):
                return target is None
            return self.can_hit(f, target, skill)
        if kind == 'support':
            return (target is not None and target.alive and target.side == f.side
                    and self.afford(self.support_cost(f, target)))
        return True

    def plan(self, f, kind, target=None, skill='basic', other=None):
        """행동을 고른다. 고를 수 없는 행동이면 False. other: 자리 바꾸기의 두 번째 아군."""
        if not self.valid(f, kind, target, skill, other):
            return False
        if kind == 'skill' and self.charge_start(f, skill):   # 조준 사격: 이번 턴은 모으고 다음 턴에 쏜다
            kind = 'charge'
        self.plans[f] = self.action(f, kind, target, skill)
        if other is not None:
            self.plans[f]['other'] = other
        if f in self.planned:   # 다시 골랐으면 맨 뒤로 (되돌리기 순서)
            self.planned.remove(f)
        self.planned.append(f)
        if self.focus is f:     # 다음은 아직 안 고른 아군
            self.focus = None
        return True

    def action(self, f, kind, target=None, skill='basic'):
        """행동 기록. 공격·적에게 쓰는 스킬은 노린 칸(cell)도 적어 둔다."""
        a = {'actor': f, 'kind': kind, 'target': target, 'skill': skill}
        if kind in ('attack', 'skill') and target is not None and target.side != f.side:
            a['cell'] = target.slot
        return a

    def unplan(self):
        """마지막에 고른 아군의 행동을 지운다. 그 아군을 돌려준다 (없으면 None)."""
        while self.planned:
            f = self.planned.pop()
            if self.plans.pop(f, None):
                self.focus = f
                return f
        return None

    def ready(self):
        """살아 있는 아군이 다 골랐다."""
        return self.phase == 'plan' and all(f in self.plans for f in self.alive('ally'))

    def plan_enemies(self):
        reserved = set()
        for e in self.alive('enemy'):
            if e.passive or e.locked or self.held(e):   # 감싸인 핵은 드러날 때까지 잠자코 있다 / 묶였다
                continue
            if e.role == 'support':   # 적 서포터(7-7 남자): 가장 다친 편을 고쳐 그리고 힘을 보탠다 (공격은 하지 않는다)
                t = self.mend_target(e)
                self.plans[e] = ({'actor': e, 'kind': 'support', 'target': t, 'skill': 'basic'} if t else
                                 {'actor': e, 'kind': 'defend', 'target': None, 'skill': 'basic'})
                continue
            front = e.slot - 3
            if (not e.boss and e.reach == 'near' and e.slot >= 3   # 부위는 자리를 스스로 옮기지 않는다
                    and self.at('enemy', front) is None and front not in reserved
                    and self.rng.random() < ADVANCE):
                reserved.add(front)
                self.plans[e] = {'actor': e, 'kind': 'move', 'target': front, 'skill': 'basic'}
                continue
            sk = e.charging or self.next_skill(e)
            if SKILLS[sk].get('charge') and not e.charging:   # 큰 기술: 이번 턴은 힘을 모은다 (예고)
                self.plans[e] = {'actor': e, 'kind': 'charge', 'target': None, 'skill': sk}
                continue
            kind = 'attack' if sk == 'basic' else 'skill'
            if self.area(sk):
                target = None
                ok = bool(self.area_targets(e, sk))
            else:
                target = self.pick_target(e, sk)
                ok = target is not None
            if ok:
                self.plans[e] = self.action(e, kind, target, sk)
                e.pi += 1
            else:
                self.plans[e] = {'actor': e, 'kind': 'defend', 'target': None, 'skill': 'basic'}

    def mend_target(self, e):
        """적 서포터가 고칠 편: 남은 체력 비율이 가장 낮은 다른 적 (다 멀쩡하면 핵, 없으면 아무나). 없으면 None."""
        others = [x for x in self.alive(e.side) if x is not e]
        if not others:
            return None
        hurt = [x for x in others if x.hp < x.max_hp]
        if hurt:
            return min(hurt, key=lambda x: (x.hp / x.max_hp, x.slot))
        return next((x for x in others if x.core), None) or self.rng.choice(others)

    def next_skill(self, e):
        """패턴에서 이번에 쓸 스킬 (쓰면 plan_enemies 가 다음 차례로 넘긴다)."""
        return e.pattern[e.pi % len(e.pattern)]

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
        if a['kind'] == 'skill' and a['skill'] == 'swap':   # 자리 바꾸기는 이동 단계에
            return STEP['move']
        if a['kind'] == 'skill' and (self.self_skill(a['skill']) or self.ally_skill(a['skill'])):
            return STEP['defend']
        return STEP[a['kind']]

    def order_key(self, a):
        f = a['actor']
        return self.step(a), f.slow == self.round, -f.speed, f.side != 'ally', f.slot   # 느려지면 같은 단계 맨 뒤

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
        if f.frozen:   # 얼었다: 제 차례에 깨면 움직이고, 못 깨면 이 행동을 못 한다
            if self.rng.random() >= THAW_CHANCE:
                return None, STATUS_NAMES['freeze']
            f.frozen = False
            a = dict(a, thawed=True)
        kind = a['kind']
        if (f.blind == self.round and kind in ('attack', 'skill') and not self.self_skill(a['skill'])
                and not self.ally_skill(a['skill']) and self.rng.random() < BLIND_MISS):   # 눈부셔서 헛친다 (모으던 힘도 흩어진다)
            f.charging = None
            return None, STATUS_NAMES['blind']
        if kind == 'skill' and self.ally_skill(a['skill']):   # 고른 아군이 그새 쓰러졌으면 못 한다
            if not a['target'].alive or (a.get('other') is not None and not a['other'].alive):
                return None, None
            return a, None
        if kind == 'move':
            if self.at(f.side, a['target']) is not None:
                return None, '이동 불가'
            return a, None
        if kind == 'support':
            if not a['target'] or not a['target'].alive:
                return None, None
            return a, None
        if kind == 'skill' and (self.self_skill(a['skill']) or self.area(a['skill'])):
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
        if f.side == 'ally' and f.charging and not (kind == 'skill' and a['skill'] == f.charging):
            f.charging = None   # 모아 둔 한 방 대신 다른 행동을 했다: 힘이 흩어진다
        if kind == 'move':
            old, f.slot = f.slot, t
            return {'kind': kind, 'from': old, 'to': t}
        if kind == 'defend':
            f.defending = True
            return {'kind': kind}
        if kind == 'support':
            healed, cost = self.support(f, t)
            return {'kind': kind, 'healed': healed, 'cost': cost}
        if kind == 'skill' and SKILLS[a['skill']].get('cooldown'):
            f.ready[a['skill']] = self.round + SKILLS[a['skill']]['cooldown']
        if kind == 'skill' and a['skill'] == 'swap':   # 두 아군의 칸을 맞바꾼다
            o = a['other']
            t.slot, o.slot = o.slot, t.slot
            return {'kind': 'swap', 'pair': (t, o)}
        if kind == 'skill' and a['skill'] == 'cleanse':
            return dict(self.cleanse(t), kind='cleanse')
        if kind == 'skill' and self.self_skill(a['skill']):
            if a['skill'] == 'taunt':
                self.taunters[f.side] = f
            if a['skill'] == 'share':
                return dict(self.share(f), kind='share')
            return {'kind': a['skill']}
        if kind == 'charge':   # 힘을 모은다: 다음 턴에 쓴다
            f.charging = a['skill']
            return {'kind': 'charge', 'skill': a['skill']}
        if kind == 'skill' and f.charging == a['skill']:
            f.charging = None
        if kind == 'skill' and self.area(a['skill']):   # 범위: 앞줄 모두 / 닿는 상대 모두
            hits = [self.hit(f, x, a['skill']) for x in self.area_targets(f, a['skill'])]
            f.boost = False
            return {'kind': 'area', 'skill': a['skill'], 'hits': hits}
        if t is None:   # 노린 칸이 비었다 (이동해서 피함)
            f.boost = False
            return {'kind': 'attack', 'miss': True, 'cell': a['cell']}
        slot = t.slot
        r = self.hit(f, t, a['skill'])
        if self.effect(f, t) == 'lightning':   # 징징: 옆 칸 적 하나에 한 번 더 (없으면 대상에게)
            r['chain'] = self.chain(f, t, slot, a['skill'])
        f.boost = False
        return dict(r, kind='attack')

    def effect(self, f, t=None):
        """f 의 원소 효과 (아군만, 원소 세기 100% 일 때만): 'fire' / 'grass' / 'water' / 'lightning' / 'ice' / 'poison' / 'light'
        / None. t 를 주면 t 원소에 약할 때(t 가 f 를 이길 때)도 None."""
        if f.side != 'ally' or f.strength < EFFECT_STRENGTH:
            return None
        if t is not None and f.element in stats.BEATS.get(t.element, ()):
            return None
        return f.element

    def chain(self, f, t, slot, skill):
        """번개 두 번째 징: t 가 서 있던 칸(slot) 옆의 적 하나, 없으면 t 에게 CHAIN_POWER 로. 칠 상대가 없으면 None."""
        near = [x for x in self.alive(t.side) if x is not t and x.slot in neighbors(slot) and not x.locked]
        x = self.rng.choice(near) if near else (t if t.alive else None)
        return self.hit(f, x, skill, CHAIN_POWER) if x else None

    def hit(self, f, t, skill, power=None):
        """f 가 t 를 친다. {'target', 'dmg', 'mul', 'killed', 'bound', 'statuses', 'fallen', 'sunk', 'scorch'}.
        statuses: 새로 건 상태 이상 ('bind' / 'burn' / 'weak' / 'freeze' / 'slow' / 'poison' / 'blind'). scorch: 불 원소가 이어 준 화상 피해
        (defer_scorch 면 대신 scorch_due: True, 나중에 scorch(f, t) 로). power: 스킬 배율 대신 (번개 두 번째 징)."""
        dmg = self.damage(f, t, skill, power)
        before = t.hp
        t.hp = max(0, t.hp - dmg)
        r = {'target': t, 'dmg': dmg, 'mul': _element_mul(f, t), 'killed': not t.alive, 'bound': False, 'fallen': [],
             'sunk': [], 'statuses': [], 'drained': 0}
        if SKILLS[skill].get('drain') and f.alive:   # 흡혈: 실제로 깎은 만큼에서 (남은 체력보다 많이 칠 수는 없다)
            gain = round((before - t.hp) * SKILLS[skill]['drain'])
            old = f.hp
            f.hp = min(f.max_hp, f.hp + gain)
            r['drained'] = f.hp - old
        if t.alive and self.effect(f, t) == 'fire':   # 불: 이어서 화상 피해 (화면은 잠깐 뒤에)
            if self.defer_scorch:
                r['scorch_due'] = True
            else:
                r['scorch'] = self.burn_hp(f, t)
                r['killed'] = not t.alive
        if t.alive and not self.warded(t) and self.effect(f, t) == 'ice' and not t.frozen and self.rng.random() < FREEZE_CHANCE:
            t.frozen = True
            r['statuses'].append('freeze')
        if t.alive and not self.warded(t) and self.effect(f, t) == 'water':   # 물: 다음 턴 약화 + 느려짐
            t.weak = t.slow = self.round + 1
            r['statuses'] += ['weak', 'slow']
        if t.alive and not self.warded(t) and self.effect(f, t) == 'poison':   # 독: 몇 턴 동안 턴 끝마다
            t.poison.append([POISON_TURNS, max(1, round(f.atk * POISON_RATE))])
            r['statuses'].append('poison')
        if t.alive and not self.warded(t) and self.effect(f, t) == 'light':   # 빛: 다음 턴 눈부심
            t.blind = self.round + 1
            r['statuses'].append('blind')
        r['sunk'] = self.sink(t) if t.stack is not None and not t.alive else []   # 탑 칸이 쓰러지면 위 칸들이 내려앉는다
        sk = SKILLS[skill]
        if t.alive and not self.warded(t):   # 씻어낸 아군은 상태 이상을 받지 않는다
            if sk.get('bind'):
                t.bound = self.round + 1
                r['bound'] = True
                r['statuses'].append('bind')
            if sk.get('burn'):
                t.burn.append([sk['burn'], max(1, round(f.atk * BURN_RATE))])
                r['statuses'].append('burn')
            if sk.get('weak'):
                t.weak = self.round + 1
                r['statuses'].append('weak')
            if sk.get('slow'):
                t.slow = self.round + 1
                r['statuses'].append('slow')
            if sk.get('poison'):
                t.poison.append([sk['poison'], max(1, round(f.atk * POISON_RATE))])
                r['statuses'].append('poison')
            if sk.get('freeze') and not t.frozen and self.rng.random() < sk['freeze']:
                t.frozen = True
                r['statuses'].append('freeze')
        r['fallen'] = self.collapse(t)
        return r

    def burn_hp(self, f, t):
        """불 원소 화상 피해를 t 에게 (남은 체력만큼까지). 깎은 양."""
        n = min(t.hp, max(1, round(f.atk * BURN_RATE)))
        t.hp -= n
        return n

    def scorch(self, f, t):
        """미뤄 둔 불 원소 화상 피해 (defer_scorch). {'target', 'scorch', 'killed', 'sunk', 'fallen'}, t 가 이미 쓰러졌으면 None."""
        if not t.alive:
            return None
        n = self.burn_hp(f, t)
        return {'target': t, 'scorch': n, 'killed': not t.alive,
                'sunk': self.sink(t) if t.stack is not None and not t.alive else [], 'fallen': self.collapse(t)}

    def collapse(self, t):
        """핵 t 가 쓰러졌으면 보스의 남은 부위도 무너진다. 무너진 부위들."""
        out = []
        if t.core and not t.alive:
            for p in self.side(t.side):
                if p.boss == t.boss and p.alive:
                    p.hp = 0
                    out.append(p)
        return out

    def end_round(self):
        """턴을 끝낸다: 화상·독 피해, 풀 회복을 주고 다음 턴 고르기로.
        end_burns / end_poisons: [(유닛, 피해)], end_grows: [(유닛, 채운 양)],
        end_fallen / end_sunk: 그 피해로 쓰러진 핵 때문에 무너진 부위 / 내려앉은 탑 칸."""
        burns, poisons, grows, fallen, sunk = [], [], [], [], []
        for f in self.allies + self.enemies:
            f.defending = False
            for kind, out in (('burn', burns), ('poison', poisons)):
                ticks = getattr(f, kind)
                if ticks and f.alive:
                    dmg = sum(d for _, d in ticks)
                    f.hp = max(0, f.hp - dmg)
                    out.append((f, dmg))
                    if not f.alive:
                        if f.stack is not None:
                            sunk += self.sink(f)
                        fallen += self.collapse(f)
                setattr(f, kind, [[n - 1, d] for n, d in ticks if n > 1 and f.alive])
            if f.alive and self.effect(f) == 'grass' and f.hp < f.max_hp:   # 풀: 턴 끝마다 자기 회복
                before = f.hp
                f.hp = min(f.max_hp, f.hp + max(1, round(f.max_hp * GROW_RATE)))
                grows.append((f, f.hp - before))
        self.end_burns, self.end_poisons, self.end_grows = burns, poisons, grows
        self.end_fallen, self.end_sunk = fallen, sunk
        self.plans, self.planned, self.focus = {}, [], None
        self.taunters = {}
        self.round += 1
        self.phase = 'plan'
        self.hold_bound()

    # ------------------------------------------------------------ 계산
    def damage(self, attacker, target, skill='basic', power=None):
        mul = _element_mul(attacker, target) * (SKILLS[skill]['power'] if power is None else power)
        if self.effect(attacker, target) == 'light':   # 빛: 공격력 올림
            mul *= LIGHT_POWER
        if attacker.boost:
            mul *= POWER_UP
        if attacker.weak == self.round:   # 맞은 다음 턴에만
            mul *= WEAK_MUL
        if target.defending:
            mul *= DEFEND_MUL
        if self.taunting(target):
            mul *= TAUNT_GUARD
        return max(1, round(attacker.atk * mul))

    def cleanse(self, t):
        """씻어내기: CLEANSE_CHANCE 로 t 의 상태 이상을 모두 풀고, 풀었든 못 풀었든 WARD_TURNS 턴 동안 막는다.
        {'target', 'cleared': 푼 상태 이상 이름들, 'failed': 굴림에 졌다}."""
        had = t.statuses(self.round)
        failed = bool(had) and self.rng.random() >= CLEANSE_CHANCE
        if had and not failed:
            t.bound = t.weak = t.slow = t.blind = 0
            t.burn, t.poison, t.frozen = [], [], False
        t.ward = self.round + WARD_TURNS - 1
        return {'target': t, 'cleared': [] if failed else had, 'failed': failed}

    def warded(self, t):
        return t.ward >= self.round

    def share(self, f):
        """생명 나눔: f 의 체력을 깎아 다른 아군 모두를 치료. {'cost', 'healed': [(아군, 치료한 양)]}."""
        cost = self.share_cost(f)
        f.hp -= cost
        give = round(cost * SHARE_GIVE)
        healed = []
        for x in self.alive(f.side):
            if x is not f:
                before = x.hp
                x.hp = min(x.max_hp, x.hp + give)
                healed.append((x, x.hp - before))
        return {'cost': cost, 'healed': healed}

    def support_heal(self, supporter, ally):
        """지원으로 채울 체력 (최대 체력까지)."""
        return max(0, min(ally.max_hp - ally.hp, round(HEAL_BASE + supporter.buff * HEAL_PER_BUFF)))

    def support_cost(self, supporter, ally):
        """지원 치료에 드는 잉크 {색: 양}: 색마다 그 아군을 그린 그 색 잉크 x 채운 체력 비율 (올림). 채울 게 있으면 적어도 검정 1."""
        heal = self.support_heal(supporter, ally)
        if heal <= 0:
            return {}
        frac = heal / ally.max_hp
        drawn = (ally.ref or {}).get('ink', {}) if isinstance(ally.ref, dict) else {}
        cost = {c: math.ceil(n * frac - 1e-9) for c, n in drawn.items() if n * frac > 1e-9}
        return cost or {'black': 1}

    def afford(self, cost):
        return self.ink is None or all(self.ink.get(c, 0) >= n for c, n in cost.items())

    def support(self, supporter, ally):
        """서포터: 아군 치료(잉크를 쓴다) + 이번 턴 공격 힘 보태기. (치료한 양, 쓴 잉크).
        고른 뒤 잉크가 모자라졌으면 치료 없이 힘만 보탠다."""
        ally.boost = True
        if supporter.side == 'enemy':   # 적 서포터는 잉크 없이 고친다
            before = ally.hp
            ally.hp = min(ally.max_hp, ally.hp + self.support_heal(supporter, ally))
            return ally.hp - before, {}
        cost = self.support_cost(supporter, ally)
        if not self.afford(cost):
            return 0, None
        if self.ink is not None:
            for c, n in cost.items():
                self.ink[c] -= n
        before = ally.hp
        ally.hp = min(ally.max_hp, ally.hp + self.support_heal(supporter, ally))
        return ally.hp - before, cost
