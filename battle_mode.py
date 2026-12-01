"""전투 화면 (PRD 6장). 출전 준비(units_mode)에서 시작! 을 누르면 뜬다 (push_mode, stage_id 를 정해서).
규칙은 battle.py (한 턴 = 고르기 → 해내기).

- 왼쪽에 내 유닛(놓은 자리 그대로, 틀에 맞춰 숨쉬는 그림), 오른쪽에 그 스테이지 몬스터. 편마다 앞줄 3칸 + 뒷줄 3칸
- 배경은 에피마다 (image/battle/w<에피>_*.png: 흑백 숲, 불타던 언덕, 덩굴 늪, 얼어붙은 호수, 바람 골짜기, 모래 들판, 구름 다리, 작업실)
- 고르기: 고르는 아군(발밑이 노랗게 ▼)의 행동을 위쪽 행동 줄에서 고른다. 아군을 누르면 그 유닛을 고른다
  (순서 없이, 이미 고른 유닛도 다시 눌러 바꾼다). 안 누르면 아직 안 고른 첫 아군
  · 이동 → 밝혀진 붙은 빈칸을 누른다 / 수비 → 바로 / 공격(평타) → 칠 적 (근거리는 앞줄에서만, 적 앞줄 중 자기 줄과 옆 줄. 못 치면 '사거리 N 부족')
  · 스킬 → 스킬 이름 줄에서 고르기 → (적에게 쓰는 스킬이면) 칠 적. 자기에게 쓰는 스킬(도발)은 바로
  · 스킬 → 지원(서포터) → 도울 아군 / 넘기기. 행동 버튼 없이 적을 바로 눌러도 공격
  · 되돌리기: 앞 아군의 고르기를 다시. 오른쪽 클릭·Esc: 고르던 것 취소
- 설정 버튼(왼쪽 아래) / 고르는 중이 아닐 때 Esc: 설정 창 (도망은 도망가기 버튼으로만)
  고른 행동은 아군 이름 옆에 (안 골랐으면 '행동 전')
- 해내기: 다 고르면 적도 고르고 이동 → 수비·지원 → 공격 순서로, 단계마다 스피드 빠른 순 (아군·적 섞어서)
  근딜은 달려가 휘두르고, 원딜은 제자리에서 화살을 쏜다 (화살이 닿는 순간 피해)
  공격은 고를 때 그 유닛이 서 있던 칸을 노린다: 그 칸이 비었으면 빈칸에 휘두르고 '빗나감'
- 보스 패턴: 큰 기술은 한 턴 힘을 모으며 예고(부위 위 "… 준비 중!", 위쪽 경고)하고 다음 턴에 쓴다. 상태 이상(묶임·화상·약화)은 머리 위에,
  화상 피해는 턴이 끝날 때
- 체력바 대신 그림이 흐려진다 (PRD 1.4: 그림이 곧 체력): 맞으면 바로 반투명, 체력이 줄수록 더 흐리게. 발밑에 네모 체력바
- 잉크: 몬스터를 쓰러뜨리는 그 순간 떨어뜨린 잉크를 바로 받는다 (지거나 도망가도 받은 건 그대로)
- 끝: 승리면 다음 스테이지가 열리고, 처음 깬 스테이지면 첫 클리어 보너스 잉크를 더 받는다. 돌아가기 → 스테이지 고르기
- 도망가기: 그때까지 받은 잉크만 가지고 스테이지 고르기로
- 부위 보스 (battle.py): 부위 그림(같은 크기 도화지)을 BOSS_AT 에 겹쳐 그린다. 부위마다 따로 흐려지고 사라지며,
  체력바는 부위마다 (monsters.json part: point), 누르는 곳은 부위 그림 픽셀 그대로 (앞 부위 먼저, hit 는 화살 겨눌 곳). 팔·날개는 어깨(pivot)를 축으로 휘두른다.
  핵은 팔이 남아 있으면 '잠김', 팔을 다 없애면 '핵 노출'. 핵이 쓰러지면 남은 부위도 무너지며 잉크를 쏟는다.
  탑(0-4)은 칸마다 발밑을 축으로 기우뚱하고, 아래 칸이 쓰러지면 위 칸들이 툭 떨어져 내려앉는다 (update_tower)
"""
import math
import os

from pico2d import (clear_canvas, update_canvas, draw_rectangle, get_events, SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEMOTION,
                    SDL_MOUSEBUTTONDOWN, SDL_BUTTON_LEFT, SDL_BUTTON_RIGHT, SDLK_ESCAPE)

import battle
import game_framework
import painter
import prepare_mode
import save_data
import settings
import sound
import stages
import stats
import text
import title_mode
import unit_cards
import unit_rig
from assets import exists, image, mask, mask_hit
from sdl2 import SDL_SetTextureColorMod
from title_effects import InkSplash
from ui_button import Button

W, H = 1280, 720
INK = prepare_mode.INK
SOFT = (150, 128, 170)
NAMES = painter.NAMES
FRONT_X, BACK_X = 470, 290                 # 아군 앞줄·뒷줄 x (적은 화면 가운데를 기준으로 뒤집는다)
LANE_Y = (236, 170, 104)                   # 줄(먼 쪽 → 가까운 쪽)마다 발 y
LANE_SKEW = (64, 0, -64)                   # 먼 줄은 오른쪽으로 (체력 숫자가 덜 겹치게)
UNIT_SCALE = 0.3
MONSTER_SCALE = 0.72
ACT_TIME, HIT_AT = 0.62, 0.32              # 공격 한 번 걸리는 시간, 맞는 순간
SHOOT_TIME = 0.95                          # 원딜 쏘기 한 번 걸리는 시간
SHOOT_HIT = 0.7                            # 화살이 닿는 때 (SHOOT_TIME 비율, 놓는 때는 unit_rig.SHOOT_RELEASE)
ARROW_ARC = 36                             # 화살이 날아가며 솟는 높이
MOVE_TIME = 0.42                           # 한 칸 옮겨 가는 시간
MOVE_HOP = 16                              # 옮겨 갈 때 깡충 뛰는 높이
DEFEND_TIME = 0.4                          # 수비 자세 잡는 시간
ACTIONS = ('move', 'defend', 'attack', 'skill')   # 위쪽 행동 줄 (넘기기·되돌리기는 아래, 서포터 지원은 스킬 줄 안에)
ACTION_Y, ACTION_GAP = 600, 164            # 행동 줄 y, 버튼 사이
SKILL_Y, SKILL_GAP = 528, 184              # 스킬 고르기 줄
GUARD = (110, 120, 200)                    # 수비 글씨 색
TAUNT_TIME = 0.55                          # 도발: 방패를 들고 콩콩 뛰는 시간
TAUNT_COLOR = (214, 100, 70)
PLAN_WORDS = {'move': '이동', 'defend': '수비', 'attack': '공격', 'skill': '스킬', 'support': '지원', 'wait': '넘기기',
              'charge': '힘 모으기'}
SHARE_TIME = 0.7                           # 생명 나눔 연출 시간
CHARGE_TIME = 0.8                          # 힘 모으기 연출 시간
WARN = (226, 120, 40)                      # 힘 모으기 예고 글씨 색
STATUS_COLORS = {'bind': (80, 150, 80), 'burn': (214, 96, 60), 'weak': (110, 120, 200), 'freeze': (70, 160, 215),
                 'slow': (90, 130, 190), 'poison': (170, 70, 160), 'blind': (214, 168, 40)}
GROW_COLOR = (70, 150, 100)                # 풀 회복 글씨
POISON_TINT = (225, 175, 235)              # 독 오른 몸: 보랏빛
TEMPO = 0.75                               # 기본 빠르기 (속도 x1 = 예전 빠르기의 이만큼). 속도 버튼 배율을 곱한다
ACTION_PAUSE = 0.35                        # 행동 하나가 끝나고 다음 행동까지 쉬는 틈
SCORCH_DELAY = 0.45                        # 불: 첫 피해 뒤 화상 피해까지 (잠깐 쉬었다가 타는 소리와 함께)
SCORCH_TAIL = 0.45                         # 화상 피해 뒤 그 행동이 끝날 때까지
SCORCH_SHOW = 0.7                          # 화상 피해 때 몸에서 불꽃이 일렁이는 시간
ELEM_MARK = 30                             # 체력바 옆 원소 마크 크기
ZAP_COLOR = (225, 180, 30)                 # 번개 두 번째 징 글씨
ICE_TINT = (165, 215, 255)                 # 언 몸: 푸르스름하게
LUNGE = 0.42                               # 상대 쪽으로 다가가는 정도
FADE_IN = 0.3
DRAWN_STATUSES = ('bind', 'burn', 'freeze')   # 글씨 대신 몸에 겹쳐 그리는 상태 이상 (image/status, tools/gen_status.py)
BURN_FRAMES, BURN_FPS = 4, 8               # 화상 불꽃 그림 수, 1초에 넘기는 수
POISON_FRAMES, POISON_FPS = 6, 7           # 독 거품 (보글보글 올라온다)
SOAK_FRAMES, SOAK_FPS = 4, 6               # 물 (약화·느려짐): 비구름 물방울
ICE_ALPHA = 0.85                           # 몸을 가둔 얼음 (몸이 비쳐 보인다)
# 원소 효과가 터지는 순간 연출 (fx): 이름 → 길이(초, 전투 시간)
FX_TIME = {'bolt': 0.32, 'arc': 0.32, 'splash': 0.4, 'frost': 0.45, 'shatter': 0.5, 'poison': 0.45, 'grow': 0.9,
           'flash': 0.5}
BOLT_FRAMES = 3
GROW_FRAMES = 6
SHARDS = 7                                 # 얼음 깰 때 흩어지는 조각 수
NO_HIT_TINT = (255, 90, 90)                # 못 치는 부위 빛: 노란 빛(255, 206, 84) x 이 색 → 빨강
FOOT_BAND = 40                             # 보스 발밑 원: 몸통 그림 아래 이만큼 띠의 가운데에
FOOT_BACK = 26                             # 보스 발밑 원을 발밑에서 이만큼 뒤(화면 위)로
SPOT_MID = {False: 52, True: 50}           # spot.png / spot_on.png 그림의 실제 가운데 x (도화지 104px)
MASK_GROW = 6                              # 부위 누르는 곳을 그림보다 넓힌 픽셀 (assets.mask grow)
HURT_MIN = stats.HURT_MIN                  # 쓰러질 때 여기서부터 사라진다
HIT_FLASH = 0.3                            # 맞는 순간 흔들리며 흐려지는 시간
HP_BAR_W, HP_BAR_H = 84, 12                # 발밑 체력바 크기
HP_BACK = (236, 228, 240)                  # 체력바 빈 칸
HP_HIGH, HP_MID, HP_LOW = (96, 186, 104), (226, 184, 64), (214, 82, 72)
BOSS_AT = (900, 300)                       # 부위 보스 도화지 가운데
BOSS_GROUND = 112                          # 보스 그림자 y
BIND_COLOR = (80, 150, 80)
SPLASH_FROM = (420, 120)                   # 물방울이 날아가기 시작하는 날개 끝 (보스 도화지 PIL 좌표)
ENEMY_NAME = (170, 84, 104)                # 몬스터 이름 색 (아군은 INK)
TOWER_FALL = 2400                         # 탑 칸이 내려앉을 때 떨어지는 가속도 (px/초²)
TOWER_SWAY = 0.35                          # 탑 칸은 쌓여 있어서 덜 기우뚱한다 (팔·날개 대비)

