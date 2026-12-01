"""유닛 그리기 화면. 준비 화면의 '유닛 추가하기' 를 누르면 그 위에 뜬다 (push_mode).

위에서부터
- 내 프리셋: 그려서 저장한 유닛. 한 줄에 MAX_PRESETS 장씩, 그 줄 위에서 마우스 휠(또는 양 끝 ◀ ▶)로 넘겨 본다
  (처음엔 가장 최근 것들). 누르면 그 그림·틀·체형이 종이에 올라와 이어 그리거나 고칠 수 있다.
  카드에 마우스를 올리면 드는 잉크가 뜨고, × 를 두 번 누르면 그 프리셋을 지운다
- 틀: 탱커(방패 기사) / 근접 딜러(검사) / 원거리 딜러(궁수) / 서포터(마법사)
- 체형: 작은 / 보통 / 큰
- 잉크 (왼쪽 세로 줄): 잉크병 + 지우개 (병 옆 숫자는 가진 잉크, 그려도 줄지 않는다). 색이 늘어도 아래로 이어진다
- 종이 여러 장: 왼쪽 사람 종이, 그 옆에 무기마다 한 장 (원딜은 활·화살 두 장). 체형에 따라 종이·밑그림 크기가 바뀐다.
  틀·체형을 바꿔도 그리던 그림은 발 자리를 맞춰 옮겨 온다.
  사람 종이는 틀 모양으로만 칠해진다 (틀 둘레 조금까지, 밖은 흐리게 덮어 둔다 — 팔다리가 따로 움직여도 어색하지 않게).
  무기 종이는 통째로 한 덩어리라 네모 전체에 그릴 수 있다.
  들어오자마자 바로 그릴 수 있고, 붓질은 시작한 종이 안에서만 칠해진다. 커서 자리에 지금 붓 색·굵기의 점이 보인다.
  가진 잉크와 상관없이 어떤 색이든 마음껏 칠한다 (잉크는 내 유닛에서 놓을 때 따진다)
오른쪽: 이름 칸 (프리셋 기본 이름, 비우면 역할 이름), 이 틀·체형의 기본 능력치(검정 100) · 지금 그림의 능력치 · 드는 잉크,
  되돌리기 / 다 지우기 / 저장하기(프리셋에 더하고 드는 잉크를 적어 둔다) / 닫기

종이 밖을 누르면 물감이 톡 튄다 (들어올 때도 누른 자리에서). 종이 위는 그린 선과 헷갈리지 않게 튀지 않는다.

키: 1~8 잉크, E 지우개, Ctrl+Z 되돌리기, ESC 닫기
"""
import math

import numpy as np
from pico2d import (clear_canvas, update_canvas,
                    SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEMOTION, SDL_MOUSEBUTTONDOWN, SDL_MOUSEBUTTONUP, SDL_BUTTON_LEFT,
                    SDLK_ESCAPE, SDLK_1, SDLK_e, SDLK_z)
from sdl2 import SDL_GetModState, KMOD_CTRL, SDL_MOUSEWHEEL

import frames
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
import unit_art
import unit_cards
from assets import image
from live_image import LiveImage
from title_effects import InkSplash
from ui_button import Button

W, H = 1280, 720
INK = prepare_mode.INK
SOFT = (130, 110, 150)
TOAST_TIME = 1.8
FADE_IN = 0.18

