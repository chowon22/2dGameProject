"""엔딩 컷씬: 7-7 최종보스를 처음 이기고 결과 창을 닫으면 한 번 보여 준다 (PRD 2.5 엔딩).

도입 컷씬(cutscene_mode)과 같은 동화책 넘기기: 컷마다 아래 쪽지에 한 문장씩 손글씨가 써진다.
1. 화실: 잉크통 지킴이가 쓰러지고, 남자가 내민 손에서 컬러 잉크통이 소년에게 돌아온다
2. 남자 곁의 회색 그림자 같은 딸 (생김새는 그리지 않는다). 남자는 딸을 살리려 흰색이 필요했다
3. 소년이 모은 색을 잉크통에 붓자 흰색 한 방울이 맺히고, 그 한 방울로 딸에게 색이 돌아온다
4. 흑백 세상이 잉크통에서부터 한꺼번에 수채화처럼 물든다
5. 다 물든 세상, '끝'

- 클릭 / Space / Enter: 글씨를 마저 쓰거나 다음 문장·다음 컷, ESC: 건너뛰기
- 끝나면(건너뛰어도) 세이브에 본 것으로 적고 타이틀로
그림: image/ending (tools/gen_ending.py), 남자·잉크통·소년·물들이기는 도입 컷씬과 같은 그림.
"""
import math
import random

from pico2d import (clear_canvas, update_canvas, get_events, hide_cursor,
                    SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_BUTTON_LEFT,
                    SDLK_ESCAPE, SDLK_SPACE, SDLK_RETURN)

import cutscene_mode as cs
import game_framework
import save_data
import sound
import text
import title_mode
from assets import image
from cutscene_mode import Cut, Drop, Spark, burst, clamp01, ease_out, ease_in_out, pop, draw_alpha, draw_boy, draw_bottle

W, H, CX = cs.W, cs.H, cs.CX
FADE = cs.FADE
FLOOR = 240                 # 화실 바닥선 (workshop.png PIL y 480)
BOY_X = 380
MAN_X = 924                 # 남자 가운데 (왼쪽을 보도록 뒤집어 그린다)
MAN_SCALE = 0.8
GIRL_X = 1212               # 딸 그림자 가운데 (책 더미 오른쪽 빈 바닥)
COLORS = ('red', 'green', 'blue')


def man_pos():
    y = FLOOR - 6 + cs.NightCut.FEET * MAN_SCALE
    return MAN_X, y


def man_hand():
    """뒤집어 그린 남자의 내민 손 (도입 컷씬 NightCut.HAND 를 좌우로)."""
    x, y = man_pos()
    return x - cs.NightCut.HAND[0] * MAN_SCALE, y + cs.NightCut.HAND[1] * MAN_SCALE


def draw_man(bow=0.0):
    """bow: 고개 숙여 주저앉는 정도 (0~1), 조금 낮아지고 앞으로 기운다."""
    x, y = man_pos()
    w, h = cs.man_img.w * MAN_SCALE, cs.man_img.h * MAN_SCALE
    bottom = y - h / 2                  # 발바닥은 그대로 두고 위만 낮춘다
    h2 = h - 28 * bow
    cs.man_img.composite_draw(-0.04 * bow, 'h', x - 6 * bow, bottom + h2 / 2, w, h2)


def draw_girl(warm=0.0, alpha=1.0, t=0.0):
    """딸: 흐릿한 회색 그림자. warm 만큼 색이 돌아온 그림자로 바뀐다. 그림자는 숨 쉬듯 일렁인다."""
    y = FLOOR - 4 + (girl.h / 2 - 10)
    sway = math.sin(t * 1.6) * 2 * (1 - warm)
    draw_alpha(girl, alpha * (1 - warm) * (0.85 + 0.15 * math.sin(t * 2.3)), GIRL_X + sway, y)
    draw_alpha(girl_warm, alpha * warm, GIRL_X, y)


def girl_center():
    return GIRL_X, FLOOR + 120