stage_id = None
battle_state = None                        # battle.Battle
views = []                                 # 화면에 그릴 전투원: {'f', 'x', 'y', 'rig' | 'img', 'k', 'name'}
anim = None                                # 진행 중인 행동 연출
queue = []                                 # 이번 턴 남은 행동 (battle.queue)
mode = None                                # 고르는 중: None / 'move' / 'skill' / 'attack' / 'support'
skill = 'basic'                            # 'attack' 모드에서 쓸 것: 'basic' 이면 공격(평타), 아니면 그 스킬
swap_first = None                          # 'ally' 모드 자리 바꾸기: 먼저 고른 아군
popups = []                                # [글씨, x, y, 남은 시간, 색]
gap = 0.0                                  # 행동 사이 쉬는 틈 남은 시간 (끝나면 다음 행동)
scorch_fx = {}                             # 화상 피해를 막 받은 유닛 → 불꽃이 일렁일 남은 시간
fx = []                                    # 원소 효과 순간 연출: {'kind', 'x', 'y', 'h', 't', 'to'(arc 끝)}
collected = set()                          # 잉크를 이미 받은 적 (턴 끝 화상·독과 핵 붕괴가 겹쳐도 한 번만)
splashes = []                              # 누른 자리에 튄 물감
action_buttons = {}
skill_buttons = []
bottom_buttons = {}
hover_slot = None                          # 이동 고를 때 마우스가 올라간 칸
end_button = None
result = None                              # None / 'win' / 'lose'
reward = {}                                # 첫 클리어 보너스
gained = {}                                # 이번 전투에서 쓰러뜨려 받은 잉크
hover = None
hover_boss = None                          # 마우스가 올라간 보스 부위 (잠긴 핵 포함, 없으면 None)
t = 0.0
bg = {}


# ---------------------------------------------------------------- 자리
def spot(side, slot):
    lane = slot % 3
    x = (FRONT_X if slot < 3 else BACK_X) + LANE_SKEW[lane]
    return (x if side == 'ally' else W - x), LANE_Y[lane]


def view_of(f):
    return next(v for v in views if v['f'] is f)


def boss_scale(v):
    """보스 크기 배율 (monsters.json part.scale, 실제 크기에 맞춘다). 도화지 아래 가운데(땅)를 기준으로 키운다."""
    return v['part'].get('scale', 1.0)


def part_xy(v, px, py):
    """보스 도화지(PIL) 좌표 → 화면 좌표 (보스 배율만큼, 탑 칸은 내려앉은 만큼 아래로)."""
    img, k = v['layer'], boss_scale(v)
    return BOSS_AT[0] + (px - img.w / 2) * k, BOSS_AT[1] - img.h / 2 + (img.h - py) * k + v.get('drop', 0.0)


def update_tower(dt):
    """탑 칸: 아래 칸이 쓰러지면 지금 높이(battle.level)의 칸 자리로 툭 떨어져 내려앉는다. 체력바·누르는 곳도 따라간다."""
    pieces = sorted((v for v in views if v.get('part', {}).get('center')), key=lambda v: v['f'].stack)
    for v in pieces:
        f = v['f']
        if f.alive:
            below = pieces[battle_state.level(f)]['part']['center'][1]
            v['fall_to'] = (v['part']['center'][1] - below) * boss_scale(v)   # 화면에서 내려갈 거리 (음수)
        goal = v.get('fall_to', 0.0)
        if v.get('drop', 0.0) > goal:                                # 떨어진다 (점점 빠르게)
            v['fall_v'] = v.get('fall_v', 0.0) + TOWER_FALL * dt
            v['drop'] = max(goal, v.get('drop', 0.0) - v['fall_v'] * dt)
            if v['drop'] == goal:
                v['fall_v'] = 0.0
                v['shake'] = HIT_FLASH * 0.6                          # 쿵 하고 닿는다
        v['x'], v['y'] = part_xy(v, *v['part']['point'])


def part_box(v):
    """부위를 누르는 곳 (화면 x1, y1, x2, y2)."""
    x1, y1, x2, y2 = v['part']['hit']
    (ax, ay), (bx, by) = part_xy(v, x1, y2), part_xy(v, x2, y1)
    return ax, ay, bx, by


def part_under(mx, my):
    """(mx, my) 에 그려져 있는 맨 앞 보스 부위 (그림 픽셀로 본다. 흔들리는 각도·크기도 따라간다). 없으면 None."""
    parts = [v for v in views if 'part' in v and v['f'].alive]
    bottom = bottom_piece(parts)
    for v in sorted(parts, key=lambda v: -v['z']):   # 앞에 그린 부위부터
        cx, cy, a, k = part_frame(v)
        dx, dy = mx - cx, my - cy
        lx = (dx * math.cos(a) + dy * math.sin(a)) / k          # 부위가 돈 만큼 되돌려서 도화지 자리로
        ly = (-dx * math.sin(a) + dy * math.cos(a)) / k
        px, py = v['layer'].w / 2 + lx, v['layer'].h / 2 - ly
        if mask_hit(v['mask'], px, py) or (v is bottom and mask_hit(v['wings_mask'], px, py)):
            return v
    return None


def on_boss(mx, my):
    return part_under(mx, my) is not None


def view_at(mx, my):
    v = part_under(mx, my)
    if v:   # 잠긴 핵은 없는 셈 (누르지도 가리키지도 않는다). 그래도 핵에 가려진 뒤 부위가 잡히지는 않는다
        return None if v['f'].locked else v
    best = None
    for v in views:
        if not v['f'].alive or 'part' in v:
            continue
        if abs(mx - v['x']) <= 52 and v['y'] - 10 <= my <= v['y'] + 110:
            if best is None or v['y'] < best['y']:   # 가까운 줄(아래)이 앞
                best = v
    return best


def label(v):
    return v['name']


# ---------------------------------------------------------------- 시작
def make_views():
    global views
    views = []
    data = save_data.current
    allies, enemies = [], []
    for slot, uid in enumerate(data['party']):
        unit = save_data.find_unit(data, uid) if uid is not None else None
        if not unit:
            continue
        f = battle.Fighter('ally', slot, stats.unit_stats(unit), unit)
        frac = save_data.hp_list(data)[slot]          # 지난 전투에서 다친 채로 (치료 안 했으면)
        f.hp = 0 if frac <= 0 else max(1, round(f.max_hp * frac))
        allies.append(f)
        x, y = spot('ally', slot)
        name = save_data.slot_name(data, slot) or unit_cards.label(unit)   # 자리 이름 → 프리셋 이름 → 역할
        views.append({'f': f, 'x': x, 'y': y, 'rig': unit_rig.rig(unit, UNIT_SCALE), 'name': name,
                      'dead_t': 0.0})
    for e in stages.enemies(stage_id):
        f = battle.Fighter('enemy', e['slot'], e, e)
        enemies.append(f)
        if e['part']:   # 부위 보스: 도화지를 겹쳐 그리고, 체력바는 부위 자리(point)에
            folder, name = e['image']
            v = {'f': f, 'layer': image(folder, name), 'glow': image(folder, name.replace('.png', '_glow.png')),
                 'mask': mask(folder, name, grow=MASK_GROW),
                 'part': e['part'], 'z': e['part']['z'], 'name': e['name'], 'dead_t': 0.0}
            wings = name.replace('.png', '_wings.png')
            if exists(folder, wings):   # 탑 칸: 맨 아래가 되면 다는 날개
                v['wings'] = image(folder, wings)
                v['wings_mask'] = mask(folder, wings)
            v['x'], v['y'] = part_xy(v, *e['part']['point'])
            views.append(v)
            continue
        x, y = e['at'] or spot('enemy', e['slot'])   # at: 칸 자리 대신 정한 화면 자리 (7-7 남자: 보스 뒤 오른쪽)
        views.append({'f': f, 'x': x, 'y': y, 'img': image(*e['image']), 'k': MONSTER_SCALE * e['scale'],
                      'name': e['name'], 'dead_t': 0.0, 'behind': e['behind'], 'pad': top_pad(*e['image'])})
    return allies, enemies


def music():
    """이 전투의 배경음 (sound.on_mode 가 부른다): 보스 스테이지면 보스곡, 아니면 그 에피 전투곡."""
    st = stages.stage(stage_id) or {}
    if st.get('boss'):
        return 'boss'
    mine = f'battle_w{stage_id.split("-")[0]}'   # 에피마다 잡몹 전투곡 (tools/gen_bgm_ep.py), 에피 0 은 battle
    return mine if os.path.exists(os.path.join(sound.DIR, 'bgm', mine + '.wav')) else 'battle'


def finish_battle(res):
    """전투가 끝났다: 결과를 적고 곡을 멈추고 승리·패배 소리."""
    global result, reward
    result = res
    if res == 'win':
        reward = stages.clear(save_data.current, stage_id)
    save_hp()
    sound.stop_bgm()
    sound.sfx('win' if res == 'win' else 'lose')


AREA_SOUND = {'splash': 'splash', 'flame_wave': 'burn', 'stomp': 'sink', 'burst': 'blast',   # 범위 기술 소리
              'eruption': 'blast', 'shell_spin': 'sink', 'thunder': 'zap', 'phoenix': 'blast',
              'tail_whip': 'sink', 'leaf_blade': 'swing', 'spore': 'poison',
              'bubble': 'splash', 'wave': 'splash', 'blizzard': 'freeze',
              'gust': 'swing', 'gale': 'blast', 'quake': 'sink',
              'sand_sweep': 'sink', 'sand_storm': 'blast', 'time_slow': 'slow',
              'drum': 'sink', 'hail': 'freeze', 'tidal': 'splash',
              'scribble': 'hit', 'ruler': 'swing', 'paint_sweep': 'burn', 'paint_rain': 'splash', 'ink_flood': 'blast'}


def backgrounds(sid):
    """그 스테이지 에피에 맞는 배경 층 (image/battle/w<에피>_*.png, tools/gen_battle_bg.py). 없으면 준비 화면 배경."""
    w = sid.split('-')[0] if sid else '0'
    out = {}
    for name in ('sky', 'far', 'mid', 'ground'):
        mine = f'w{w}_{name}.png'
        out[name] = image('battle', mine) if exists('battle', mine) else image('prepare', name + '.png')
    out['shadow'] = image('prepare', 'shadow.png')
    return out