# 줄마다 y (pico 좌표, 위가 큼)
PRESET_Y, FRAME_Y, INK_Y = 652, 554, 466
ROW_X = 220                     # 줄 내용이 시작하는 x
PRESET_GAP, MAX_PRESETS = 124, 8
ARROW_L, ARROW_R = 216, 1222    # 프리셋 줄 양 끝 넘기기 ◀ ▶ x
FRAME_GAP = 216
INK_X, INK_LABEL_Y, INK_TOP, INK_STEP = 70, 420, 378, 41   # 잉크 세로 줄: 병 x, '잉크' 글씨 y, 첫 병 y, 병 간격 (잉크 8 + 지우개)
BODY_X, BODY_GAP = ROW_X + 60, 100     # 체형 칸 (INK_Y 줄)
# 종이들: 종이 칸(AREA) 가운데에 SHEET_GAP 간격으로 나란히, 아랫변을 맞춰서 (pico 좌표).
# 체형마다 종이 크기가 달라도 늘 칸 가운데에 온다
AREA_L, AREA_R, AREA_B, AREA_T = ROW_X - 10, 836, 26, 428
SHEET_GAP = 30
SIDE_X = 1040                   # 오른쪽 칸 가운데
SIDE_L, SIDE_R = 940, 1140      # 오른쪽 버튼 두 줄
STAT_X = 856                    # 능력치 막대 줄 왼쪽
NAME_Y = 216                    # 이름 칸 y
TOOLS = painter.COLORS + (painter.ERASER,)
OUTSIDE = (196, 184, 210, 120)  # 칠할 수 없는 자리를 덮는 옅은 보라
NAMES = painter.NAMES


class Sheet:
    """종이 한 장: 칠한 내용(Paper) + 화면에 올린 텍스처 + 자리."""

    def __init__(self, label, guide, left, bottom, size, area):
        self.label, self.guide, self.left = label, guide, left
        self.w, self.h = size
        self.paper = painter.Paper(self.w, self.h, area)
        self.tex = LiveImage(self.w, self.h)
        self.cover = None
        if area is not None:
            cover = np.zeros((self.h, self.w, 4), np.uint8)
            cover[~area] = OUTSIDE
            self.cover = LiveImage(self.w, self.h, cover)
        self.paper.dirty = (0, 0, self.w, self.h)
        self.cx, self.cy = left + self.w / 2, bottom + self.h / 2
        self.top = bottom + self.h

    def local(self, mx, my, clamp=False):
        """화면 좌표 → 이 종이 좌표 (왼쪽 위 0,0). 밖이면 None (clamp 면 가장자리 너머로 조금까지)."""
        px, py = mx - self.left, self.top - my
        if clamp:
            return min(max(px, -1), self.w), min(max(py, -1), self.h)
        if 0 <= px < self.w and 0 <= py < self.h:
            return px, py
        return None

    def sync(self):
        if self.paper.dirty:
            x0, y0, x1, y1 = self.paper.dirty
            self.tex.upload(self.paper.rgba(self.paper.dirty), x0, y0)
            self.paper.dirty = None


panel = ink_wave = eraser_img = fade = toast_img = None
frame_imgs = {}
body_imgs = {}
ink_icons = {}
brush_tips = {}         # 도구 → 커서 자리에 보일 붓 점
buttons = []
sheets = []             # [사람 종이, 무기 종이 …]
edits = []              # 되돌리기 순서: 바꾼 종이 번호들 (한 번에 여러 장 바뀌면 (0, 1, …))
frame_id = frames.IDS[0]
body = 'medium'
tool = 'black'
picked = None           # 지금 종이에 올린 프리셋 id
preset_first = None     # 프리셋 줄 맨 앞 번호 (None = 가장 최근 것들이 보이게 맨 끝)
name_box = None         # 이름 칸 (name_field.NameField)
painting = None         # 붓질 중인 종이 번호
STROKE_FULL = 700       # 마우스가 초당 이만큼 움직이면 쓱 소리가 가장 크다
STROKE_UP, STROKE_DOWN = 40.0, 14.0   # 크기가 따라가는 빠르기 (커질 땐 바로, 멈추면 조금 남았다 빠진다)
stroke = None           # 그리는 동안 도는 쓱 소리 (sound.Loop)
stroke_vol = 0.0
stroke_last = None      # 직전 마우스 자리
stroke_dist = 0.0       # 이번 프레임에 움직인 거리
deleter = None
toast = None
t = 0.0
splashes = []           # 누른 자리에 튄 물감 (종이 밖만)


# ---------------------------------------------------------------- 자리 계산
def preset_x(i):
    return ROW_X + 56 + PRESET_GAP * i


def frame_x(i):
    return ROW_X + 102 + FRAME_GAP * i


