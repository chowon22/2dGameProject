"""준비 화면. 세이브를 고르면 로딩 화면을 거쳐 여기로 온다 (save_data.current).

- 옆에서 본 수채화 들판이 층마다 다른 빠르기로 흘러가고 (먼 언덕은 느리게, 땅은 빠르게),
  검은 잉크통을 안은 소년이 왼쪽에서 달려 들어와 오른쪽을 향해 계속 달린다 (3프레임 달리기)
- 왼쪽 위: 지금 가진 잉크 (검정·빨강·초록·파랑, 섞은 노랑·청록·자홍)
- 아래 버튼: 유닛 추가하기 / 잉크 섞기 / 내 유닛 / 출발하기! — 아직 만들지 않은 기능은 '곧 만들어요' 쪽지
- 내 유닛 화면에서 필드에 놓은 유닛들이 같은 자리 그대로 소년 뒤를 따라 걷는다 (party_view)
- 출발하기!: 월드 고르기(world_mode) → 스테이지 → 출전 준비 → 전투
- 유닛 추가하기: 그 위에 유닛 그리기 화면(draw_mode)을 띄운다
- 잉크 섞기: 그 위에 잉크 섞기 화면(mix_mode)을 띄운다 — 두 잉크를 섞어 노랑·청록·자홍을 만든다
- 내 유닛: 그 위에 내 유닛 화면(units_mode)을 띄운다 — 가진 잉크 안에서 데리고 갈 유닛을 고른다
- 설정: 그 위에 설정 창(settings_mode)을 띄운다 (배경음·효과음 크기 등)
- 원소: 그 위에 원소 안내 창(guide_mode)을 띄운다 (상성·원소 효과·상태 이상)
- 타이틀로 / ESC: 저장하고 타이틀로. 나갈 때(창 닫기 포함) 저장한다
"""
from pico2d import (clear_canvas, update_canvas, get_events, hide_cursor,
                    SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_BUTTON_LEFT, SDLK_ESCAPE)

import game_framework
import painter
import save_data
import stages
import text
import ui_color
import party_view
import title_mode
from assets import exists, image
from title_effects import InkSplash
from ui_button import Button

W, H = 1280, 720
GROUND = 160            # 땅 윗선 (pico y). tools/gen_prepare.py 의 GROUND_Y(PIL 560) 와 같은 자리
BOY_X = 400             # 소년이 달려와 멈추는(제자리 달리기) x
BOY_FEET = 176 - 89     # 스프라이트 가운데에서 발바닥까지 (tools/slice_boy_run.py 출력, 123x178 을 1:1 로 그림)
ENTER_TIME = 1.6        # 왼쪽 밖에서 BOY_X 까지 달려 들어오는 시간
RUN_FPS = 12
RUN_FRAMES = 8         # boy_run_0..7: 달리기 한 바퀴
# 층마다 흘러가는 빠르기 (px/초). 멀수록 느리다
SPEED = {'far': 14, 'mid': 60, 'ground': 170}
FADE_IN = 0.6
TOAST_TIME = 1.8
INK = (86, 68, 106)
INK_COLORS = painter.COLORS
HUD_W, HUD_GAP = 740, 88   # 잉크 쪽지 폭, 잉크 사이 간격 (잉크 여덟 가지)
IMAGES = ['sky', 'far', 'mid', 'ground'] + [f'boy_run_{i}' for i in range(RUN_FRAMES)] + ['shadow', 'hud', 'toast'] + \
    [f'ink_{c}' for c in INK_COLORS]

layers = {}
boys = []
buttons = []
splashes = []
fade = shadow = hud = toast_img = None
ink_icons = {}
t = 0.0
scroll = 0.0
toast = None    # (글씨, 남은 시간)


def preload():
    """로딩 화면이 머무는 동안 미리 읽어 둔다 (assets 가 한 번 읽은 이미지는 다시 읽지 않는다)."""
    for name in IMAGES:
        image('prepare', name + '.png')


def soon(name):
    def show():
        global toast
        toast = (f'{name} | 준비 중', TOAST_TIME)
    return show


def add_unit():
    import draw_mode   # draw_mode 가 이 모듈을 불러 쓰므로 여기서 늦게 부른다
    game_framework.push_mode(draw_mode)


def mix_ink():
    import mix_mode   # mix_mode 가 이 모듈을 불러 쓰므로 여기서 늦게 부른다
    game_framework.push_mode(mix_mode)


def my_units():
    import units_mode   # units_mode 가 이 모듈을 불러 쓰므로 여기서 늦게 부른다
    game_framework.push_mode(units_mode)


def depart():
    import world_mode   # world_mode 가 이 모듈을 불러 쓰므로 여기서 늦게 부른다
    game_framework.push_mode(world_mode)


def open_guide():
    import guide_mode   # 원소 안내 창은 쓸 때 부른다
    game_framework.push_mode(guide_mode)


def open_settings():
    import settings_mode   # 설정 창은 쓸 때 부른다
    game_framework.push_mode(settings_mode)


def back_to_title():
    game_framework.change_mode(title_mode)


def episode_layers():
    """지금 에피에 맞는 배경 층 (stages.current_world). 그 에피 전투 배경(tools/gen_battle_bg.py, 에피 0 은 흑백 숲),
    흘러가는 층은 이음매 없는 *_tile.png. 그림이 없거나 세이브가 없으면 준비 화면 배경."""
    w = stages.current_world(save_data.current) if save_data.current else 0
    out = {}
    for name in ('sky', 'far', 'mid', 'ground'):
        mine = f'w{w}_{name}.png' if name == 'sky' else f'w{w}_{name}_tile.png'
        out[name] = image('battle', mine) if exists('battle', mine) else image('prepare', name + '.png')
    return out