def init():
    global battle_state, anim, queue, mode, skill, popups, end_button, result, reward, gained, hover, hover_slot, hover_boss, t, bg
    global action_buttons, skill_buttons, bottom_buttons, gap
    bg = backgrounds(stage_id)
    allies, enemies = make_views()
    battle_state = battle.Battle(allies, enemies, ink=save_data.ink_left(save_data.current))   # 지원 치료에 쓸 잉크
    battle_state.defer_scorch = True           # 불 원소 화상 피해는 잠깐 뒤에 (do_scorch)
    anim, queue, mode, skill, popups = None, [], None, 'basic', []
    cancel()
    gap = 0.0
    scorch_fx.clear()
    fx.clear()
    collected.clear()
    splashes.clear()
    action_buttons = {k: Button(0, ACTION_Y, f'button_{k}.png', f'button_{k}_hover.png',
                                (lambda k=k: choose(k)), i * 0.3, 'world') for i, k in enumerate(ACTIONS)}
    skill_buttons = []
    bottom_buttons = {'undo': Button(730, 52, 'button_undo.png', 'button_undo_hover.png', undo, 0.8, 'world'),
                      'skip': Button(930, 52, 'button_skip.png', 'button_skip_hover.png', skip, 0.0, 'world'),
                      'flee': Button(1130, 52, 'button_flee.png', 'button_flee_hover.png', leave, 0.4, 'world'),
                      'speed': Button(270, 52, 'button_skill_blank.png', 'button_skill_blank_hover.png', next_speed,
                                      0.6, 'world'),
                      'settings': Button(95, 52, 'button_settings.png', 'button_settings_hover.png', open_settings,
                                         1.2, 'common')}
    end_button = Button(W / 2, 300, 'button_return.png', 'button_return_hover.png', leave, 0.0, 'world')
    result, reward, hover, hover_slot, hover_boss = None, {}, None, None, None
    gained = {}
    t = 0.0
    title_mode.move_mouse(title_mode.mouse)


def finish():
    save_data.save_current()


def pause():
    pass


def resume():
    pass


# ---------------------------------------------------------------- 고르기
def save_hp():
    """아군 남은 체력을 세이브의 자리별 체력에 적는다 (전투 중에 옮겨 다녀도 처음 자리로)."""
    hp = save_data.hp_list(save_data.current)
    for f in battle_state.allies:
        hp[f.home] = f.hp / f.max_hp
    save_data.save_current()


def open_settings():
    import settings_mode   # 설정 창은 쓸 때 부른다
    game_framework.push_mode(settings_mode)


def leave():
    """스테이지 고르기로 (전투 화면과 출전 준비 화면을 함께 닫는다). 도망쳐도 다친 건 그대로."""
    save_hp()
    game_framework.pop_mode()
    game_framework.pop_mode()


def planning():
    return not result and not anim and battle_state.phase == 'plan'


def visible_buttons():
    """지금 보이는 버튼들 (행동 줄은 고르는 아군이 할 수 있는 것만)."""
    out = []
    f = battle_state.planner() if planning() else None
    if f:
        kinds = battle_state.kinds(f)
        if 'support' in kinds:   # 서포터의 지원은 스킬 줄 안에 (스킬 버튼으로)
            kinds = [k for k in kinds if k != 'support'] + ['skill']
        shown = [k for k in ACTIONS if k in kinds]
        x0 = W / 2 - (len(shown) - 1) * ACTION_GAP / 2
        for i, k in enumerate(shown):
            b = action_buttons[k]
            b.x = x0 + i * ACTION_GAP
            out.append(b)
        if mode == 'skill':
            out += skill_buttons
        out.append(bottom_buttons['skip'])
        if battle_state.planned:
            out.append(bottom_buttons['undo'])
    if not result:
        out.append(bottom_buttons['flee'])
        out.append(bottom_buttons['speed'])
        out.append(bottom_buttons['settings'])
    return out


def speed():
    """지금 전투 속도 배율 (속도 버튼으로 고른 설정 값)."""
    return settings.BATTLE_SPEEDS[settings.get('battle_speed')]


def next_speed():
    """속도 버튼: x1 → x1.5 → x2 → x1 … (설정에 저장해 다음 전투도 그대로)."""
    settings.set('battle_speed', (settings.get('battle_speed') + 1) % len(settings.BATTLE_SPEEDS))
    settings.save()


def speed_text():
    return f'속도 x{speed():g}'


def choose(kind):
    """행동 버튼을 눌렀다."""
    global mode, skill_buttons
    f = battle_state.planner() if planning() else None
    if not f:
        return
    if kind == 'defend':
        commit(f, 'defend')
    elif kind == 'attack':
        pick_skill('basic')
    elif kind == 'skill':   # 쓸 수 있는 스킬 이름 줄
        mode = 'skill'
        usable = [s for s in f.skills if battle_state.usable(f, s)]
        if 'support' in battle_state.kinds(f):   # 서포터: 지원도 스킬 줄에
            usable = ['support'] + usable
        x0 = W / 2 - (len(usable) - 1) * SKILL_GAP / 2
        skill_buttons = []
        for i, s in enumerate(usable):
            b = Button(x0 + i * SKILL_GAP, SKILL_Y, 'button_skill_blank.png', 'button_skill_blank_hover.png',
                       (lambda s=s: pick_skill(s)), i * 0.3, 'world')
            b.skill = s
            skill_buttons.append(b)
    else:
        mode = kind


def skill_name(s):
    return PLAN_WORDS['support'] if s == 'support' else battle.SKILLS[s]['name']


def pick_skill(s):
    global mode, skill, swap_first
    f = battle_state.planner() if planning() else None
    if s == 'support':   # 지원: 도울 아군을 고른다
        mode = 'support'
        return
    if s != 'basic' and battle_state.ally_skill(s):   # 씻어내기·자리 바꾸기: 아군을 고른다
        skill, mode, swap_first = s, 'ally', None
        return
    if f and s != 'basic' and (battle_state.self_skill(s) or battle_state.area(s)
                               or battle_state.charge_start(f, s)):   # 도발·흩뿌리기·조준 준비: 대상 없이 바로
        commit(f, 'skill', None, s)
        return
    skill, mode = s, 'attack'


def commit(f, kind, target=None, sk='basic', other=None):
    """행동을 정하고 다음 아군으로. 다 골랐으면 해내기 시작."""
    if not battle_state.plan(f, kind, target, sk, other):
        return False
    cancel()
    if battle_state.ready():
        begin_run()
    return True


def skip():
    f = battle_state.planner() if planning() else None
    if f:
        commit(f, 'wait')


def undo():
    if planning():
        battle_state.unplan()
        cancel()


def cancel():
    global mode, swap_first
    mode, swap_first = None, None


# ---------------------------------------------------------------- 보스 부위
def miss_reason(f, g, sk):
    """f 가 부위 g 를 칠 수 없는 까닭 (칠 수 있으면 '')."""
    if battle_state.can_hit(f, g, sk):
        return ''
    if g.locked:
        return '잠김'
    return range_text(f, g, sk)


def range_text(f, g, sk):
    """사거리가 모자랄 때 글씨: '사거리 1 부족' (뒷줄이면 사거리 -1, 멀리 있는 부위·뒷줄 적은 거리 +)."""
    return f'사거리 {battle_state.shortfall(f, g, sk)} 부족'


def picked_part():
    """공격(또는 적에게 쓰는 스킬)을 고른 뒤 마우스가 가리키는 보스 부위 (없으면 None)."""
    f = battle_state.planner() if planning() else None
    if not f or mode != 'attack':
        return None
    return hover_boss if hover_boss and hover_boss['f'].alive else None   # 잠긴 핵도 (못 치는 부위는 빨갛게)


def move_spots(f):
    """이동할 수 있는 칸: [(칸, x, y)]."""
    return [(s, *spot(f.side, s)) for s in battle_state.move_slots(f)]


def slot_at(f, mx, my):
    for s, x, y in move_spots(f):
        if abs(mx - x) <= 50 and y - 20 <= my <= y + 100:
            return s
    return None


def valid_pick(f, v):
    """지금 고르는 중인 행동에서 v 를 누를 수 있는지 (발밑을 밝힐지)."""
    if not f or not v or mode in ('move', 'skill'):
        return False
    g = v['f']
    if g.side != f.side and mode in ('attack', None):
        return battle_state.can_hit(f, g, skill if mode == 'attack' else 'basic')
    if g.side == f.side and mode == 'support':
        return f.role == 'support' and g.alive and battle_state.afford(battle_state.support_cost(f, g))
    if g.side == f.side and mode == 'ally':   # 씻어내기·자리 바꾸기
        return g.alive
    if g.side == f.side and mode is None:   # 아군은 눌러서 행동을 고를 유닛으로
        return g.alive
    return False


def click(mx, my):
    global swap_first
    if result:
        end_button.click(mx, my)
        return
    if any(b.click(mx, my) for b in visible_buttons()):
        return
    f = battle_state.planner() if planning() else None
    if not f:
        return
    if mode == 'move':
        s = slot_at(f, mx, my)
        if s is not None:
            commit(f, 'move', s)
        else:
            cancel()
        return
    if mode is None and on_boss(mx, my):   # 행동 고르는 중 보스를 누르면 공격을 고른 것 (부위는 그다음에 누른다)
        if 'attack' in battle_state.kinds(f):
            pick_skill('basic')
        return
    v = view_at(mx, my)
    if not v and mode == 'attack' and hover_boss:   # 잠긴 핵을 눌렀다: 공격 고르기는 그대로 (빨간 빛이 이미 알려 준다)
        return
    if not v:
        if mode:
            cancel()
        return
    g = v['f']
    if g.side != f.side and mode in ('attack', None):
        sk = skill if mode == 'attack' else 'basic'   # 버튼 없이 적을 누르면 공격(평타)
        if battle_state.can_hit(f, g, sk):   # 보스는 누른 부위를 친다
            commit(f, 'attack' if sk == 'basic' else 'skill', g, sk)
        elif 'part' in v:
            why = miss_reason(f, g, sk)
            popups.append([why, v['x'], v['y'] + 60, 1.4, SOFT])
        else:
            popups.append([range_text(f, g, sk), v['x'], v['y'] + 140, 1.2, SOFT])
    elif g.side == f.side and f.role == 'support' and mode == 'support':
        if not commit(f, 'support', g) and not battle_state.afford(battle_state.support_cost(f, g)):
            popups.append(['잉크 부족', v['x'], v['y'] + 140, 1.2, SOFT])
            sound.sfx('deny')
    elif g.side == f.side and mode == 'ally':
        if skill != 'swap':                   # 씻어내기: 누른 아군에게
            commit(f, 'skill', g, skill)
        elif swap_first is None:              # 자리 바꾸기: 첫째를 고르고
            swap_first = g
            sound.sfx('select')
        elif g is swap_first:                 # 같은 아군을 다시 누르면 고른 것을 무른다
            swap_first = None
        else:                                 # 둘째를 고르면 정해진다
            commit(f, 'skill', swap_first, 'swap', g)
    elif g.side == f.side:   # 아군을 누르면 그 유닛의 행동을 고른다 (순서 없이, 고른 유닛도 다시)
        battle_state.select(g)
        cancel()
        sound.sfx('select')


# ---------------------------------------------------------------- 해내기
def begin_run():
    global queue
    queue = battle_state.queue()
    next_action()