def ink_pos(i):
    return INK_X, INK_TOP - INK_STEP * i


def body_x(i):
    return BODY_X + BODY_GAP * i


def sheet_at(mx, my):
    for i, s in enumerate(sheets):
        if s.local(mx, my):
            return i
    return None


def hit(x, y, w, h, mx, my):
    return abs(mx - x) <= w / 2 and abs(my - y) <= h / 2


def all_units():
    return save_data.current['units'] if save_data.current else []


def first_preset():
    last = max(0, len(all_units()) - MAX_PRESETS)
    return last if preset_first is None else max(0, min(preset_first, last))


def scroll_presets(d):
    """프리셋 줄을 d 장 넘긴다 (+ 오른쪽 = 최근 쪽)."""
    global preset_first
    preset_first = first_preset() + d
    preset_first = first_preset()


def shown_units():
    i = first_preset()
    return all_units()[i:i + MAX_PRESETS]


def preset_cards():
    return [(u, preset_x(i), PRESET_Y) for i, u in enumerate(shown_units())]


def owned():
    """잉크병 옆에 보일 남은 잉크 (내 유닛에 놓은 만큼 빠진 것)."""
    return save_data.ink_left(save_data.current) if save_data.current else {c: 0 for c in painter.COLORS}


def ink_used():
    return {c: painter.ink_for(n) for c, n in counts().items()}


def counts():
    return {c: sum(s.paper.count(c) for s in sheets) for c in painter.COLORS}


def build_sheets(keep=True):
    """지금 틀·체형의 종이들을 만든다. keep 이면 그리던 그림을 (발 자리를 맞춰) 새 종이로 옮긴다."""
    global sheets, edits
    f = frames.get(frame_id, body)
    specs = [('사람', f'guide_person_{frame_id}_{body}', f['size'], None)] + \
        [(g['name'], f'guide_gear_{frame_id}_{i}_{body}', g['size'], i) for i, g in enumerate(f['gear'])]
    old = sheets if keep else []
    total_w = sum(sp[2][0] for sp in specs) + SHEET_GAP * (len(specs) - 1)
    bottom = round((AREA_B + AREA_T) / 2 - max(sp[2][1] for sp in specs) / 2)
    new, x = [], round((AREA_L + AREA_R) / 2 - total_w / 2)
    for i, (label, guide, size, group) in enumerate(specs):
        area = frames.paint_area(frame_id, None, body) if group is None else None   # 무기 종이는 네모 전체
        s = Sheet(label, guide, x, bottom, size, area)
        if i < len(old) and not old[i].paper.is_empty():
            s.paper.load_rgba(frames.fit(old[i].paper.rgba(), *size))
            s.paper.history.clear()
        new.append(s)
        x += size[0] + SHEET_GAP
    sheets = new
    edits = []


def say(msg, snd='deny'):
    """쪽지 + 소리 (기본은 안 된다는 소리)."""
    global toast
    toast = (msg, TOAST_TIME)
    if snd:
        sound.sfx(snd)


def record(*which):
    edits.append(which)
    del edits[:-painter.MAX_UNDO * 2]


# ---------------------------------------------------------------- 행동
def pick_tool(name):
    global tool
    tool = name


def pick_frame(fid):
    global frame_id
    sound.sfx('frame')
    if fid != frame_id:
        frame_id = fid
        build_sheets()


def pick_body(name):
    global body
    sound.sfx('click')
    if name != body:
        body = name
        build_sheets()


def pick_preset(unit):
    global picked, frame_id, body
    if unit.get('frame') not in frames.IDS:
        say('그림 파일 없음')
        return
    sound.sfx('page', 0.25)   # 종이에 그림을 올린다 (작게)
    frame_id = unit['frame']
    body = unit.get('body', 'medium') if unit.get('body') in frames.BODIES else 'medium'
    build_sheets(keep=False)
    person, gears = unit_art.load(save_data.current['slot'], unit)
    for s, rgba in zip(sheets, [person] + gears):
        s.paper.load_rgba(rgba)
        s.paper.history.clear()
    picked = unit['id']
    name_box.stop()
    name_box.value = unit.get('name', '')   # 불러온 프리셋 이름 (고쳐서 저장하면 새 프리셋 이름)


