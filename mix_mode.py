"""잉크 섞기 화면. 준비 화면의 '잉크 섞기' 를 누르면 그 위에 뜬다 (push_mode).

- 위: 섞을 잉크 쪽지 셋 — 빨강 + 초록 → 노랑(번개), 초록 + 파랑 → 청록(얼음), 빨강 + 파랑 → 자홍(독) (PRD 5장).
  재료가 없는 쪽지는 흐리게
- 가운데: 그릇. 고른 두 잉크가 따로 담겨 있다
- 아래: 섞을 양 (-10 / -1 / +1 / +10 / 최대, 마우스 휠). 재료 두 잉크를 양만큼씩 써서 섞은 잉크를 양만큼 만든다 (1 + 1 → 1).
  내 유닛에 놓은 유닛에 드는 잉크는 쓸 수 없다 (save_data.max_mix)
- 왼쪽: 남은 잉크
- 섞기: 젓기 미니게임. 그릇 위를 누른 채 한 방향으로 빙빙 돌리면 두 색이 소용돌이치며 섞인다.
  거꾸로 돌리면 덜 섞인다. 양이 많을수록 더 많이 저어야 한다.
  오른쪽 속도 막대의 초록 칸(알맞은 빠르기)을 지키며 저은 비율로 등급이 정해지고, 등급만큼 잉크를 더 주거나 덜 준다
  (완벽 x1.3 / 좋음 x1.15 / 보통 x1 / 아쉬움 x0.75). 너무 빠르면 물감이 튀어 넘친다.
  다 섞이면 잉크가 바뀌고 다시 고르기로
- 닫기, ESC 닫기 (젓는 중에 ESC 는 그만두기 — 잉크는 그대로)
"""
import math

from pico2d import (clear_canvas, update_canvas, draw_rectangle, SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEMOTION,
                    SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_BUTTON_LEFT, SDLK_ESCAPE)
from sdl2 import SDL_MOUSEWHEEL, SDL_SetTextureColorMod

import game_framework
import name_field
import painter
import prepare_mode
import save_data
import sound
import stat_view
import stats
import text
import title_mode
from assets import image
from title_effects import InkSplash, sparkle_burst
from ui_button import Button

W, H = 1280, 720
INK = prepare_mode.INK
SOFT = (150, 128, 170)
TOAST_TIME = 1.8
FADE_IN = 0.18

RECIPES = tuple(painter.MIXES)                 # 섞은 잉크들 (쪽지 순서)
CARD_Y, CARD_GAP, CARD_X0 = 548, 340, 300      # 쪽지 줄
BOWL_X, BOWL_Y = 640, 342                      # 그릇 입구 가운데 (tools/gen_mix.py BOWL_TOP)
BOWL_RX, BOWL_RY = 150, 46
BOWL_IMG_DY = 125 - 70                         # 그릇 이미지 가운데 = 입구 가운데보다 이만큼 아래 (이미지 h 250, 입구 y 70)
AMOUNT_Y = 92                                  # 양 줄
INK_X, INK_TOP, INK_STEP = 66, 400, 40         # 왼쪽 남은 잉크
SWIRL_DOTS = 34                                # 소용돌이 팔 하나를 이루는 물감 점 수 (두 색이 팔 하나씩)
STIR_MIN_R, STIR_MAX_R = 18, BOWL_RX + 60      # 그릇 가운데에서 이만큼 사이를 돌려야 저어진다
DONE_TIME = 1.4                                # 다 섞인 뒤 고르기로 돌아갈 때까지
SPEED_LO, SPEED_HI, SPEED_MAX = 1.0, 2.0, 3.0  # 알맞은 젓기 빠르기 (초당 바퀴), 속도 막대 끝
GRADES = ((0.85, '완벽', 1.3), (0.6, '좋음', 1.15), (0.35, '보통', 1.0), (0.0, '아쉬움', 0.75))   # 잘 저은 비율 이상 → 등급, 배율
METER_X, METER_Y, METER_W = 1010, 330, 220     # 속도 막대 (왼쪽 끝, 가운데 y, 폭)
SPILL_GAP = 0.22                               # 너무 빠르면 이 간격으로 물감이 튄다