def next_action():
    """줄 선 행동을 하나씩 연출한다. 다 끝나면 다음 턴 고르기."""
    while queue:
        planned = queue.pop(0)
        a, why = battle_state.prepare(planned)
        if a:
            if a.get('thawed'):   # 얼음을 깨고 움직인다
                v = view_of(a['actor'])
                popups.append(['얼음 깸', v['x'], v['y'] + 140, 1.0, STATUS_COLORS['freeze']])
                add_fx('shatter', a['actor'])
                sound.sfx('thaw')
            start(a)
            return
        if why:
            v = view_of(planned['actor'])
            frozen = why == battle.STATUS_NAMES['freeze']   # 못 깨서 이번 행동을 못 한다
            blind = why == battle.STATUS_NAMES['blind']     # 눈부셔서 헛친다
            col = STATUS_COLORS['freeze'] if frozen else STATUS_COLORS['blind'] if blind else SOFT
            popups.append([f'{why} | 빗나감' if blind else why, v['x'], v['y'] + 140, 1.0, col])
            if blind:
                add_fx('flash', planned['actor'])
                sound.sfx('miss')
            if frozen:
                v['shake'] = HIT_FLASH
                add_fx('frost', planned['actor'])
                sound.sfx('freeze')
    end_round()


def end_round():
    """턴 끝: 화상·독 피해와 풀 회복을 보여 주고, 그걸로 끝났는지 본다."""
    b = battle_state
    b.end_round()
    for ticks, word, high in ((b.end_burns, '화상', 110), (b.end_poisons, '독', 80)):
        for f, dmg in ticks:   # 화상·독 둘 다면 글씨를 위아래로
            v = view_of(f)
            v['shake'] = HIT_FLASH
            popups.append([f'-{dmg} {word}', v['x'], v['y'] + high, 1.2, STATUS_COLORS['burn' if word == '화상' else 'poison']])
    for f, dmg in b.end_burns + b.end_poisons:
        if f.side == 'enemy' and not f.alive:
            collect(f, view_of(f))
    for p in b.end_fallen:   # 핵이 쓰러져 함께 무너진 부위
        pv = view_of(p)
        popups.append(['붕괴', pv['x'], pv['y'] + 140, 1.2, SOFT])
        collect(p, pv)
    if b.end_sunk:
        sound.sfx('sink')
    for f, n in b.end_grows:   # 풀: 턴 끝마다 자기 회복 (발밑에서 새싹이 돋고 잎이 올라온다)
        v = view_of(f)
        popups.append([f'+{n} 풀', v['x'], v['y'] + 140, 1.2, GROW_COLOR])
        add_fx('grow', f)
    for f, dmg in b.end_poisons:   # 독: 몸에서 거품이 확 튄다
        add_fx('poison', f)
    for f, dmg in b.end_burns:     # 화상: 불꽃이 확 일렁인다
        scorch_fx[f] = SCORCH_SHOW
    if b.end_burns:
        sound.sfx('burn')
    if b.end_poisons:
        sound.sfx('poison')
    if b.end_grows:
        sound.sfx('grow')
    res = battle_state.result()
    if res and not result:
        finish_battle(res)


def start(a):
    global anim
    f, kind = a['actor'], a['kind']
    if kind == 'skill' and (battle_state.self_skill(a['skill']) or battle_state.ally_skill(a['skill'])):
        kind = a['skill']                   # 'taunt' / 'share' / 'cleanse' / 'swap'
    elif kind in ('attack', 'skill'):   # 적에게 쓰는 스킬도 공격과 같은 연출
        if f.side == 'enemy':
            kind = 'enemy'
        elif f.role == 'ranged':
            kind = 'shoot'
        else:
            kind = 'attack'
    dur, hit = {'shoot': (SHOOT_TIME, SHOOT_TIME * SHOOT_HIT), 'move': (MOVE_TIME, 0.0), 'swap': (MOVE_TIME, 0.0),
                'cleanse': (SHARE_TIME, SHARE_TIME * 0.5),
                'defend': (DEFEND_TIME, 0.0), 'taunt': (TAUNT_TIME, 0.0), 'share': (SHARE_TIME, SHARE_TIME * 0.5),
                'charge': (CHARGE_TIME, CHARGE_TIME * 0.5)}.get(kind, (ACT_TIME, HIT_AT))
    anim = {'kind': kind, 'act': a, 'actor': f, 'target': a['target'], 't': 0.0, 'done': False,
            'dur': dur, 'hit': hit, 'later': []}   # later: [때, 할 일] 맞은 뒤 이어지는 것 (불 화상 피해)
    snd = {'attack': 'swing', 'enemy': 'swing', 'shoot': 'shoot', 'move': 'move', 'taunt': 'taunt',
           'charge': 'charge', 'swap': 'move'}.get(kind)   # 맞는 소리·수비 소리는 apply_hit 에서
    if snd:
        sound.sfx(snd)
    if kind == 'swap':   # 두 아군의 칸을 바로 맞바꾸고, 그림은 서로의 자리로 깡충 뛰어 간다
        pair = (a['target'], a['other'])
        anim['froms'] = {x: (view_of(x)['x'], view_of(x)['y']) for x in pair}
        battle_state.execute(a)
        for x in pair:
            v = view_of(x)
            v['x'], v['y'] = spot(x.side, x.slot)
        for x in pair:
            v = view_of(x)
            popups.append(['자리 바꾸기', v['x'], v['y'] + 140, 1.0, SOFT])
        anim['done'] = True
    if kind == 'move':   # 칸은 바로 옮기고, 그림은 깡충 뛰어 따라간다
        v = view_of(f)
        anim['from'] = (v['x'], v['y'])
        battle_state.execute(a)
        v['x'], v['y'] = spot(f.side, f.slot)
        anim['done'] = True


def apply_hit():
    """행동 연출 한가운데: 실제로 피해·치료·수비를 넣고 글씨를 띄운다."""
    a = anim
    av = view_of(a['actor'])
    locked = [c for c in battle_state.enemies if c.core and c.alive and c.locked]
    r = battle_state.execute(a['act'])
    for c in locked:   # 이번에 팔이 다 없어졌다
        if c.alive and not c.locked:
            cv = view_of(c)
            popups.append(['핵 노출', cv['x'], cv['y'] + 200, 1.6, (220, 140, 40)])
            sound.sfx('reveal')
    if r['kind'] == 'defend':
        popups.append(['수비', av['x'], av['y'] + 120, 0.9, GUARD])
        sound.sfx('guard')
        return
    if r['kind'] == 'taunt':
        popups.append(['도발', av['x'], av['y'] + 120, 1.1, TAUNT_COLOR])
        return
    if r['kind'] == 'share':   # 생명 나눔: 내 체력을 깎아 다른 아군 모두를 치료
        av['shake'] = HIT_FLASH
        popups.append([f'-{r["cost"]}  생명 나눔', av['x'], av['y'] + 120, 1.4, (214, 82, 72)])
        for x, amt in r['healed']:
            xv = view_of(x)
            popups.append([f'+{amt}', xv['x'], xv['y'] + 120, 1.4, (70, 150, 100)])
        sound.sfx('support')
        return
    if r['kind'] == 'cleanse':   # 씻어내기: 풀었으면 '씻어냄', 굴림에 졌으면 '실패', 어느 쪽이든 '면역 2턴'
        tv = view_of(r['target'])
        add_fx('splash', r['target'])
        word = '씻어내기 실패' if r['failed'] else '씻어냄' if r['cleared'] else '씻어내기'
        popups.append([word, tv['x'], tv['y'] + 150, 1.3, SOFT if r['failed'] else (70, 150, 100)])
        popups.append([f'면역 {battle.WARD_TURNS}턴', tv['x'], tv['y'] + 120, 1.3, (90, 110, 200)])
        sound.sfx('soak')
        return
    if r['kind'] == 'charge':   # 예고: 다음 턴에 큰 기술
        popups.append([f'{battle.SKILLS[r["skill"]]["name"]} 준비', av['x'], av['y'] + 90, 1.8, WARN])
        return
    if r['kind'] == 'area':   # 범위: 앞줄 모두 / 닿는 상대 모두
        sound.sfx(AREA_SOUND.get(r['skill'], 'hit'))
        for h in r['hits']:
            show_hit(a, h)
            if h.get('scorch_due') and not h['killed']:   # 불 원소 아군의 범위: 맞은 적마다 잠깐 뒤 화상 피해
                f, tgt = a['actor'], h['target']
                a['later'].append([a['t'] + SCORCH_DELAY, lambda f=f, tgt=tgt: do_scorch(f, tgt)])
                a['end'] = max(a.get('end', a['dur']), a['t'] + SCORCH_DELAY + SCORCH_TAIL)
        if r['skill'] != 'splash':   # 물방울 뿌리기는 물방울이 날아가니 따로 안 적는다
            word = '앞줄 전체' if battle.SKILLS[r['skill']]['area'] == 'front' else '전체'
            popups.append([f'{battle.SKILLS[r["skill"]]["name"]}  {word}', av['x'], av['y'] + 90, 1.4, WARN])
        return
    if r.get('miss'):   # 노린 칸이 비었다
        x, y = target_xy(a)
        popups.append(['빗나감', x, y + 110, 1.0, SOFT])
        sound.sfx('miss')
        return
    tv = view_of(a['target'])
    if r['kind'] == 'support':
        if r['cost']:   # 치료에 쓴 잉크는 세이브에서도 빠진다
            for c, n in r['cost'].items():
                save_data.current['ink'][c] -= n
            save_data.save_current()
            popups.append([ink_text(r['cost'], '-'), tv['x'], tv['y'] + 150, 1.4, (90, 110, 200)])
        word = f'+{r["healed"]}  공격력 증가' if r['healed'] else '잉크 부족  공격력 증가' if r['cost'] is None else '공격력 증가'
        popups.append([word, tv['x'], tv['y'] + 120, 1.2, (70, 150, 100)])
        sound.sfx('support')
        return
    show_hit(a, r)
    if r.get('scorch_due') and not r['killed']:   # 불: 잠깐 쉬었다가 화상 피해
        f, tgt = a['actor'], r['target']
        a['later'].append([a['t'] + SCORCH_DELAY, lambda: do_scorch(f, tgt)])
        a['end'] = max(a.get('end', a['dur']), a['t'] + SCORCH_DELAY + SCORCH_TAIL)   # 몸짓(dur)은 그대로, 끝만 늦춘다
    if r.get('chain'):   # 번개 두 번째 징 (옆 칸 적, 없으면 같은 대상): 하늘에서 번개가 꽂히고 옆 적에게 전기가 이어진다
        add_fx('bolt', r['target'])
        if r['chain']['target'] is r['target']:
            add_fx('bolt', r['target'])
        else:
            add_fx('arc', r['target'], to=r['chain']['target'])
            add_fx('bolt', r['chain']['target'])
        sound.sfx('zap')                  # 징징 (두 번 울리는 소리 하나)
        show_hit(a, r['chain'], chain=True)