def save_unit():
    global picked
    if not save_data.current:
        return
    if all(s.paper.is_empty() for s in sheets):
        say('그린 내용 없음')
        return
    name_box.stop()
    unit = save_data.add_unit(save_data.current, frame_id, counts(), ink_used(), body=body, name=name_box.value)
    name_box.value = ''
    slot = save_data.current['slot']
    sheets[0].paper.save_png(save_data.unit_path(slot, unit['id']))
    for i, s in enumerate(sheets[1:]):
        s.paper.save_png(save_data.gear_path(slot, unit['id'], group=i))
    save_data.save_current()
    clear_paper()
    global preset_first
    preset_first = None   # 새로 저장한 것이 보이게 맨 끝으로
    say(f'프리셋 저장 | {frames.BODY_NAMES[body]} {frames.get(frame_id)["name"]}', 'save')


def undo():
    while edits:
        which = edits.pop()
        if any([sheets[i].paper.undo() for i in which]):
            sound.sfx('undo')
            return
    say('되돌릴 내용 없음')


def clear_paper():
    global picked
    changed = [i for i, s in enumerate(sheets) if not s.paper.is_empty()]
    for i in changed:
        sheets[i].paper.clear()
    if changed:
        record(*changed)
    picked = None


def close():
    game_framework.pop_mode()


# ---------------------------------------------------------------- 모드
def init():
    global panel, ink_wave, eraser_img, fade, toast_img, frame_imgs, body_imgs, ink_icons
    global brush_tips, buttons, sheets, edits, tool, picked, painting, deleter, toast, t, preset_first, name_box
    name_box = name_field.NameField(STAT_X + 58, NAME_Y, 220)
    panel = image('draw', 'panel.png')
    ink_wave = image('draw', 'ink_wave.png')
    eraser_img = image('draw', 'eraser.png')
    fade = image('common', 'fade.png')
    toast_img = image('prepare', 'toast.png')
    frame_imgs = {(f, on): image('draw', f'frame_{f}{"_on" if on else ""}.png')
                  for f in frames.IDS for on in (False, True)}
    body_imgs = {(b, on): image('draw', f'body_{b}{"_on" if on else ""}.png')
                 for b in frames.BODIES for on in (False, True)}
    ink_icons = {c: image('prepare', f'ink_{c}.png') for c in painter.COLORS}
    if not brush_tips:
        brush_tips = {name: LiveImage(*tip.shape[1::-1], tip) for name, tip in
                      ((name, make_brush_tip(name)) for name in TOOLS)}
    sheets = []
    build_sheets(keep=False)
    # 오른쪽 두 칸: 위 줄 되돌리기·다 지우기, 아래 줄 저장하기·닫기
    buttons = [Button(x, y, f'button_{name}.png', f'button_{name}_hover.png', action, 0.3 * i, 'draw')
               for i, (name, x, y, action) in enumerate((
                   ('undo', SIDE_L, 160, undo), ('clear', SIDE_R, 160, clear_paper),
                   ('save', SIDE_L, 78, save_unit), ('close', SIDE_R, 78, close)))]
    tool = 'black'
    picked = painting = preset_first = None
    deleter = unit_cards.Deleter()
    toast = None
    t = 0.0
    splashes[:] = [] if sheet_at(*title_mode.mouse) is not None else [InkSplash(*title_mode.mouse)]   # 유닛 추가하기를 누른 자리에서
    title_mode.move_mouse(title_mode.mouse)


def finish():
    stop_stroke()
    name_box.stop()   # 글자 입력을 끈다 (단축키가 다시 먹게)
    save_data.save_current()


def pause():
    stop_stroke()


def resume():
    pass


def move_mouse(pos):
    """종이 위에서는 붓자국 효과를 끈다 (그린 선과 헷갈리지 않게)."""
    if sheet_at(*pos) is not None or painting is not None:
        title_mode.mouse = pos
        title_mode.trail.last = None
    else:
        title_mode.move_mouse(pos)