# ---------------------------------------------------------------- 컷
class ReturnCut(Cut):
    """1. 화실. 소년이 달려 들어오고, 남자가 내민 손의 잉크통이 소년 머리 위로 날아온다."""
    lines = ('잉크통 지킴이가 쓰러지고, 화실에 고요가 찾아왔어요.',
             '소년은 마침내 컬러 잉크통을 되찾았어요.')
    ARRIVE = 2.0
    FLY = 1.4

    def __init__(self):
        super().__init__()
        self.flew = None

    def on_step(self, step):
        if step == 1:
            self.flew = self.t

    def bottle_pos(self):
        hx, hy = man_hand()
        start = (hx, hy + cs.bottle.h * 0.45 / 2)
        end = (BOY_X + 10, FLOOR + 290)
        k = 0.0 if self.flew is None else ease_in_out((self.t - self.flew) / self.FLY)
        arc = math.sin(math.pi * k) * 90
        return start[0] + (end[0] - start[0]) * k, start[1] + (end[1] - start[1]) * k + arc, 0.45 + 0.1 * k, k

    def update(self, dt):
        before = self.flew is not None and self.t - self.flew < self.FLY
        super().update(dt)
        if before and self.t - self.flew >= self.FLY:
            x, y, _, _ = self.bottle_pos()
            self.effects += burst(x, y, 14, speed=(80, 200))
            sound.sfx('confirm')

    def draw(self):
        workshop.draw(CX, H / 2)
        draw_man()
        x = -90 + (BOY_X + 90) * ease_out(self.t / self.ARRIVE) ** 0.8
        running = self.t < self.ARRIVE * 0.92
        bx, by, s, k = self.bottle_pos()
        lift = abs(math.sin((self.t - self.flew - self.FLY) * math.pi / 0.43)) * 16 \
            if self.flew is not None and 0 < self.t - self.flew - self.FLY < 1.3 else 0.0
        draw_boy(self.t, x, ground=FLOOR, frame=None if running else 1, lift=lift)
        draw_bottle(self.t, bx, by, s, glow=0.5 + 0.3 * k, float_k=k)
        self.draw_effects()


class DaughterCut(Cut):
    """2. 남자 곁에 회색 그림자 같은 아이가 나타난다. 남자는 고개를 숙인다."""
    lines = ('남자 곁에는, 회색 그림자처럼 흐려진 아이가 있었어요.',
             '"딸을 살리고 싶었단다. 그러려면 흰색이 필요했어."')

    def draw(self):
        workshop.draw(CX, H / 2)
        draw_dark_tint(0.25)
        bow = 0.0 if self.step == 0 else ease_in_out(self.st / 1.2)
        draw_girl(alpha=ease_out(self.t / 2.2), t=self.t)
        draw_man(bow)
        draw_boy(self.t, BOY_X, ground=FLOOR, frame=1)
        draw_bottle(self.t, BOY_X + 10, FLOOR + 290, 0.55, glow=0.6)
        self.draw_effects()