def show_hit(a, r, chain=False):
    """맞은 유닛을 흔들고 피해·상성·묶임 글씨를 띄운다. 몬스터·부위를 쓰러뜨렸으면 잉크를 받는다.
    chain: 번개 두 번째 징 (피해 글씨를 아래에 '징' 과 함께, 상성 글씨는 첫 번째 것만)."""
    tv = view_of(r['target'])
    tv['shake'] = HIT_FLASH
    if chain:
        popups.append([f'-{r["dmg"]} 징', tv['x'], tv['y'] + 80, 1.1, ZAP_COLOR])
    else:
        popups.append([f'-{r["dmg"]}', tv['x'], tv['y'] + 110, 1.0, (210, 70, 80)])
    if r.get('drained'):   # 흡혈: 친 유닛 머리 위에 회복
        av = view_of(a['actor'])
        popups.append([f'+{r["drained"]}  흡혈', av['x'], av['y'] + 120, 1.2, (70, 150, 100)])
    if a['act'].get('lured') and not chain:
        popups.append(['도발로 끌림', tv['x'], tv['y'] + 170, 1.0, TAUNT_COLOR])
    if r.get('bound'):
        popups.append(['묶임', tv['x'], tv['y'] + 170, 1.2, BIND_COLOR])
    shown = [s for s in r.get('statuses', []) if s != 'bind']
    sts = r.get('statuses', [])
    for s in sts:
        if s in ('weak', 'slow') and 'weak' in sts and 'slow' in sts:
            continue                      # 물 (약화 + 느려짐 같이): 아래 물 소리 하나로
        sound.sfx(s)                      # 'bind' / 'burn' / 'weak' / 'freeze' / 'slow' / 'poison' / 'blind'
    if 'weak' in sts and 'slow' in sts:
        sound.sfx('soak')                 # 물을 뒤집어쓰는 촤 + 똑똑
    if 'weak' in sts or 'slow' in sts:
        add_fx('splash', r['target'])     # 물보라
    if 'freeze' in sts:
        add_fx('frost', r['target'])      # 얼음 가시가 터지며 몸이 얼음에 갇힌다
    if 'poison' in sts:
        add_fx('poison', r['target'])     # 보라 거품이 확 튄다
    if 'blind' in sts:
        add_fx('flash', r['target'])      # 눈앞에서 빛이 번쩍 퍼진다
    for i, s in enumerate(shown):         # 여럿이면 위로 쌓는다 (물: 약화 + 느려짐)
        popups.append([battle.STATUS_NAMES[s], tv['x'], tv['y'] + 200 + 30 * i, 1.2, STATUS_COLORS[s]])
    blocked = r['target'].defending or battle_state.taunting(r['target'])
    sound.sfx('guard' if blocked else 'crit' if r['mul'] > 1 else 'hit')
    if chain:
        pass
    elif blocked:
        popups.append(['방어', tv['x'], tv['y'] + 140, 1.0, GUARD])
    elif r['mul'] > 1:
        popups.append(['상성 유리', tv['x'], tv['y'] + 140, 1.0, (220, 140, 40)])
    elif r['mul'] < 1:
        popups.append(['상성 불리', tv['x'], tv['y'] + 140, 1.0, SOFT])
    if r['target'].side == 'enemy' and r['killed']:
        if 'part' in tv:
            sound.sfx('break')            # 부위가 부서진다
        collect(r['target'], tv)
    for p in r.get('fallen', []):   # 핵이 쓰러져 함께 무너진 부위
        pv = view_of(p)
        popups.append(['붕괴', pv['x'], pv['y'] + 140, 1.2, SOFT])
        collect(p, pv)
    if r.get('sunk'):   # 탑 위 칸들이 내려앉는다 (update_tower 가 떨어뜨린다)
        popups.append(['탑 내려앉음', tv['x'], tv['y'] + 200, 1.4, SOFT])
        sound.sfx('sink')


def fx_anchor(f):
    """원소 연출을 얹을 자리: (발 x, 발 y, 키). 몸이 없는 보스 부위는 부위 가운데쯤."""
    v = view_of(f)
    box = status_box(v)
    if box:
        return box[0], box[1], box[3]
    return v['x'], v['y'] - 50, 110.0


def add_fx(kind, f, to=None):
    """원소 효과가 터지는 순간 연출 하나 (FX_TIME 동안). to: 'arc' 가 이어지는 상대."""
    x, y, h = fx_anchor(f)
    e = {'kind': kind, 'x': x, 'y': y, 'h': h, 't': 0.0, 'seed': len(fx) + f.slot}
    if to is not None:
        e['to'] = fx_anchor(to)
    if kind == 'shatter':   # 얼음 조각: 몸 가운데에서 사방으로 튀었다가 떨어진다
        e['shards'] = [(math.cos(a) * 260, 180 + 160 * math.sin(a) ** 2, a * 3)
                       for a in (i / SHARDS * math.pi * 2 + 0.3 for i in range(SHARDS))]
    fx.append(e)


def draw_fx():
    """원소 효과 순간 연출 (fx): 번개·전기·물보라·얼음 가시·얼음 조각·독 거품·새싹·빛 번쩍(눈부심)."""
    for e in fx:
        k = min(1.0, e['t'] / FX_TIME[e['kind']])
        x, y, h = e['x'], e['y'], e['h']
        mid = y + h * 0.45
        kind = e['kind']
        if kind == 'bolt':   # 하늘에서 꽂힌다: 처음엔 확, 끝에 깜빡이며 사라진다
            img = image('status', f'bolt_{int(e["t"] * 30 + e["seed"]) % BOLT_FRAMES}.png')
            a = 1.0 if k < 0.6 else (1 - k) / 0.4 * (0.6 + 0.4 * math.sin(e['t'] * 90))
            img.opacify(max(0.0, a))
            img.draw(x, mid + img.h / 2 - 6)
            img.opacify(1)
        elif kind == 'arc':   # 두 몸 가운데 사이로 돌리고 늘려 그린다
            tx, ty, th = e['to']
            x0, y0, x1, y1 = x, mid, tx, ty + th * 0.45
            img = image('status', f'arc_{int(e["t"] * 30 + e["seed"]) % BOLT_FRAMES}.png')
            img.opacify(1.0 if k < 0.6 else (1 - k) / 0.4)
            img.composite_draw(math.atan2(y1 - y0, x1 - x0), '', (x0 + x1) / 2, (y0 + y1) / 2,
                               math.hypot(x1 - x0, y1 - y0) + 20, img.h)
            img.opacify(1)
        elif kind == 'splash':   # 물보라: 발밑에서 튀어 오른다
            img = image('status', f'splash_{min(3, int(k * 4))}.png')
            img.opacify(1 - k * 0.6)
            img.draw(x, y + img.h / 2 - 22)
            img.opacify(1)
        elif kind in ('frost', 'poison', 'flash'):   # 몸 가운데에서 톡 커지며 터지고 옅어진다
            img = image('status', {'frost': 'frost.png', 'poison': 'poison_burst.png', 'flash': 'flash.png'}[kind])
            s = (0.5 + 0.7 * (1 - (1 - k) ** 3)) * h / 170
            img.opacify(1 - k ** 2)
            img.composite_draw({'frost': k * 0.4, 'flash': -k * 0.6}.get(kind, 0), '', x, mid, img.w * s, img.h * s)
            img.opacify(1)
        elif kind == 'shatter':   # 얼음 조각이 사방으로 튀었다가 떨어진다
            img = image('status', 'shard.png')
            tt = e['t']
            img.opacify(1 - k)
            for vx, vy, spin in e['shards']:
                img.composite_draw(spin + tt * 9, '', x + vx * tt, mid + vy * tt - 900 * tt * tt, 24, 24)
            img.opacify(1)
        elif kind == 'grow':   # 새싹: 그림을 한 번 넘기고 끝에 옅어진다
            img = image('status', f'grow_{min(GROW_FRAMES - 1, int(k * GROW_FRAMES))}.png')
            img.opacify(1.0 if k < 0.75 else (1 - k) / 0.25)
            img.draw(x, y - 8 * h / 200 + h / 2, h * 0.8, h)
            img.opacify(1)


def do_scorch(f, tgt):
    """불 원소 화상 피해 (첫 피해 SCORCH_DELAY 뒤): 타는 소리, 몸에서 불꽃, 피해 글씨. 쓰러지면 잉크·무너짐까지."""
    r = battle_state.scorch(f, tgt)
    if not r:
        return
    tv = view_of(tgt)
    tv['shake'] = HIT_FLASH
    scorch_fx[tgt] = SCORCH_SHOW
    popups.append([f'-{r["scorch"]} 화상', tv['x'], tv['y'] + 110, 1.2, STATUS_COLORS['burn']])
    sound.sfx('burn')
    if tgt.side == 'enemy' and r['killed']:
        if 'part' in tv:
            sound.sfx('break')
        collect(tgt, tv)
    for p in r['fallen']:
        pv = view_of(p)
        popups.append(['붕괴', pv['x'], pv['y'] + 140, 1.2, SOFT])
        collect(p, pv)
    if r['sunk']:
        popups.append(['탑 내려앉음', tv['x'], tv['y'] + 200, 1.4, SOFT])
        sound.sfx('sink')


def ink_text(ink, sign=''):
    """{색: 양} → '검정 -3  빨강 -1'."""
    return '  '.join(f'{NAMES.get(c, c)} {sign}{n}' for c, n in ink.items() if n)


def collect(enemy, tv):
    """쓰러진 몬스터가 떨어뜨린 잉크를 바로 받고 저장한다 (한 몬스터에 한 번만)."""
    if enemy in collected:
        return
    collected.add(enemy)
    got = stages.add_ink(save_data.current, enemy.ref.get('drop', {}))
    for c, n in got.items():   # 받은 잉크는 이번 전투 지원 치료에도 바로 쓸 수 있다
        battle_state.ink[c] = battle_state.ink.get(c, 0) + n
    for c, n in got.items():
        gained[c] = gained.get(c, 0) + n
    save_data.save_current()
    msg = '  '.join(f'{NAMES.get(c, c)} +{n}' for c, n in got.items())
    if msg:
        popups.append([msg, tv['x'], tv['y'] + 170, 1.4, (90, 110, 200)])
        sound.sfx('ink')


def after_action():
    """행동 하나가 끝나면: 끝났는지 보고, 아니면 다음 행동."""
    res = battle_state.result()
    if res:
        finish_battle(res)
        return
    next_action()


# ---------------------------------------------------------------- 모드
def handle_events():
    global hover, hover_slot, hover_boss
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            if mode:
                cancel()
            else:   # 도망은 도망가기 버튼으로만 (Esc 는 설정)
                open_settings()
                return
        elif event.type == SDL_MOUSEMOTION:
            mx, my = title_mode.to_canvas(event)
            title_mode.move_mouse((mx, my))
            for b in visible_buttons() + [end_button]:
                b.mouse_move(mx, my)
            hover = view_at(mx, my)
            hover_boss = part_under(mx, my)
            f = battle_state.planner() if planning() else None
            hover_slot = slot_at(f, mx, my) if f and mode == 'move' else None
        elif event.type == SDL_MOUSEBUTTONDOWN and t > FADE_IN:
            if event.button == SDL_BUTTON_LEFT:
                mx, my = title_mode.to_canvas(event)
                splashes.append(InkSplash(mx, my))
                click(mx, my)
            elif event.button == SDL_BUTTON_RIGHT:
                cancel()