def click(mx, my):
    global painting, picked
    if name_box.click(mx, my):   # 칸 밖을 누르면 적기를 끝낸다
        return
    if any(b.click(mx, my) for b in buttons):
        return
    for x, d in ((ARROW_L, -MAX_PRESETS), (ARROW_R, MAX_PRESETS)):
        if hit(x, PRESET_Y, 30, 60, mx, my) and arrow_on(d):
            scroll_presets(d)
            sound.sfx('click')
            return
    gone = deleter.click(preset_cards(), mx, my)
    if gone == 'asked':
        say('한 번 더 누르면 삭제', 'select')
        return
    if gone is not None:
        if gone == picked:
            picked = None   # 종이에 올려 둔 그림은 그대로 둔다
        say('프리셋 삭제됨', 'delete')
        return
    for i, unit in enumerate(shown_units()):
        if unit_cards.hit(preset_x(i), PRESET_Y, mx, my):
            pick_preset(unit)
            return
    for i, fid in enumerate(frames.IDS):
        if hit(frame_x(i), FRAME_Y, 190, 80, mx, my):
            pick_frame(fid)
            return
    for i, name in enumerate(TOOLS):
        if hit(INK_X + 30, ink_pos(i)[1], 120, INK_STEP, mx, my):   # 병 + 숫자
            pick_tool(name)
            sound.sfx('drop')
            return
    for i, b in enumerate(frames.BODIES):
        if hit(body_x(i), INK_Y, 84, 42, mx, my):
            pick_body(b)
            return
    i = sheet_at(mx, my)
    if i is not None:
        painting = i
        sheets[i].paper.begin(*sheets[i].local(mx, my), tool)
        start_stroke(mx, my)
        record(i)


def start_stroke(mx, my):
    """종이에 대면 쓱 고리를 튼다 (대는 순간 살짝 들리게)."""
    global stroke, stroke_vol, stroke_last, stroke_dist
    stop_stroke()
    stroke = sound.Loop('stroke')
    stroke_vol, stroke_last, stroke_dist = 0.35, (mx, my), 0.0
    stroke.set(stroke_vol)


def drag_stroke(mx, my):
    global stroke_last, stroke_dist
    if stroke_last is not None:
        stroke_dist += math.hypot(mx - stroke_last[0], my - stroke_last[1])
    stroke_last = (mx, my)


def update_stroke(dt):
    """이번 프레임에 그은 빠르기만큼 쓱 크기를 맞춘다: 움직이면 쓱쓱, 멈추면 조용."""
    global stroke_vol, stroke_dist
    if stroke is None or dt <= 0:
        return
    target = min(1.0, stroke_dist / dt / STROKE_FULL) ** 0.6
    stroke_dist = 0.0
    k = STROKE_UP if target > stroke_vol else STROKE_DOWN
    stroke_vol += (target - stroke_vol) * min(1.0, dt * k)
    stroke.set(stroke_vol)


def stop_stroke():
    global stroke
    if stroke is not None:
        stroke.stop()
        stroke = None


def handle_events():
    global painting
    for event in name_field.get_events():
        if name_box.handle(event):   # 이름을 적는 중이면 글자·Enter·Esc 는 이름 칸으로
            continue
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN:
            if event.key == SDLK_ESCAPE:
                close()
                return
            if SDLK_1 <= event.key < SDLK_1 + len(painter.COLORS):
                pick_tool(painter.COLORS[event.key - SDLK_1])
            elif event.key == SDLK_e:
                pick_tool(painter.ERASER)
            elif event.key == SDLK_z and SDL_GetModState() & KMOD_CTRL and painting is None:
                undo()
        elif event.type == SDL_MOUSEMOTION:
            mx, my = title_mode.to_canvas(event)
            move_mouse((mx, my))
            deleter.move(preset_cards(), mx, my)
            for b in buttons:
                b.mouse_move(mx, my)
            if painting is not None:
                # 종이 밖으로 나가도 그 종이 가장자리까지는 이어 칠한다 (다른 종이로 넘어가지 않는다)
                sheets[painting].paper.drag(*sheets[painting].local(mx, my, clamp=True), tool)
                drag_stroke(mx, my)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT:
            if t > FADE_IN:
                mx, my = title_mode.to_canvas(event)
                if sheet_at(mx, my) is None:
                    splashes.append(InkSplash(mx, my))
                click(mx, my)
        elif event.type == SDL_MOUSEWHEEL:
            if abs(title_mode.mouse[1] - PRESET_Y) <= 56:   # 프리셋 줄 위에서만
                scroll_presets(-event.y)
                deleter.move(preset_cards(), *title_mode.mouse)
        elif event.type == SDL_MOUSEBUTTONUP and event.button == SDL_BUTTON_LEFT:
            if painting is not None:
                sheets[painting].paper.end()
                painting = None
                stop_stroke()