class WhiteCut(Cut):
    """3. 소년이 모은 색을 잉크통에 붓자 흰색 한 방울이 맺히고, 아이에게 떨어져 색이 돌아온다."""
    lines = ('소년은 여정에서 모은 색을 잉크통에 모두 부었어요.',
             '빨강, 초록, 파랑이 섞여… 흰색 한 방울이 맺혔어요.',
             '흰색 한 방울이면 충분했어요. 아이에게 색이 돌아왔어요.')
    BOTTLE_AT = (760, 470)
    FALL = 1.3

    def __init__(self):
        super().__init__()
        self.next_drop = 0.0
        self.landed = None

    def drop_pos(self):
        bx, by = self.BOTTLE_AT
        if self.step < 2:
            return bx, by - 70
        gx, gy = girl_center()
        k = ease_in_out(self.st / self.FALL)
        return bx + (gx - bx) * k, by - 70 + (gy + 40 - (by - 70)) * k + math.sin(math.pi * k) * 60   # 살짝 위로 포물선

    def on_step(self, step):
        if step == 1:
            self.effects += burst(self.BOTTLE_AT[0], self.BOTTLE_AT[1] - 70, 12, speed=(60, 160))
            sound.sfx('ink')

    def update(self, dt):
        super().update(dt)
        if self.step == 0 and self.t >= self.next_drop:   # 소년 쪽에서 색 방울이 잉크통으로 빨려 든다
            self.next_drop = self.t + 0.14
            self.effects.append(Drop(random.choice(COLORS), BOY_X + random.uniform(-80, 80),
                                     FLOOR + random.uniform(40, 220), lambda: self.BOTTLE_AT,
                                     random.uniform(0.9, 1.3), random.choice((-1, 1)) * 1.4, 32))
        if self.step == 2 and self.landed is None and self.st >= self.FALL:
            self.landed = self.t
            self.effects += burst(*girl_center(), 22, speed=(80, 260), size=(14, 26), life=(0.7, 1.2))
            sound.sfx('reveal')

    def draw(self):
        workshop.draw(CX, H / 2)
        draw_dark_tint(0.25 * (1 - self.warm()))
        draw_girl(warm=self.warm(), t=self.t)
        draw_man(1.0 - 0.6 * self.warm())
        draw_boy(self.t, BOY_X, ground=FLOOR, frame=1)
        draw_bottle(self.t, *self.BOTTLE_AT, 0.62, glow=0.8)
        if self.step >= 1 and self.landed is None:
            x, y = self.drop_pos()
            s = pop(self.st / 0.5) if self.step == 1 else 1.0
            draw_alpha(cs.bottle_glow, 0.5, x, y, 120 * s, 120 * s)
            draw_alpha(white_drop, 1.0, x, y, white_drop.w * s * 0.8, white_drop.h * s * 0.8)
        self.draw_effects()

    def warm(self):
        return 0.0 if self.landed is None else ease_out((self.t - self.landed) / 2.0)


class DyeCut(Cut):
    """4. 흑백 세상이 잉크통에서부터 한꺼번에 수채화처럼 물든다 (도입 컷씬·타이틀과 같은 물들이기)."""
    lines = ('소년은 잉크통의 색을 세상에 돌려주었어요.',
             '흑백이던 세상이, 한꺼번에 수채화처럼 물들었어요.')
    DYE_TIME = 4.0

    def __init__(self):
        super().__init__()
        self.dyed = None

    def on_step(self, step):
        if step == 1:
            self.dyed = self.t
            self.effects += burst(*cs.BOTTLE, 18, speed=(100, 260))

    def draw(self):
        cs.bg_gray.draw(CX, H / 2)
        if self.dyed is not None:
            cs.draw_dye(cs.dye_day, (self.t - self.dyed) / self.DYE_TIME)
        draw_bottle(self.t, *cs.BOTTLE, glow=0.6 if self.dyed is None else 0.9)
        lift = abs(math.sin(self.t * math.pi / 0.5)) * 14 if self.dyed is not None else 0.0
        draw_boy(self.t, 400, frame=1, lift=lift)
        self.draw_effects()


class EndCut(Cut):
    """5. 다 물든 세상에서 소년이 뛰놀고, 마지막 문장 뒤 '끝'."""
    lines = ('그리고 다시, 알록달록한 하루하루가 시작되었답니다.',)

    def __init__(self):
        super().__init__()
        self.next_spark = 0.0

    def update(self, dt):
        super().update(dt)
        if self.t >= self.next_spark:
            self.next_spark = self.t + 0.3
            self.effects.append(Spark(random.uniform(80, W - 80), random.uniform(260, 620),
                                      speed=(10, 40), life=(0.8, 1.4)))

    def draw(self):
        cs.bg_gray.draw(CX, H / 2)
        cs.dye_day[-1].draw(CX, H / 2)
        draw_bottle(self.t, *cs.BOTTLE, glow=0.8)
        span = 480
        d = (self.t * 200) % (span * 2)
        x, left = (400 + d, False) if d < span else (400 + span - (d - span), True)
        draw_boy(self.t, x, flip=left)
        self.draw_effects()
        if typed >= len(self.lines[0]):
            s = pop((self.st - len(self.lines[0]) / cs.TYPE_SPEED) / 0.5)
            text.draw('끝', CX, 520, 96, cs.INK, 'c', scale=max(0.01, s))