def update():
    global t, anim, popups, gap
    dt = game_framework.frame_time
    t += dt
    bt = dt * TEMPO * speed()   # 전투 시간: 행동 연출·글씨·흔들림은 속도 버튼만큼 (붓자국·버튼은 그대로)
    for b in visible_buttons() + [end_button]:
        b.update()
    for s in splashes:
        s.update()
    splashes[:] = [s for s in splashes if not s.done][-12:]
    title_mode.trail.update()
    for v in views:
        v['shake'] = max(0.0, v.get('shake', 0.0) - bt)
        if not v['f'].alive:
            v['dead_t'] += bt
    for f in list(scorch_fx):
        scorch_fx[f] -= bt
        if scorch_fx[f] <= 0:
            del scorch_fx[f]
    for e in fx:
        e['t'] += bt
    fx[:] = [e for e in fx if e['t'] < FX_TIME[e['kind']]]
    update_tower(bt)
    for p in popups:
        p[2] += 40 * bt
        p[3] -= bt
    popups = [p for p in popups if p[3] > 0]
    if anim:
        anim['t'] += bt
        if anim['t'] >= anim['hit'] and not anim['done']:
            anim['done'] = True
            apply_hit()
        for job in [j for j in anim['later'] if anim['t'] >= j[0]]:   # 맞은 뒤 이어지는 것 (불 화상 피해)
            anim['later'].remove(job)
            job[1]()
        if anim['t'] >= anim.get('end', anim['dur']):
            anim = None
            gap = ACTION_PAUSE          # 잠깐 쉬었다가 다음 행동
    elif gap > 0:
        gap -= bt
        if gap <= 0:
            after_action()


# ---------------------------------------------------------------- 그리기
def draw_background():
    bg['sky'].draw(W / 2, H / 2)
    bg['far'].draw(W / 2, H / 2 + 80)
    bg['mid'].draw(W / 2, H / 2 + 80)
    bg['ground'].draw(W / 2, 135, W, 270)   # 땅을 넓게: 윗선이 y 240 쯤


def offset(v):
    """행동 연출 중인 전투원: 상대 쪽으로 다가갔다 돌아오기 / 칸 옮기기 / 맞으면 흔들림."""
    dx = dy = 0.0
    if anim and anim['actor'] is v['f'] and anim['kind'] == 'move':
        u = min(1.0, anim['t'] / anim['dur'])
        e = u * u * (3 - 2 * u)
        fx, fy = anim['from']
        dx, dy = (fx - v['x']) * (1 - e), (fy - v['y']) * (1 - e) + math.sin(u * math.pi) * MOVE_HOP
    elif anim and anim['kind'] == 'swap' and v['f'] in anim['froms']:   # 자리 바꾸기: 둘이 서로의 자리로
        u = min(1.0, anim['t'] / anim['dur'])
        e = u * u * (3 - 2 * u)
        fx, fy = anim['froms'][v['f']]
        dx, dy = (fx - v['x']) * (1 - e), (fy - v['y']) * (1 - e) + math.sin(u * math.pi) * MOVE_HOP
    elif anim and anim['actor'] is v['f'] and anim['kind'] in ('taunt', 'share', 'cleanse'):   # 두 번 콩콩
        u = min(1.0, anim['t'] / anim['dur'])
        dy = abs(math.sin(u * math.pi * 2)) * 12
    elif anim and anim['actor'] is v['f'] and anim['kind'] in ('attack', 'enemy') and 'part' not in v:   # 부위는 제자리에서 휘두른다
        tx, ty = target_xy(anim)
        k = math.sin(min(1.0, anim['t'] / anim['dur']) * math.pi) * LUNGE
        dx, dy = (tx - v['x']) * k, (ty - v['y']) * k
    if v.get('shake'):
        dx += math.sin(v['shake'] * 60) * 6
    return dx, dy


def opacity(v):
    """그림이 곧 체력 (PRD 1.4): 한 번이라도 맞으면 바로 반투명해지고, 체력이 줄수록 더 흐려진다.
    맞는 순간에는 잠깐 더 흐려졌다가 돌아오고, 쓰러지면 사라진다."""
    f = v['f']
    if not f.alive:
        return max(0.0, HURT_MIN - v['dead_t'] * 0.5)
    a = stats.hurt_alpha(f.hp / f.max_hp)
    if v.get('shake'):
        a *= 0.45 + 0.55 * (1 - v['shake'] / HIT_FLASH)   # 맞는 순간 확 흐려졌다가 돌아옴
    return a


def hp_bar_color(frac):
    """남은 체력 비율 → 바 색 (넉넉하면 초록, 절반 아래 노랑, 얼마 안 남으면 빨강)."""
    if frac > 0.5:
        return HP_HIGH
    return HP_MID if frac > 0.25 else HP_LOW


def draw_hp_bar(cx, cy, frac):
    """(cx, cy) 를 가운데로 하는 네모 체력바. 테두리 안을 남은 체력만큼 채운다."""
    frac = max(0.0, min(1.0, frac))
    x1, x2 = cx - HP_BAR_W / 2, cx + HP_BAR_W / 2
    y1, y2 = cy - HP_BAR_H / 2, cy + HP_BAR_H / 2
    draw_rectangle(x1, y1, x2, y2, *HP_BACK, filled=True)
    if frac > 0:
        fill_x2 = x1 + 2 + (HP_BAR_W - 4) * frac
        draw_rectangle(x1 + 2, y1 + 2, fill_x2, y2 - 2, *hp_bar_color(frac), filled=True)
    draw_rectangle(x1, y1, x2, y2, *INK, filled=False)


def status_box(v):
    """상태 이상 그림을 겹칠 자리: (발 x, 발 y, 너비, 키). 보스 부위처럼 몸이 없으면 None (글씨로)."""
    if 'part' in v:
        return None
    dx, dy = offset(v)
    x, y = v['x'] + dx, v['y'] + dy
    if v.get('rig'):
        h = v['rig'].h
    elif v.get('img'):
        h = v['img'].h * v['k']
    else:
        return None
    h = max(60.0, h * 1.12)
    return x, y, h * 0.8, h


def body_tint(f, st):
    """상태 이상으로 물든 몸 색: 화상 주황빛, 얼림 푸르스름, 독 보랏빛 (없으면 None)."""
    if 'burn' in st or f in scorch_fx:
        return burn_tint(f)
    if 'freeze' in st:
        return ICE_TINT
    if 'poison' in st:
        return POISON_TINT
    return None


def burn_tint(f):
    """화상 입은 몸: 주황빛으로 물들었다 옅어졌다 (달아오른다)."""
    k = 0.5 + 0.5 * math.sin(t * 6 + f.slot)
    return 255, round(200 - 40 * k), round(170 - 60 * k)


def draw_status(img, box, alpha, squeeze=0.0):
    """상태 이상 그림(도화지 = 유닛 한 명, 아래가 발)을 유닛 크기에 맞춰. 유닛이 흐려져도 알아보게 너무 옅어지지는 않는다."""
    x, y, w, h = box
    img.opacify(max(alpha, 0.75))
    img.draw(x, y - 8 * h / 200 + h / 2, w * (1 - squeeze), h)
    img.opacify(1)


def draw_fighter(v):
    f = v['f']
    a = opacity(v)
    if a <= 0:
        return
    dx, dy = offset(v)
    x, y = v['x'] + dx, v['y'] + dy
    if 'part' not in v:   # 부위 그림은 draw_boss 가 먼저 다 그린다 (여기서는 체력바·글씨만)
        bg['shadow'].draw(x, y - 2, 90, 16)
    actor = battle_state.planner() if planning() else None
    if 'part' in v:   # 보스 부위는 발밑 원이 없다 (보스 전체 아래 원 하나, draw_boss)
        pass
    elif f is actor or (hover is v and valid_pick(actor, v)):
        image('draw', 'spot_on.png').draw(x, y)
    elif actor and mode == 'attack' and valid_pick(actor, v):   # 칠 수 있는 적
        image('draw', 'spot.png').draw(x, y)
    box = status_box(v)
    st = f.statuses(battle_state.round) if box else []
    if box and f.alive and 'bind' in st:   # 묶임: 덩굴 뒤 반쪽은 유닛 뒤에
        draw_status(image('status', 'bind_back.png'), box, a)
    if 'part' in v:
        pass
    elif 'rig' in v:
        if v['rig']:
            tint = body_tint(f, st)
            if anim and anim['actor'] is f and anim['kind'] in ('attack', 'shoot'):
                v['rig'].draw(x, y, anim['kind'], min(1.0, anim['t'] / anim['dur']), a, tint)
            else:
                v['rig'].draw(x, y, 'idle', t * 2 + f.slot, a, tint)
    else:
        img, k = v['img'], v['k']
        tint = body_tint(f, st)
        if tint:
            SDL_SetTextureColorMod(img.texture, *tint)
        img.opacify(a)
        img.composite_draw(0.04 * math.sin(t * 2 + f.slot), '', x, y + img.h * k / 2 + 3 * math.sin(t * 2.4 + f.slot),
                           img.w * k, img.h * k)
        img.opacify(1)
        if tint:
            SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    if box and f.alive and 'bind' in st:   # 앞 반쪽은 유닛 앞에 (조였다 풀었다)
        draw_status(image('status', 'bind_front.png'), box, a, squeeze=0.03 * math.sin(t * 4 + f.slot))
    if box and f.alive and ('weak' in st or 'slow' in st):   # 물: 머리 위 비구름에서 물방울, 발밑 물웅덩이
        frame = int(t * SOAK_FPS + f.slot) % SOAK_FRAMES
        draw_status(image('status', f'soak_{frame}.png'), box, a)
    if box and f.alive and 'poison' in st:   # 독: 보라 거품이 보글보글 올라온다
        frame = int(t * POISON_FPS + f.slot) % POISON_FRAMES
        draw_status(image('status', f'poison_{frame}.png'), box, a)
    if box and f.alive and ('burn' in st or f in scorch_fx):   # 화상: 몸에서 불꽃이 일렁인다 (불 원소 화상 피해 때도 잠깐)
        frame = int(t * BURN_FPS + f.slot) % BURN_FRAMES
        draw_status(image('status', f'burn_{frame}.png'), box, a)
    if box and f.alive and 'freeze' in st:   # 얼림: 몸이 비치는 얼음 덩어리에 갇혔다
        img = image('status', 'ice.png')
        img.opacify(ICE_ALPHA * max(a, 0.75))
        x0, y0, w0, h0 = box
        img.draw(x0, y0 - 8 * h0 / 200 + h0 / 2, w0, h0)
        img.opacify(1)
    if 'rig' in v:   # 우리 유닛: 체력바 왼쪽에 역할 마크 (유닛이 흐려져도 마크·글씨는 또렷하게)
        unit_cards.draw_mark(f.role, x - HP_BAR_W / 2 - 18, y - 18, 30)
    if f.alive:
        draw_hp_bar(x, y - 18, f.hp / f.max_hp)
        right = x + HP_BAR_W / 2 + 8            # 체력바 오른쪽: 원소 마크, 그 옆에 잠김
        if f.element:
            unit_cards.draw_element(f.element, right + ELEM_MARK / 2, y - 18, ELEM_MARK)
            right += ELEM_MARK + 4
        if f.locked:
            text.draw('잠김', right, y - 18, 18, INK, 'l')