def init():
    global layers, boys, buttons, splashes, fade, shadow, hud, toast_img, ink_icons, t, scroll, toast
    layers = episode_layers()
    boys = [image('prepare', f'boy_run_{i}.png') for i in range(RUN_FRAMES)]
    shadow = image('prepare', 'shadow.png')
    hud = image('prepare', 'hud.png')
    toast_img = image('prepare', 'toast.png')
    ink_icons = {c: image('prepare', f'ink_{c}.png') for c in INK_COLORS}
    fade = image('common', 'fade.png')
    gap = 272
    x0 = W / 2 - gap * 1.5
    buttons = [Button(x0 + gap * i, 62, f'button_{name}.png', f'button_{name}_hover.png', action, 0.4 * i, 'prepare')
               for i, (name, action) in enumerate((('add_unit', add_unit), ('mix', mix_ink),
                                                   ('units', my_units), ('depart', depart)))]
    buttons.append(Button(W - 112, H - 52, 'button_back.png', 'button_back_hover.png', back_to_title, 1.3, 'prepare'))
    buttons.append(Button(W - 292, H - 52, 'button_settings.png', 'button_settings_hover.png', open_settings, 1.7,
                          'common'))
    buttons.append(Button(W - 452, H - 52, 'button_guide.png', 'button_guide_hover.png', open_guide, 2.1, 'guide'))
    splashes = []
    t = scroll = 0.0
    toast = None
    hide_cursor()
    title_mode.move_mouse(title_mode.mouse)


def finish():
    save_data.save_current()


def pause():
    for b in buttons:
        b.hovered = False


def resume():
    pass


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            back_to_title()
            return
        elif event.type == SDL_MOUSEMOTION:
            title_mode.move_mouse(title_mode.to_canvas(event))
            for b in buttons:
                b.mouse_move(*title_mode.mouse)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            mx, my = title_mode.to_canvas(event)
            if t > FADE_IN and any(b.click(mx, my) for b in buttons):
                return
            splashes.append(InkSplash(mx, my))


def update():
    global t, scroll, toast, splashes
    dt = game_framework.frame_time
    t += dt
    scroll += dt
    for b in buttons:
        b.update()
    for s in splashes:
        s.update()
    splashes = [s for s in splashes if not s.done][-12:]
    title_mode.trail.update()
    if toast:
        toast = (toast[0], toast[1] - dt) if toast[1] > dt else None


def boy_x():
    k = min(1.0, t / ENTER_TIME)
    k = 1 - (1 - k) ** 2   # 달려 들어오다가 제자리 달리기로 자연스럽게
    return -120 + (BOY_X + 120) * k


def draw_layer(name, y):
    """가로로 이어지는 층을 두 장 붙여 그린다 (왼쪽으로 흘러간다 = 소년은 오른쪽으로 달린다)."""
    img = layers[name]
    off = (scroll * SPEED[name]) % img.w
    for i in range(2):
        img.draw(img.w / 2 - off + img.w * i, y)


def draw_boy():
    frame = int(t * RUN_FPS) % RUN_FRAMES
    x = boy_x()
    shadow.draw(x + 2, GROUND - 2, shadow.w * 0.55, shadow.h * 0.6)
    img = boys[frame]
    img.draw(round(x), GROUND - 4 + BOY_FEET)   # 1:1 로


def draw_hud():
    ui_color.draw(hud, 'draw', HUD_W / 2 + 14, 646, HUD_W, hud.h)   # 가진 색 잉크만큼 흑백 ↔ 컬러   # 잉크 여덟 가지가 들어가게 옆으로 늘린다
    # 남은 잉크: 내 유닛에 놓은 유닛들에 드는 만큼 빠져 있다 (빼면 돌아온다)
    ink = save_data.ink_left(save_data.current) if save_data.current else {c: 0 for c in INK_COLORS}
    for i, c in enumerate(INK_COLORS):
        x = 62 + i * HUD_GAP
        ink_icons[c].draw(x, 648, 34, 39)
        text.draw(str(ink.get(c, 0)), x + 22, 646, 26, INK)


def draw_toast():
    if not toast:
        return
    msg, left = toast
    a = min(1.0, left / 0.4, (TOAST_TIME - left) / 0.15)
    ui_color.draw(toast_img, 'draw', W / 2, 470, alpha=a)
    text.draw(msg, W / 2, 472, 30, INK, 'c', alpha=a)


def draw_scene():
    """배경 층과 소년 (유닛 그리기 화면이 떠 있을 때 뒤에 깔기도 한다)."""
    layers['sky'].draw(W / 2, H / 2)
    draw_layer('far', H / 2)
    draw_layer('mid', H / 2)
    draw_layer('ground', layers['ground'].h / 2)
    party_view.draw(t, boy_x(), GROUND - 4, shadow)   # 내 유닛이 소년 뒤를 따라 걷는다
    draw_boy()


def draw():
    clear_canvas()
    draw_scene()
    for b in buttons:
        b.draw()
    draw_hud()
    for s in splashes:
        s.draw()
    draw_toast()
    if t < FADE_IN:
        fade.opacify(1 - t / FADE_IN)
        fade.draw(W / 2, H / 2, W, H)
        fade.opacify(1)
    title_mode.draw_cursor()
    update_canvas()