def turns_needed(n):
    """양 n 을 섞는 데 저어야 하는 바퀴 수."""
    return min(8.0, 3.0 + n / 50)


recipe = RECIPES[0]
amount = 0
phase = 'pick'          # 'pick' 고르기 / 'stir' 젓기 / 'done' 다 섞임
stir = 0.0              # 저은 각도 합 (한 방향 +, 반대 방향 -)
stir_angle = None       # 누른 채 마지막 마우스 각도
stirring = False
done_t = 0.0
swirl = 0.0             # 소용돌이가 도는 각도 (화면용)
speed = 0.0             # 지금 젓는 빠르기 (초당 바퀴, 부드럽게)
last_stir = 0.0         # 직전 프레임의 stir
good = total = 0.0      # 앞으로 저은 각도 중 알맞은 빠르기로 저은 각도 / 전체
spill_t = 0.0
made = 0                # 이번에 만든 잉크 (등급 배율을 곱한 양)
buttons = []
amount_buttons = []
mix_button = None
toast = None
t = 0.0
splashes = []
twinkles = []


def data():
    return save_data.current


def card_x(i):
    return CARD_X0 + CARD_GAP * i


def say(msg, snd='deny'):
    global toast
    toast = (msg, TOAST_TIME)
    if snd:
        sound.sfx(snd)


def max_amount():
    return save_data.max_mix(data(), recipe) if data() else 0


def set_amount(n):
    global amount
    amount = max(0, min(n, max_amount()))


def pick_recipe(color):
    global recipe
    if phase != 'pick':
        return
    if color != recipe:
        sound.sfx('select')
    recipe = color
    set_amount(amount or 10)


def quality():
    """알맞은 빠르기로 저은 비율 (아직 안 저었으면 1)."""
    return good / total if total else 1.0


def grade(q=None):
    """(등급 이름, 배율)."""
    q = quality() if q is None else q
    return next((name, mul) for need, name, mul in GRADES if q >= need)


def yield_of(n, q=None):
    """양 n 을 이 등급으로 섞으면 받는 잉크 (적어도 1)."""
    return max(1, round(n * grade(q)[1])) if n else 0


def progress():
    return min(1.0, abs(stir) / (2 * math.pi * turns_needed(amount))) if amount else 0.0


# ---------------------------------------------------------------- 행동
def start_stir():
    global phase, stir, stir_angle, stirring
    if amount <= 0:
        say('잉크 부족' if max_amount() == 0 else '양 선택')
        return
    global speed, last_stir, good, total
    phase = 'stir'
    stir, stir_angle, stirring = 0.0, None, False
    speed = last_stir = good = total = 0.0
    sound.sfx('confirm')


def finish_stir():
    global phase, done_t, made
    made = yield_of(amount)
    if not save_data.mix_ink(data(), recipe, amount, made):   # 그새 잉크가 바뀌었으면
        phase = 'pick'
        say('잉크 부족')
        return
    phase, done_t = 'done', 0.0
    sound.sfx('win' if grade()[1] > 1 else 'splash')   # 결과는 그릇 아래 글씨로
    for k in range(5):
        a = k / 5 * 2 * math.pi
        splash(BOWL_X + math.cos(a) * BOWL_RX * 0.8, BOWL_Y + math.sin(a) * BOWL_RY + 40)
    twinkles.extend(sparkle_burst(BOWL_X, BOWL_Y + 30, count=10))


def splash(x, y):
    """섞은 잉크 색 물감이 톡 튄다."""
    s = InkSplash(x, y)
    s.image = image('common', f'ink_splat_{recipe}_{int(x) % 2}.png')
    splashes.append(s)