def draw_labels(v):
    """머리 위 글씨: 이름, 그 위에 고르는 중 ▼ / 고른 행동, 그 위에 상태 (모든 그림을 그린 뒤라 가려지지 않는다)."""
    f = v['f']
    a = opacity(v)
    if a <= 0:
        return
    dx, dy = offset(v)
    x, y = v['x'] + dx, v['y'] + dy
    actor = battle_state.planner() if planning() else None
    head = head_y(v) + dy
    if f.alive:   # 상태: 힘 모으는 중(예고) / 도발·수비 + 상태 이상
        if f.charging:
            text.draw(f'{battle.SKILLS[f.charging]["name"]} 준비 중', x, head + 58 + 3 * math.sin(t * 8), 20, WARN, 'c')
        else:
            words, col = [], None
            if battle_state.taunting(f):
                words, col = ['도발 중'], TAUNT_COLOR
            elif f.defending:
                words, col = ['수비 중'], GUARD
            for s in f.statuses(battle_state.round):
                if s in DRAWN_STATUSES and status_box(v):   # 묶임·화상은 그림으로 (draw_fighter)
                    continue
                stack = len(getattr(f, s)) if s in ('burn', 'poison') else 0   # 겹쳐 걸린 수
                words.append(f'{battle.STATUS_NAMES[s]} {stack}' if stack > 1 else battle.STATUS_NAMES[s])
                col = col or STATUS_COLORS[s]
            for sk in f.skills:   # 다시 쓸 때까지 기다리는 스킬
                wait = battle_state.cooldown(f, sk) if f.side == 'ally' else 0
                if wait:
                    words.append(f'{battle.SKILLS[sk]["name"]} {wait}턴')
                    col = col or SOFT
            if words:
                text.draw(' | '.join(words), x, head + 56, 18, col, 'c')
    if f.alive:   # 이름: 머리 위 (보스 부위는 체력바 바로 위). 고르는 동안 아군은 옆에 고른 행동 / 행동 전
        name = v['name']
        if f.side == 'ally' and planning():
            p = battle_state.plans.get(f)
            name += ' | ' + (plan_text(p) if p else '행동 전')
        text.draw(name, x, head + 12, 18, INK if f.side == 'ally' else ENEMY_NAME, 'c')
    if f is actor:
        text.draw('▼', x, head + 36 + 4 * math.sin(t * 5), 24, (214, 160, 52), 'c')
    if hover is v and f.alive:
        text.draw(f'빠르기 {f.speed}', x, y - 40, 16, SOFT, 'c')
        if actor and mode == 'support' and f.side == 'ally':   # 지원: 채울 체력과 드는 잉크
            cost = battle_state.support_cost(actor, f)
            heal = battle_state.support_heal(actor, f)
            word = f'+{heal} | {ink_text(cost)}' if cost else '치료 없음 | 공격력 증가'
            text.draw(word, x, y - 62, 18, (70, 150, 100) if battle_state.afford(cost) else WARN, 'c')
        why = miss_reason(actor, f, skill) if 'part' in v and actor and mode == 'attack' else ''
        if why:   # 가리킨 부위를 못 치면 까닭
            text.draw(why, x, y - 62, 18, WARN, 'c')


def head_y(v):
    """그림 꼭대기 y (이름·고른 행동·상태 글씨를 이 위로 쌓는다). 보스 부위는 체력바 바로 위."""
    if 'part' in v:
        return v['y'] - 10
    if v.get('behind'):   # 보스 뒤에 선 적(7-7 남자): 머리 위는 창문, 발은 검은 신발이라 체력바 아래 밝은 바닥에
        return v['y'] - 62
    if v.get('rig'):
        return v['y'] + v['rig'].h
    if v.get('img'):   # 그림 위쪽 빈칸(pad)은 빼고 (7-7 남자는 모자 위가 비어 있다)
        return v['y'] + (v['img'].h - v.get('pad', 0)) * v['k'] + 4
    return v['y'] + 100


def top_pad(*parts):
    """그림 위쪽의 빈 줄 수 (PIL 좌표, 그림이 처음 나오는 줄)."""
    w, h, data = mask(*parts, grow=0)
    return next((r for r in range(h) if any(data[r * w:(r + 1) * w])), 0)


def swing(u):
    """부위 휘두르기 각도 (u: 0 → 1): 뒤로 젖혔다가 맞는 순간 앞으로 내리치고 돌아온다."""
    def ease(k):
        return k * k * (3 - 2 * k)
    if u < 0.4:
        return -0.32 * ease(u / 0.4)
    if u < 0.55:
        return -0.32 + 0.56 * ease((u - 0.4) / 0.15)
    return 0.24 * (1 - ease(min(1.0, (u - 0.55) / 0.45)))


def part_angle(v):
    """부위가 어깨를 축으로 돈 각도 (라디안, 반시계). 숨쉬듯 살랑이다가 칠 때 휘두르고, 맞으면 떨린다."""
    f = v['f']
    if f.core:
        return 0.0
    if charging(f):   # 힘을 모으며 부르르
        return 0.05 * math.sin(t * 40) * (TOWER_SWAY if f.stack is not None else 1)
    wing = f.reach == 'far'
    a = 0.07 * math.sin(t * 3.2) if wing else 0.035 * math.sin(t * 1.8 + v['z'])
    if anim and anim['actor'] is f and anim['kind'] == 'enemy':
        u = min(1.0, anim['t'] / anim['dur'])
        a += 0.3 * math.sin(u * math.pi * 4) * (1 - u) if wing else swing(u)   # 날개는 퍼덕퍼덕
    if v.get('shake'):
        a += 0.06 * math.sin(v['shake'] * 60)
    if f.stack is not None:   # 탑 칸: 발밑을 축으로 기우뚱 (뒤로 젖혔다가 앞으로 박치기)
        a *= TOWER_SWAY
    return a


def charging(f):
    """힘을 모으는 중이거나 지금 힘 모으기 연출 중."""
    return bool(f.charging) or bool(anim and anim['actor'] is f and anim['kind'] == 'charge')


def part_scale(v):
    """몸통(핵)은 돌지 않는 대신 부풀었다 줄어든다: 힘을 모을 때 두근두근, 터뜨릴 때 크게 한 번."""
    f = v['f']
    if not f.core:
        return 1.0
    k = 1.0
    if charging(f):
        k += 0.035 * (1 + math.sin(t * 9))
    if anim and anim['actor'] is f and anim['kind'] == 'enemy':
        k += 0.12 * math.sin(min(1.0, anim['t'] / anim['dur']) * math.pi)
    return k


def part_frame(v):
    """부위 그림을 그릴 자리: (가운데 x, y, 각도, 크기). 그리기와 누르는 곳(part_under)이 같이 쓴다."""
    bob = 4 * math.sin(t * 1.6)
    cx, cy = part_xy(v, v['layer'].w / 2, v['layer'].h / 2)   # 도화지 가운데 (배율·내려앉음 포함)
    cy += bob
    if v['f'].core and v.get('shake'):
        cx += math.sin(v['shake'] * 60) * 6
    a = part_angle(v)
    if a:   # 가운데를 축 둘레로 돌린 자리에 같은 각도로 그리면 축을 중심으로 돈다
        px, py = part_xy(v, *v['part']['pivot'])
        py += bob
        dx, dy = cx - px, cy - py
        cx, cy = px + dx * math.cos(a) - dy * math.sin(a), py + dx * math.sin(a) + dy * math.cos(a)
    return cx, cy, a, part_scale(v) * boss_scale(v)


def draw_part(v, alpha, img=None, tint=None):
    """부위 보스의 한 부위: 도화지 가운데를 BOSS_AT 에 두고, 어깨(pivot)를 축으로 돌려 그린다.
    img 를 주면 그 그림(빛 테두리)을 부위와 똑같은 자리·각도로 그린다."""
    img = img or v['layer']
    cx, cy, a, k = part_frame(v)
    img.opacify(alpha)
    if tint:   # 노란 빛 테두리에 색을 곱해 다른 색으로 (SDL color mod)
        SDL_SetTextureColorMod(img.texture, *tint)
    img.composite_draw(a, '', cx, cy, img.w * k, img.h * k)
    if tint:
        SDL_SetTextureColorMod(img.texture, 255, 255, 255)
    img.opacify(1)


def bottom_piece(parts):
    """탑 날개를 단 칸: 살아 있는 칸 중 지금 맨 아래 (없으면 None)."""
    return min((v for v in parts if 'wings' in v and v['f'].alive), key=lambda v: battle_state.level(v['f']),
               default=None)


def boss_foot(parts):
    """보스 몸통(핵) 발밑 화면 자리: 몸통 그림 맨 아래 가운데. 몸통이 없는 보스(탑)는 None."""
    core = next((v for v in parts if v['f'].core), None)
    if not core:
        return None
    if 'foot' not in core:   # 몸통 그림 아래쪽 띠(FOOT_BAND)의 가운데 (도화지 좌표, 한 번만 찾는다)
        w, h, data = core['mask']   # 맨 아래 한 줄만 보면 다리 하나(거북 발톱)에 쏠린다
        y = next(y for y in range(h - 1, -1, -1) if any(data[y * w:(y + 1) * w]))
        xs = [x for yy in range(max(0, y - FOOT_BAND), y + 1) for x in range(w) if data[yy * w + x]]
        core['foot'] = ((min(xs) + max(xs)) / 2, y - MASK_GROW)
    return part_xy(core, *core['foot'])