def update():
    global t, toast
    dt = game_framework.frame_time
    t += dt
    update_stroke(dt)
    name_box.update(dt)
    for b in buttons:
        b.update()
    for s in splashes:
        s.update()
    splashes[:] = [s for s in splashes if not s.done][-12:]
    title_mode.trail.update()
    if toast:
        toast = (toast[0], toast[1] - dt) if toast[1] > dt else None
    for s in sheets:
        s.sync()


# ---------------------------------------------------------------- 그리기
def draw_presets():
    text.draw('내 프리셋', 46, PRESET_Y, 30, INK)
    units = shown_units()
    if not units:
        unit_cards.draw_empty(preset_x(0), PRESET_Y)
        return
    for i, unit in enumerate(units):
        unit_cards.draw(unit, preset_x(i), PRESET_Y, on=unit['id'] == picked, delete=deleter.state(unit))
    for x, d, mark in ((ARROW_L, -1, '◀'), (ARROW_R, 1, '▶')):
        if arrow_on(d):
            text.draw(mark, x, PRESET_Y, 22, SOFT, 'c')


def arrow_on(d):
    """그쪽으로 더 넘길 프리셋이 있는가."""
    i = first_preset()
    return i > 0 if d < 0 else i + MAX_PRESETS < len(all_units())


def draw_frames():
    text.draw('틀', 46, FRAME_Y, 30, INK)
    for i, fid in enumerate(frames.IDS):
        frame_imgs[(fid, fid == frame_id)].draw(frame_x(i), FRAME_Y)


def draw_inks():
    text.draw('잉크', 46, INK_LABEL_Y, 30, INK)
    have = owned()
    for i, name in enumerate(TOOLS):
        x, y = ink_pos(i)
        if name == tool:
            x += 4   # 고른 병은 살짝 오른쪽으로, 숫자 밑에 펜 밑줄
            if name == painter.ERASER:
                ink_wave.draw(x, y - 26, 48, 8)        # 지우개는 그림 바로 밑에 짧게
            else:
                ink_wave.draw(x + 22, y - 18, 60, 9)
        if name == painter.ERASER:
            eraser_img.draw(x, y, 40, 40)
            continue
        ink_icons[name].draw(x, y, 34, 40)
        text.draw(str(have.get(name, 0)), x + 24, y - 2, 26, INK)
    text.draw('체형', 46, INK_Y, 30, INK)
    for i, b in enumerate(frames.BODIES):
        body_imgs[(b, b == body)].draw(body_x(i), INK_Y)