def cancel_stir():
    global phase, stirring
    phase, stirring = 'pick', False
    say('섞기 취소', 'undo')


def close():
    game_framework.pop_mode()


def stir_at(mx, my):
    """누른 채 움직인 자리로 젓기: 그릇 가운데를 도는 각도만큼 (입구가 납작한 타원이라 세로를 늘려서 잰다)."""
    global stir, stir_angle
    dx, dy = mx - BOWL_X, (my - BOWL_Y) * BOWL_RX / BOWL_RY
    if not STIR_MIN_R <= math.hypot(dx, dy) <= STIR_MAX_R:
        stir_angle = None   # 그릇 밖·한가운데는 끊는다
        return
    a = math.atan2(dy, dx)
    if stir_angle is not None:
        d = (a - stir_angle + math.pi) % (2 * math.pi) - math.pi
        stir += d
        if abs(d) > 0.02:
            sound.sfx('brush', 0.35)
    stir_angle = a


# ---------------------------------------------------------------- 모드
def init():
    global buttons, amount_buttons, mix_button, recipe, amount, phase, stirring, toast, t, swirl
    buttons = [Button(1150, 70, 'button_close.png', 'button_close_hover.png', close, 0.4, 'draw')]
    mix_button = Button(1130, 170, 'button_mix.png', 'button_mix_hover.png', start_stir, 0.8, 'mix')
    mix_button.sound = None   # 섞기 시작하면 confirm, 못 하면 deny
    steps = (('minus10', -10, 410), ('minus1', -1, 505), ('plus1', 1, 775), ('plus10', 10, 870))
    amount_buttons = [Button(x, AMOUNT_Y, f'button_{n}.png', f'button_{n}_hover.png',
                             (lambda d=d: set_amount(amount + d)), 0.3 * i, 'mix') for i, (n, d, x) in enumerate(steps)]
    amount_buttons.append(Button(990, AMOUNT_Y, 'button_max.png', 'button_max_hover.png',
                                 lambda: set_amount(max_amount()), 1.5, 'mix'))
    # 처음엔 만들 수 있는 첫 잉크
    recipe = next((c for c in RECIPES if data() and save_data.max_mix(data(), c) > 0), RECIPES[0])
    amount = 0
    set_amount(10)
    phase, stirring = 'pick', False
    toast = None
    t = swirl = 0.0
    splashes[:] = [InkSplash(*title_mode.mouse)]
    twinkles.clear()
    title_mode.move_mouse(title_mode.mouse)


def finish():
    save_data.save_current()


def pause():
    for b in all_buttons():
        b.hovered = False


def resume():
    pass


def all_buttons():
    return buttons + ([mix_button] + amount_buttons if phase == 'pick' else [])


def press_down(mx, my):
    global stirring, stir_angle
    if phase == 'stir':
        if any(b.click(mx, my) for b in buttons):
            return
        stirring, stir_angle = True, None
        stir_at(mx, my)
        return
    if phase != 'pick' or any(b.click(mx, my) for b in all_buttons()):
        return
    for i, c in enumerate(RECIPES):
        if abs(mx - card_x(i)) <= 150 and abs(my - CARD_Y) <= 56:
            pick_recipe(c)
            return


def handle_events():
    global stirring, stir_angle
    for event in name_field.get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            if phase == 'stir':
                cancel_stir()
            else:
                close()
                return
        elif event.type == SDL_MOUSEMOTION:
            mx, my = title_mode.to_canvas(event)
            title_mode.move_mouse((mx, my))
            for b in all_buttons():
                b.mouse_move(mx, my)
            if phase == 'stir' and stirring:
                stir_at(mx, my)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            if t > FADE_IN:
                mx, my = title_mode.to_canvas(event)
                if phase != 'stir':
                    splashes.append(InkSplash(mx, my))
                press_down(mx, my)
        elif event.type == SDL_MOUSEBUTTONUP and event.button == SDL_BUTTON_LEFT:
            stirring, stir_angle = False, None
        elif event.type == SDL_MOUSEWHEEL and phase == 'pick':
            set_amount(amount + event.y)