def draw_boss():
    """부위 보스: 그림자 하나, 그 위에 부위 그림을 뒤 부위부터 (체력바·글씨는 다 그린 뒤 draw_fighter 가)."""
    parts = sorted((v for v in views if 'part' in v), key=lambda v: v['z'])
    if not parts:
        return
    tower = any(v['f'].stack is not None for v in parts)
    if tower:   # 탑: 밑동 아래 좁은 그림자
        gx, gy, gw = BOSS_AT[0], BOSS_AT[1] - parts[0]['layer'].h / 2 + 18, 170 * boss_scale(parts[0])
    else:
        gx, gy, gw = BOSS_AT[0] + 10, BOSS_GROUND, 260 * boss_scale(parts[0])
    bg['shadow'].draw(gx, gy, gw, gw * 0.13)
    picked = picked_part()
    actor = battle_state.planner() if planning() else None
    if actor and any(valid_pick(actor, v) for v in parts if v['f'].alive):   # 보스 전체 발밑에 원 하나
        on = (mode is None and hover_boss) or (mode == 'attack' and picked and valid_pick(actor, picked))
        if on or mode == 'attack':   # 가리키면 노란 원, 공격 고르는 중이면 옅은 원
            spot_img = image('draw', 'spot_on.png' if on else 'spot.png')
            sx, sy = boss_foot(parts) or (gx, gy)
            sy += FOOT_BACK   # 발밑보다 조금 뒤(위)로: 원이 발 앞으로 튀어나오지 않게
            k = gw * 1.15 / spot_img.w
            sx += (spot_img.w / 2 - SPOT_MID[bool(on)]) * k   # 원 그림이 도화지 가운데에서 비껴 있는 만큼 (크게 늘리면 티가 난다)
            spot_img.draw(sx, sy, spot_img.w * k, spot_img.h * k)
    glow = 0.0
    if picked:   # 칠 수 있는 부위는 노랗게 두근두근, 못 치는 부위(잠김·사거리 밖)는 빨갛게
        glow = 0.65 + 0.35 * math.sin(t * 7)
    bottom = bottom_piece(parts)
    if bottom:   # 탑 날개: 늘 지금 맨 아래 칸이 달고 있다 (그 칸 뒤에)
        draw_part(bottom, opacity(bottom), bottom['wings'])
    if actor and mode is None and hover_boss and 'attack' in battle_state.kinds(actor):
        # 행동 고르는 중 보스를 가리키면 보스 전체 바깥 윤곽이 노랗게 (누르면 공격 선택).
        # 빛을 모든 부위 그림보다 먼저 깔아서, 부위끼리 맞닿은 안쪽은 부위 그림에 가려지고 바깥 둘레만 남는다
        whole = 0.65 + 0.35 * math.sin(t * 7)
        for v in parts:
            if v['f'].alive:
                draw_part(v, whole, v['glow'])
    for v in parts:
        a = opacity(v)
        if a > 0:
            f = v['f']
            draw_part(v, a, None, body_tint(f, f.statuses(battle_state.round)) if f.alive else None)
        if v is picked:   # 가리키는 부위: 노란 빛 테두리가 두근두근 (앞 부위에 가려지는 곳은 가려진다)
            draw_part(v, glow, v['glow'], None if valid_pick(actor, v) else NO_HIT_TINT)


def draw_splash():
    """물방울 뿌리기: 날개 끝에서 닿는 아군마다 물방울이 솟았다가 떨어진다 (맞는 순간까지)."""
    if not anim or anim['kind'] != 'enemy' or anim['done']:
        return
    act = anim['act']
    if act['kind'] != 'skill' or not battle_state.area(act['skill']):
        return
    u = min(1.0, anim['t'] / anim['hit'])
    sx, sy = part_xy(view_of(anim['actor']), *SPLASH_FROM)
    drop = image('common', 'ink_drop_blue.png')
    for f in battle_state.targets(anim['actor'], act['skill']):
        tx, ty = aim_point(view_of(f))
        drop.draw(sx + (tx - sx) * u, sy + (ty - sy) * u + 120 * 4 * u * (1 - u), 30, 30)


def plan_text(p):
    word, f, tgt = PLAN_WORDS[p['kind']], p['actor'], p['target']
    if p.get('held'):   # 덩굴에 묶여 이번 턴 쉰다
        return battle.STATUS_NAMES['bind']
    if p['kind'] == 'move':
        if tgt // 3 != f.slot // 3:
            return '뒤로 이동' if tgt >= 3 else '앞으로 이동'
        return '위로 이동' if tgt < f.slot else '아래로 이동'
    if p['kind'] == 'skill':
        return battle.SKILLS[p['skill']]['name']
    if p['kind'] == 'charge':
        return battle.SKILLS[p['skill']]['name'] + ' 준비'
    return word


def draw_move_spots():
    """이동 고르기: 갈 수 있는 빈칸을 밝힌다."""
    f = battle_state.planner() if planning() else None
    if not f or mode != 'move':
        return
    for s, x, y in move_spots(f):
        image('draw', 'spot_on.png' if s == hover_slot else 'spot.png').draw(x, y)


def target_xy(a):
    """행동이 향하는 발 자리: 대상 유닛, 없으면 노린 칸 (공격이 빈칸으로)."""
    t = a['target']
    if t is not None:
        v = view_of(t)
        return v['x'], v['y']
    act = a.get('act', a)
    return spot(battle_state.foe_side(act['actor']), act['cell'])


def aim_point(v):
    """화살이 꽂힐 자리: 몸 가운데쯤 (부위는 누르는 곳 가운데)."""
    if 'part' in v:
        x1, y1, x2, y2 = part_box(v)
        return (x1 + x2) / 2, (y1 + y2) / 2
    if v.get('img'):
        return v['x'], v['y'] + v['img'].h * v['k'] * 0.45
    return v['x'], v['y'] + 60


def draw_arrow():
    """원딜이 놓은 화살: 활 자리에서 적에게 살짝 솟았다가 꽂힌다."""
    if not anim or anim['kind'] != 'shoot' or anim['done']:
        return
    u = (anim['t'] / anim['dur'] - unit_rig.SHOOT_RELEASE) / (SHOOT_HIT - unit_rig.SHOOT_RELEASE)
    if u < 0:
        return
    u = min(1.0, u)
    av = view_of(anim['actor'])
    rig = av.get('rig')
    sx, sy, _ = rig.arrow_launch(av['x'], av['y']) if rig else (av['x'] + 30, av['y'] + 60, 0.0)
    act = anim['act']
    if act['kind'] == 'skill' and battle_state.area(act['skill']):   # 흩뿌리기: 닿는 적마다 한 발씩
        aims = [aim_point(view_of(x)) for x in battle_state.area_targets(anim['actor'], act['skill'])]
    elif anim['target'] is not None:
        aims = [aim_point(view_of(anim['target']))]
    else:   # 빈칸으로 날아간다
        tx, ty = target_xy(anim)
        aims = [(tx, ty + 60)]
    piece = rig.arrow() if rig else None
    for tx, ty in aims:
        x = sx + (tx - sx) * u
        y = sy + (ty - sy) * u + ARROW_ARC * 4 * u * (1 - u)
        heading = math.atan2((ty - sy) + ARROW_ARC * 4 * (1 - 2 * u), tx - sx)
        if piece:
            piece['tex'].composite_draw(piece['angle'] + heading, '', round(x), round(y), piece['tex'].w, piece['tex'].h)
        else:   # 화살을 안 그렸으면 잉크 방울이 날아간다
            image('common', 'ink_drop_blue.png').draw(x, y, 24, 24)


def draw_hud():
    st = stages.stage(stage_id)
    text.draw(f'{stage_id}  {st["name"]}', 40, 680, 30, INK)
    text.draw(f'{battle_state.round}번째 턴', 40, 646, 22, SOFT)
    boss = next((e.ref for e in battle_state.enemies if e.boss and e.ref.get('boss_name')), None)
    if boss:   # 보스 이름: 오른쪽 위
        text.draw(boss['boss_name'], W - 40, 680, 32, ENEMY_NAME, 'r')
        text.draw('최종보스' if st.get('final') else '중간보스', W - 40, 646, 20, SOFT, 'r')
    if result:
        return
    f = battle_state.planner() if planning() else None
    if f:
        name = label(view_of(f))
        boss = any(e.boss for e in battle_state.alive('enemy'))
        attack = '공격 부위 선택' if boss else '공격 대상 선택' + ('' if f.reach == 'far' else ' (가까운 앞줄)')
        pick = ('씻어내기 대상 선택' if skill != 'swap' else '바꿀 아군 선택' if swap_first is None
                else '바꿀 아군 하나 더 선택')
        msg = f'{name} | ' + {'move': '이동할 칸 선택', 'skill': '스킬 선택', 'attack': attack,
                              'support': '지원 대상 선택', 'ally': pick}.get(mode, '행동 선택')
        if mode == 'support':   # 지원 치료에 쓸 수 있는 남은 잉크
            text.draw('남은 잉크  ' + (ink_text(battle_state.ink) or '없음'), W / 2, 646, 20, (90, 110, 200), 'c')
        warn = next((e for e in battle_state.alive('enemy') if e.charging), None)
        if warn and mode != 'support':   # 예고: 다음에 큰 기술이 온다
            text.draw(f'다음 턴  {view_of(warn)["name"]} | {battle.SKILLS[warn.charging]["name"]}  (수비 시 피해 감소)',
                      W / 2, 646, 20, WARN, 'c')
    elif battle_state.phase == 'run' and anim:
        act = anim['act']
        word = battle.SKILLS[act['skill']]['name'] if act['kind'] == 'skill' else PLAN_WORDS.get(act['kind'], '')
        if act['kind'] == 'charge':
            word = battle.SKILLS[act['skill']]['name'] + ' 준비'
        msg = f'{label(view_of(anim["actor"]))} {word}!'
    else:
        msg = ''
    text.draw(msg, W / 2, 680, 28, INK, 'c')


def draw_result():
    if not result:
        return
    fade = image('common', 'fade.png')
    fade.opacify(0.35)
    fade.draw(W / 2, H / 2, W, H)
    fade.opacify(1)
    image('world', 'result.png').draw(W / 2, 400)
    if result == 'win':
        text.draw('승리', W / 2, 470, 44, INK, 'c')
    else:
        text.draw('패배', W / 2, 470, 44, INK, 'c')
    got = '  |  '.join(f'{NAMES.get(c, c)} +{n}' for c, n in gained.items())
    text.draw('스테이지 보상', W / 2, 424, 22, SOFT, 'c')
    text.draw(got or '없음', W / 2, 392, 28, INK, 'c')
    if reward:
        bonus = '  |  '.join(f'{NAMES.get(c, c)} +{n}' for c, n in reward.items())
        text.draw(f'첫 클리어 보너스  {bonus}', W / 2, 356, 22, (220, 140, 40), 'c')
    end_button.draw()


def draw():
    clear_canvas()
    draw_scene()
    title_mode.draw_cursor()
    update_canvas()


def draw_scene():
    """전투 화면 (커서 빼고). 위에 설정 창이 떠도 뒤에 이대로 보인다."""
    draw_background()
    draw_move_spots()
    for v in views:   # 보스 뒤에 서는 적 (7-7 남자)
        if v.get('behind'):
            draw_fighter(v)
    draw_boss()
    for v in sorted(views, key=lambda v: -v['y']):   # 먼 줄(위)부터
        if not v.get('behind'):
            draw_fighter(v)
    for v in views:
        draw_labels(v)
    draw_fx()
    draw_arrow()
    draw_splash()
    for msg, x, y, left, col in popups:
        text.draw(msg, x, y, 30, col, 'c', alpha=min(1.0, left * 2))
    draw_hud()
    for b in visible_buttons():
        b.draw()
        if getattr(b, 'skill', None):
            text.draw(skill_name(b.skill), b.x, b.y, 26, INK, 'c')
        elif b is bottom_buttons['speed']:
            text.draw(speed_text(), b.x, b.y, 26, INK, 'c')
    draw_result()
    for s in splashes:
        s.draw()
    if t < FADE_IN:
        f = image('common', 'fade.png')
        f.opacify(1 - t / FADE_IN)
        f.draw(W / 2, H / 2, W, H)
        f.opacify(1)