def make_brush_tip(name):
    """커서(펜촉) 위에 보일 붓 점 (RGBA): 그 색 점(흰 테두리) + 옅은 같은 색 고리. 지우개는 지우는 크기만 한 흰 동그라미."""
    if name == painter.ERASER:
        r, ring_r, fill, ring = painter.ERASER_R, painter.ERASER_R, (255, 255, 255, 210), (150, 128, 170, 230)
    else:
        r, ring_r, fill, ring = painter.BRUSH_R + 2, painter.BRUSH_R + 8, painter.RGB[name] + (255,), painter.RGB[name] + (150,)
    size = int(ring_r * 2 + 6)
    c = size / 2
    yy, xx = np.mgrid[0:size, 0:size] + 0.5
    d = np.hypot(xx - c, yy - c)
    out = np.zeros((size, size, 4), np.uint8)
    out[..., :3] = ring[:3]
    out[..., 3] = (np.clip(1.4 - abs(d - ring_r) / 1.2, 0, 1) * ring[3]).astype(np.uint8)   # 부드러운 테두리
    a = (np.clip((r - 1 if name == painter.ERASER else r + 0.5) - d, 0, 1) * fill[3]).astype(np.uint8)
    if name != painter.ERASER:   # 점 둘레 흰 테두리 (펜촉·그림 위에서도 잘 보이게)
        rim = (np.clip(r + 2 - d, 0, 1) * 255).astype(np.uint8)
        out[rim > out[..., 3], :3] = 255
        out[..., 3] = np.maximum(out[..., 3], rim)
    keep = a > 0
    out[keep, :3] = fill[:3]
    out[..., 3] = np.maximum(out[..., 3], a)
    return out


def draw_brush_tip():
    mx, my = title_mode.mouse
    if sheet_at(mx, my) is not None:
        brush_tips[tool].draw(round(mx), round(my))


def draw_papers():
    for s in sheets:
        image('draw', f'paper_{s.w}x{s.h}.png').draw(s.cx, s.cy)
        if s.cover:
            s.cover.draw(s.cx, s.cy)
        image('draw', s.guide + '.png').draw(s.cx, s.cy)
        s.tex.draw(s.cx, s.cy)
        text.draw(s.label, s.left + 8, s.top - 16, 20, (170, 154, 186))


def draw_side():
    """능력치 막대 (지금 / 기본 — 눈금이 검정 100 일 때) + 원소 + 드는 잉크, 그 아래 버튼."""
    for b in buttons:
        b.draw()
    used = ink_used()
    base = stats.unit_stats({'frame': frame_id, 'body': body, 'ink': {'black': 100 * stats.INK_PER_PERCENT}})
    now = stats.unit_stats({'frame': frame_id, 'body': body, 'ink': used, 'counts': counts()})
    y = stat_view.draw_bars(now, base, STAT_X, 422, show_buff=frame_id == 'support')
    x = STAT_X   # 드는 잉크: 병 + 숫자
    for c in painter.COLORS:
        if used[c]:
            ink_icons[c].draw(x + 8, y - 14, 16, 19)
            text.draw(str(used[c]), x + 20, y - 15, 20, INK)
            x += 34 + 11 * len(str(used[c]))
    text.draw('이름', STAT_X, NAME_Y, 20, INK)
    name_box.draw(frames.get(frame_id, body)['name'])
    text.draw('되돌리기: Ctrl+Z', SIDE_X, 30, 18, (150, 128, 170), 'c')


def draw_toast():
    if not toast:
        return
    msg, left = toast
    a = min(1.0, left / 0.4, (TOAST_TIME - left) / 0.15)
    x, y = (sheets[0].left + sheets[-1].left + sheets[-1].w) / 2, (AREA_B + AREA_T) / 2
    toast_img.opacify(a)
    toast_img.draw(x, y)
    toast_img.opacify(1)
    text.draw(msg, x, y + 2, 28, INK, 'c', alpha=a)


def draw():
    clear_canvas()
    prepare_mode.draw_scene()
    panel.draw(W / 2, H / 2, W - 16, H - 12)
    draw_presets()
    draw_frames()
    draw_inks()
    draw_papers()
    draw_side()
    unit_cards.draw_tip(deleter.hover, preset_cards())   # 마우스를 올린 카드: 드는 잉크
    for s in splashes:
        s.draw()
    draw_toast()
    if t < FADE_IN:
        fade.opacify(0.5 * (1 - t / FADE_IN))
        fade.draw(W / 2, H / 2, W, H)
        fade.opacify(1)
    title_mode.draw_cursor()
    draw_brush_tip()   # 펜촉 위에: 지금 칠할 색이 펜 끝에 묻은 듯
    update_canvas()