def update():
    global t, toast, swirl, phase, done_t, speed, last_stir, good, total, spill_t
    dt = game_framework.frame_time
    t += dt
    for b in all_buttons():
        b.update()
    for s in splashes:
        s.update()
    splashes[:] = [s for s in splashes if not s.done][-12:]
    for tw in twinkles:
        tw.update()
    twinkles[:] = [tw for tw in twinkles if not tw.done]
    title_mode.trail.update()
    if toast:
        toast = (toast[0], toast[1] - dt) if toast[1] > dt else None
    if phase == 'stir':
        swirl += (stir - swirl) * min(1.0, dt * 8)   # 저은 만큼 소용돌이가 따라 돈다
        d, last_stir = stir - last_stir, stir
        now = abs(d) / (2 * math.pi) / dt if dt > 0 else 0.0
        speed += (now - speed) * min(1.0, dt * 6)
        if d and stir * d > 0:   # 앞으로 저은 만큼만 등급에 넣는다 (거꾸로는 덜 섞일 뿐)
            total += abs(d)
            if SPEED_LO <= speed <= SPEED_HI:
                good += abs(d)
        spill_t -= dt
        if speed > SPEED_HI and spill_t <= 0:   # 너무 빠르면 물감이 넘쳐 튄다
            spill_t = SPILL_GAP
            a = swirl % (2 * math.pi)
            splash(BOWL_X + math.cos(a) * (BOWL_RX + 20), BOWL_Y + math.sin(a) * (BOWL_RY + 14))
            sound.sfx('drop', 0.5)
        if progress() >= 1:
            finish_stir()
    elif phase == 'done':
        swirl += dt * 1.2
        done_t += dt
        if done_t >= DONE_TIME:
            phase = 'pick'
            set_amount(amount)
    else:
        swirl += dt * 0.3