CUTS = (ReturnCut, DaughterCut, WhiteCut, DyeCut, EndCut)


def draw_dark_tint(k):
    if k > 0:
        draw_alpha(cs.fade, k, CX, H / 2, W, H)


# ---------------------------------------------------------------- 모드
workshop = girl = girl_warm = white_drop = None
cut = None
index = 0
phase = 'in'        # 컷마다 'in' 밝아짐 → 'play' → 'out' 어두워짐
t = 0.0
typed = 0.0
skipping = False


def init():
    global workshop, girl, girl_warm, white_drop, cut, index, phase, t, typed, skipping
    cs.load_images()
    workshop = image('ending', 'workshop.png')
    girl = image('ending', 'daughter.png')
    girl_warm = image('ending', 'daughter_warm.png')
    white_drop = image('ending', 'white_drop.png')
    skipping = False
    start_cut(0)
    hide_cursor()


def finish():
    pass


def pause():
    pass


def resume():
    pass


def start_cut(i):
    global cut, index, phase, t, typed
    index = i
    cut = CUTS[i]()
    phase, t, typed = 'in', 0.0, 0.0


def line():
    return cut.lines[cut.step]


def advance():
    global typed, phase, t
    if phase not in ('in', 'play'):
        return
    if typed < len(line()):
        typed = len(line())
        cut.st = max(cut.st, len(line()) / cs.TYPE_SPEED)   # '끝' 이 바로 뜨게
    elif cut.step < len(cut.lines) - 1:
        cut.next_step()
        typed = 0.0
    else:
        phase, t = 'out', 0.0
        sound.sfx('page')


def skip():
    global skipping, phase, t
    if skipping:
        return
    skipping = True
    if phase != 'out':
        t = 0.0 if phase == 'play' else FADE * (1 - min(1.0, t / FADE))
        phase = 'out'


def end():
    """본 것으로 적고 타이틀로."""
    if save_data.current is not None:
        save_data.current['ending_seen'] = True
        save_data.save_current()
    game_framework.reset_mode(title_mode)


def handle_events():
    for event in get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                skip()
            elif event.key in (SDLK_SPACE, SDLK_RETURN):
                advance()
        elif event.type == SDL_MOUSEMOTION:
            title_mode.move_mouse(title_mode.to_canvas(event))
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            advance()


def update():
    global phase, t, typed
    dt = game_framework.frame_time
    t += dt
    title_mode.trail.update()
    cut.update(dt)
    if phase == 'in' and t >= FADE:
        phase, t = 'play', 0.0
    if phase in ('in', 'play') and (cut.step > 0 or cut.t > FADE * 0.6):
        typed = min(len(line()), typed + dt * cs.TYPE_SPEED)
    if phase == 'out' and t >= FADE:
        if skipping or index == len(CUTS) - 1:
            end()
        else:
            start_cut(index + 1)


def draw_caption():
    s = line()
    a = clamp01(cut.t / (FADE * 0.6)) if cut.step == 0 else 1.0
    draw_alpha(cs.caption, 0.95 * a, CX, cs.CAPTION_Y)
    if typed <= 0:
        return
    img = text.image(s, cs.CAPTION_SIZE, cs.INK)
    shown = int(img.w * typed / len(s)) if typed < len(s) else img.w
    if shown <= 0:
        return
    img.clip_draw(0, 0, shown, img.h, CX - img.w / 2 + shown / 2, cs.CAPTION_Y + 2)
    if typed >= len(s):
        bob = abs(math.sin(cut.st * 3.5 + typed)) * 6
        draw_alpha(cs.next_mark, 0.9, CX + cs.caption.w / 2 - 52, cs.CAPTION_Y - 14 + bob, 26, 26)


def draw():
    clear_canvas()
    cut.draw()
    draw_caption()
    cs.draw_hint()
    k = {'in': 1 - t / FADE, 'play': 0.0, 'out': t / FADE}[phase]
    draw_dark_tint(min(1.0, k))
    title_mode.draw_cursor()
    update_canvas()