# ---------------------------------------------------------------- 그리기
def lerp(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def tinted(img, rgb, x, y, w=None, h=None, alpha=1.0, rot=0.0):
    SDL_SetTextureColorMod(img.texture, *rgb)
    img.opacify(alpha)
    img.composite_draw(rot, '', x, y, w or img.w, h or img.h)
    img.opacify(1)
    SDL_SetTextureColorMod(img.texture, 255, 255, 255)


def draw_ink_icon(color, x, y, w=34, h=40, alpha=1.0):
    icon = image('prepare', f'ink_{color}.png')
    icon.opacify(alpha)
    icon.draw(x, y, w, h)
    icon.opacify(1)


def draw_cards():
    for i, c in enumerate(RECIPES):
        x = card_x(i)
        a, b = painter.MIXES[c]
        can = data() is not None and save_data.max_mix(data(), c) > 0
        alpha = 1.0 if can or c == recipe else 0.45
        if phase != 'pick' and c != recipe:
            alpha = 0.3
        img = image('mix', 'recipe_on.png' if c == recipe else 'recipe.png')
        img.opacify(alpha)
        img.draw(x, CARD_Y)
        img.opacify(1)
        y = CARD_Y + 14
        draw_ink_icon(a, x - 108, y, alpha=alpha)
        text.draw('+', x - 74, y - 2, 26, INK, 'c', alpha=alpha)
        draw_ink_icon(b, x - 40, y, alpha=alpha)
        text.draw('→', x + 6, y - 2, 26, INK, 'c', alpha=alpha)
        draw_ink_icon(c, x + 52, y + (3 if c == recipe else 0), 40, 46, alpha=alpha)
        text.draw(painter.NAMES[c], x + 80, y + 6, 22, INK, alpha=alpha)
        text.draw(stats.ELEMENT_NAMES[stats.ELEMENT_OF[c]], x + 80, y - 18, 18, SOFT, alpha=alpha)
        text.draw(f'최대 {save_data.max_mix(data(), c) if data() else 0}', x, CARD_Y - 38, 18, SOFT, 'c', alpha=alpha)


def draw_bowl():
    a, b = (painter.RGB[c] for c in painter.MIXES[recipe])
    goal = painter.RGB[recipe]
    k = 1.0 if phase == 'done' else (progress() if phase == 'stir' else 0.0)
    liquid = image('mix', 'liquid.png')
    full = amount > 0 or phase != 'pick'
    start = lerp(lerp(a, b, 0.5), (252, 246, 236), 0.62)   # 아직 안 섞인 물: 두 색 반반을 아주 옅게 (크림빛)
    base = lerp(start, goal, k ** 0.7) if full else (236, 230, 240)
    bowl = image('mix', 'bowl.png')
    bowl.draw(BOWL_X, BOWL_Y - BOWL_IMG_DY)
    tinted(liquid, base, BOWL_X, BOWL_Y, liquid.w - 10, liquid.h - 6, 0.95 if full else 0.6)
    if full:
        draw_swirl(a, b, goal, k)
    if phase == 'stir':
        ring = image('mix', 'ring.png')
        ring.opacify(0.35 + 0.25 * math.sin(t * 4) if not stirring else 0.2)
        ring.draw(BOWL_X, BOWL_Y)
        ring.opacify(1)


def draw_swirl(a, b, goal, k):
    """두 색이 가운데에서 바깥으로 감기는 소용돌이 팔 둘 (부드러운 점을 이어 그린 띠).
    그릇 입구처럼 납작하게 눌러 그리고, 섞일수록 더 감기며 색이 같아지고 옅어진다."""
    dot = image('mix', 'dot.png')
    twist = 2.4 + 3.0 * k
    alpha = 0.55 * (1 - k) + 0.06   # 점이 겹쳐 진해지므로 하나는 옅게
    for arm, col in enumerate((a, b)):
        col = lerp(col, goal, k)
        for i in range(SWIRL_DOTS):
            u = i / (SWIRL_DOTS - 1)                      # 0 가운데 → 1 바깥
            r = 0.1 + 0.72 * u
            ang = swirl + arm * math.pi + u * twist
            size = 16 + 22 * math.sin(math.pi * (0.15 + 0.7 * u))   # 띠 가운데가 굵고 양 끝은 가늘게
            tinted(dot, col, BOWL_X + math.cos(ang) * BOWL_RX * r, BOWL_Y + math.sin(ang) * BOWL_RY * r,
                   size, size * BOWL_RY / BOWL_RX * 1.5, alpha)


def draw_amount():
    if phase == 'pick':
        for btn in amount_buttons:
            btn.draw(1.0 if max_amount() else 0.4)
        text.draw(str(amount), 640, AMOUNT_Y + 6, 44, INK, 'c')
        text.draw('양', 640, AMOUNT_Y - 30, 18, SOFT, 'c')
        mix_button.draw(1.0 if amount else 0.4)
    a, b = painter.MIXES[recipe]
    n = amount
    line = f'{painter.NAMES[a]} -{n}  |  {painter.NAMES[b]} -{n}   →   {painter.NAMES[recipe]} +{yield_of(n, 0)}~{yield_of(n, 1)}'
    if phase == 'stir':
        p = progress()
        text.draw('그릇 위를 누른 채 빙빙 젓기', 640, 140, 24, INK, 'c')
        stat_view._bar(440, 106, 400, p, painter.RGB[recipe])
        text.draw(f'{round(p * 100)}%', 856, 105, 20, SOFT)
        line = f'{painter.NAMES[a]} -{n}  |  {painter.NAMES[b]} -{n}   →   {painter.NAMES[recipe]} +{yield_of(n)}'
        text.draw(line, 640, 72, 20, SOFT, 'c')
        text.draw('ESC: 그만두기', 640, 34, 18, SOFT, 'c')
        draw_meter()
    elif phase == 'done':
        text.draw(f'{grade()[0]}  |  {painter.NAMES[recipe]} +{made}', 640, 112, 34, INK, 'c')
    elif n:
        text.draw(line, 640, 140, 20, SOFT, 'c')


def draw_meter():
    """속도 막대: 초록 칸이 알맞은 빠르기, 세로 금이 지금 빠르기. 아래에 지금까지의 등급."""
    x0, y, w = METER_X, METER_Y, METER_W
    text.draw('속도', x0, y + 34, 22, INK)
    draw_rectangle(x0, y - 10, x0 + w, y + 10, 236, 230, 240, filled=True)
    zx0, zx1 = x0 + w * SPEED_LO / SPEED_MAX, x0 + w * SPEED_HI / SPEED_MAX
    draw_rectangle(zx0, y - 10, zx1, y + 10, 150, 210, 160, filled=True)
    draw_rectangle(x0, y - 10, x0 + w, y + 10, *SOFT)
    mx = x0 + w * min(speed, SPEED_MAX) / SPEED_MAX
    col = (70, 150, 100) if SPEED_LO <= speed <= SPEED_HI else (200, 80, 90)
    draw_rectangle(mx - 3, y - 16, mx + 3, y + 16, *col, filled=True)
    word = '느림' if speed < SPEED_LO else ('빠름' if speed > SPEED_HI else '좋음')
    text.draw(word, x0 + w, y + 34, 20, col, 'r')
    name, mul = grade()
    text.draw(f'{name}  x{mul:g}', x0 + w / 2, y - 44, 26, INK, 'c')
    text.draw(f'잘 저은 비율 {round(quality() * 100)}%', x0 + w / 2, y - 76, 18, SOFT, 'c')


def draw_ink():
    if not data():
        return
    left = save_data.ink_left(data())
    text.draw('남은 잉크', 46, INK_TOP + 40, 22, SOFT)
    for i, c in enumerate(painter.COLORS):
        y = INK_TOP - INK_STEP * i
        used = phase == 'pick' and amount and c in painter.MIXES[recipe]
        draw_ink_icon(c, INK_X, y, 28, 33, 1.0 if left.get(c, 0) > 0 else 0.35)
        text.draw(str(left.get(c, 0)), INK_X + 22, y - 2, 24, INK)
        if used:
            text.draw(f'-{amount}', INK_X + 80, y - 3, 18, (200, 80, 90))
        elif phase == 'pick' and amount and c == recipe:
            text.draw(f'+{amount}', INK_X + 80, y - 3, 18, (70, 150, 100))


def draw_toast():
    if not toast:
        return
    msg, left = toast
    a = min(1.0, left / 0.4, (TOAST_TIME - left) / 0.15)
    img = image('prepare', 'toast.png')
    img.opacify(a)
    img.draw(W / 2, 470)
    img.opacify(1)
    text.draw(msg, W / 2, 472, 28, INK, 'c', alpha=a)


def draw():
    clear_canvas()
    prepare_mode.draw_scene()
    image('draw', 'panel.png').draw(W / 2, H / 2, W - 16, H - 12)
    text.draw('잉크 섞기', 46, 652, 30, INK)
    draw_cards()
    draw_ink()
    draw_bowl()
    draw_amount()
    for b in buttons:
        b.draw()
    for s in splashes:
        s.draw()
    for tw in twinkles:
        tw.draw()
    draw_toast()
    if t < FADE_IN:
        fade = image('common', 'fade.png')
        fade.opacify(0.5 * (1 - t / FADE_IN))
        fade.draw(W / 2, H / 2, W, H)
        fade.opacify(1)
    title_mode.draw_cursor()
    update_canvas()
