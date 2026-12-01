"""원소 안내 화면. 준비 화면의 '원소' 를 누르면 그 위에 뜬다 (push_mode).

칸 셋 (위 오른쪽 칸 버튼):
- 원소: 원소마다 마크, 만드는 법(잉크병), 강한 원소, 약한 원소, 원소 효과. 아래에 원소·세기 규칙
- 상성표: 치는 원소(줄) x 맞는 원소(칸) 배율표 (세기 100% 기준). 아래에 배율 식
- 상태 이상: 이름, 효과, 거는 쪽
숫자는 모두 stats·battle 상수에서 가져와 규칙을 고치면 안내도 따라 바뀐다.
- 닫기, ESC 닫기
"""
from pico2d import (clear_canvas, update_canvas, draw_rectangle, SDL_QUIT, SDL_KEYDOWN, SDL_MOUSEMOTION,
                    SDL_MOUSEBUTTONDOWN, SDL_BUTTON_LEFT, SDLK_ESCAPE)

import battle
import game_framework
import name_field
import painter
import prepare_mode
import save_data
import stats
import text
import title_mode
import unit_cards
from assets import image
from title_effects import InkSplash
from ui_button import Button

W, H = 1280, 720
INK = prepare_mode.INK
SOFT = (150, 128, 170)
WIN, LOSE = (70, 150, 100), (200, 80, 90)
FADE_IN = 0.18
TABS = ('elements', 'chart', 'status')
TAB_X0, TAB_GAP, TAB_Y = 700, 190, 652
ELEMENTS = ('fire', 'grass', 'water', 'lightning', 'ice', 'poison', 'light')
INK_OF = {v: k for k, v in stats.ELEMENT_OF.items()}   # 원소 → 잉크 색

# 원소 칸: 열 x, 첫 줄 y, 줄 간격
COL_MARK, COL_NAME, COL_MAKE, COL_WIN, COL_LOSE, COL_EFFECT = 70, 104, 200, 436, 650, 770
ROW_HEAD, ROW_TOP, ROW_STEP = 590, 538, 56
# 상성표: 칸 크기, 왼쪽 위 칸 가운데
CELL_W, CELL_H, GRID_X, GRID_Y = 112, 52, 320, 540
# 상태 이상 칸
ST_NAME, ST_EFFECT, ST_FROM = 90, 240, 900

tab = 'elements'
buttons = []
tab_buttons = {}
splashes = []
t = 0.0
status_colors = {}


def effect_text(el):
    """원소 효과 한 줄 (세기 100% 부터, 아군만, 약한 상대에겐 없음)."""
    b = battle
    return {
        'fire': f'공격 시 추가 화상 피해 (공격력 x{b.BURN_RATE:g})',
        'grass': f'턴 끝에 체력 {b.GROW_RATE * 100:g}% 회복',
        'water': '공격 시 다음 턴 약화 + 느려짐',
        'lightning': f'공격 시 옆 적 추가 공격 (피해 x{b.CHAIN_POWER:g})',
        'ice': f'공격 시 {b.FREEZE_CHANCE * 100:g}% 확률로 얼림',
        'poison': f'공격 시 {b.POISON_TURNS}턴 독 (턴마다 공격력 x{b.POISON_RATE:g})',
        'light': f'공격력 x{b.LIGHT_POWER:g}  |  공격 시 다음 턴 {b.BLIND_MISS * 100:g}% 빗나감',
    }[el]


def status_rows():
    """[(상태, 효과, 거는 쪽)]."""
    b = battle
    return [
        ('bind', '다음 턴 아무 행동 못 함', '보스 스킬'),
        ('burn', '턴 끝마다 피해  |  겹쳐 걸림', '보스 스킬'),
        ('weak', f'주는 피해 x{b.WEAK_MUL:g}', '물 원소  |  보스 스킬'),
        ('slow', '같은 단계에서 맨 뒤에 움직임', '물 원소  |  보스 스킬'),
        ('freeze', f'제 차례마다 {b.THAW_CHANCE * 100:g}% 로 깨고 움직임  |  못 깨면 그 행동 못 함', '얼음 원소  |  보스 스킬'),
        ('poison', '턴 끝마다 피해  |  겹쳐 걸림', '독 원소  |  보스 스킬'),
        ('blind', f'상대를 치는 행동 {b.BLIND_MISS * 100:g}% 빗나감  |  모으던 힘도 흩어짐', '빛 원소'),
    ]


def mul(a, d, s=1.0):
    """세기 s 일 때 a 원소가 d 원소를 치는 배율."""
    return stats.element_mul({'element': a, 'strength': s}, {'element': d})


def pick_tab(name):
    global tab
    tab = name


def close():
    game_framework.pop_mode()


# ---------------------------------------------------------------- 모드
def init():
    global buttons, tab_buttons, tab, t, status_colors
    import battle_mode   # 상태 이상 글씨 색은 전투 화면과 같게 (쓸 때 부른다)
    status_colors = battle_mode.STATUS_COLORS
    buttons = [Button(1150, 70, 'button_close.png', 'button_close_hover.png', close, 0.4, 'draw')]
    tab_buttons = {name: Button(TAB_X0 + TAB_GAP * i, TAB_Y, f'tab_{name}.png', f'tab_{name}_on.png',
                                (lambda n=name: pick_tab(n)), 0.3 * i, 'guide') for i, name in enumerate(TABS)}
    tab, t = 'elements', 0.0
    splashes[:] = [InkSplash(*title_mode.mouse)]
    title_mode.move_mouse(title_mode.mouse)


def finish():
    pass


def pause():
    for b in all_buttons():
        b.hovered = False


def resume():
    pass


def all_buttons():
    return buttons + list(tab_buttons.values())


def handle_events():
    for event in name_field.get_events():
        if event.type == SDL_QUIT:
            game_framework.quit()
        elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
            close()
            return
        elif event.type == SDL_MOUSEMOTION:
            mx, my = title_mode.to_canvas(event)
            title_mode.move_mouse((mx, my))
            for b in all_buttons():
                b.mouse_move(mx, my)
        elif event.type == SDL_MOUSEBUTTONDOWN and event.button == SDL_BUTTON_LEFT and t > FADE_IN:
            mx, my = title_mode.to_canvas(event)
            splashes.append(InkSplash(mx, my))
            for b in all_buttons():
                if b.click(mx, my):
                    return


def update():
    global t
    t += game_framework.frame_time
    for b in all_buttons():
        b.update()
    for s in splashes:
        s.update()
    splashes[:] = [s for s in splashes if not s.done][-12:]
    title_mode.trail.update()


# ---------------------------------------------------------------- 그리기
def draw_ink(color, x, y, w=22, h=26):
    image('prepare', f'ink_{color}.png').draw(x, y, w, h)


def draw_marks(elements, x, y, size=26, gap=32):
    if not elements:
        text.draw('없음', x, y - 1, 18, SOFT)
    for i, el in enumerate(e for e in ELEMENTS if e in elements):
        unit_cards.draw_element(el, x + size / 2 + gap * i, y, size)


def draw_recipe(color, x, y):
    """만드는 법: 기본 잉크는 병 하나, 섞은 잉크는 재료 병 + 병 + ... (하양은 열리는 에피도)."""
    inks = painter.MIXES.get(color, (color,))
    step = 44
    for i, c in enumerate(inks):
        if i:
            text.draw('+', x + step * i - 11, y - 2, 22, INK, 'c')
        draw_ink(c, x + 11 + step * i, y)
    note = []
    if color in painter.MIX_YIELD:
        note.append(f'x{painter.MIX_YIELD[color]:g}')
    if color in save_data.MIX_WORLD:
        note.append(f'에피 {save_data.MIX_WORLD[color]}')
    if note:
        text.draw('  |  '.join(note), x + step * len(inks) - 12, y - 2, 16, SOFT)


def draw_elements():
    for x, word in ((COL_NAME - 34, '원소'), (COL_MAKE, '만드는 법'), (COL_WIN, '강함'), (COL_LOSE, '약함'),
                    (COL_EFFECT, '원소 효과 (세기 100% 부터)')):
        text.draw(word, x, ROW_HEAD, 20, SOFT)
    for i, el in enumerate(ELEMENTS):
        y = ROW_TOP - ROW_STEP * i
        unit_cards.draw_element(el, COL_MARK, y, 34)
        text.draw(stats.ELEMENT_NAMES[el], COL_NAME, y - 1, 26, INK)
        draw_recipe(INK_OF[el], COL_MAKE, y)
        draw_marks(stats.BEATS.get(el, ()), COL_WIN, y)
        draw_marks({a for a, beats in stats.BEATS.items() if el in beats}, COL_LOSE, y)
        text.draw(effect_text(el), COL_EFFECT, y - 1, 20, INK)
    y = ROW_TOP - ROW_STEP * len(ELEMENTS) - 6
    pct = round(stats.ELEMENT_MIN_SHARE * 100)
    text.draw(f'원소: 가장 많이 칠한 색 (칠한 곳의 {pct}% 넘게)  |  검정만 칠하면 원소 없음', 60, y, 20, SOFT)
    text.draw('세기: 그 색 잉크 1 = 1%  |  원소 효과는 세기 100% 부터, 아군만', 60, y - 32, 20, SOFT)
    text.draw(f'약한 상대: 피해 x{stats.LOSE_MUL:g}, 원소 효과 없음', 60, y - 64, 20, SOFT)


def draw_chart():
    text.draw('치는 쪽 ↓  맞는 쪽 →', 60, GRID_Y + CELL_H + 10, 18, SOFT)
    for j, d in enumerate(ELEMENTS):   # 맞는 쪽 (칸)
        x = GRID_X + CELL_W * j
        unit_cards.draw_element(d, x - 22, GRID_Y + CELL_H, 26)
        text.draw(stats.ELEMENT_NAMES[d], x - 4, GRID_Y + CELL_H - 1, 20, INK)
    for i, a in enumerate(ELEMENTS):   # 치는 쪽 (줄)
        y = GRID_Y - CELL_H * i
        unit_cards.draw_element(a, GRID_X - CELL_W - 30, y, 26)
        text.draw(stats.ELEMENT_NAMES[a], GRID_X - CELL_W - 10, y - 1, 22, INK)
        for j, d in enumerate(ELEMENTS):
            x = GRID_X + CELL_W * j
            m = mul(a, d)
            x0, y0, x1, y1 = x - CELL_W / 2 + 3, y - CELL_H / 2 + 3, x + CELL_W / 2 - 3, y + CELL_H / 2 - 3
            if m > 1:
                draw_rectangle(x0, y0, x1, y1, 214, 238, 218, filled=True)
                text.draw(f'x{m:g}', x, y - 1, 22, WIN, 'c')
            elif m < 1:
                draw_rectangle(x0, y0, x1, y1, 246, 220, 224, filled=True)
                text.draw(f'x{m:g}', x, y - 1, 22, LOSE, 'c')
            else:
                draw_rectangle(x0, y0, x1, y1, 240, 234, 244, filled=True)
                text.draw('-', x, y - 1, 20, SOFT, 'c')
    y = GRID_Y - CELL_H * len(ELEMENTS) - 18
    text.draw('배율은 세기 100% 기준  |  검정(원소 없음)은 늘 x1', 60, y, 20, SOFT)
    text.draw(f'강할 때 x(1.25 + 0.25 x 세기)  |  약할 때 x{stats.LOSE_MUL:g}, 원소 효과 없음', 60, y - 32, 20, SOFT)


def draw_status():
    for x, word in ((ST_NAME, '상태 이상'), (ST_EFFECT, '효과'), (ST_FROM, '거는 쪽')):
        text.draw(word, x, ROW_HEAD, 20, SOFT)
    for i, (s, effect, source) in enumerate(status_rows()):
        y = ROW_TOP - ROW_STEP * i
        text.draw(battle.STATUS_NAMES[s], ST_NAME, y - 1, 26, status_colors.get(s, INK))
        text.draw(effect, ST_EFFECT, y - 1, 20, INK)
        text.draw(source, ST_FROM, y - 1, 20, SOFT)
    y = ROW_TOP - ROW_STEP * 7 - 6
    text.draw('약화 | 느려짐 | 눈부심 | 묶임은 맞은 다음 턴에만', 60, y, 20, SOFT)
    text.draw('화상 | 독은 정한 턴 동안, 얼림은 깰 때까지', 60, y - 32, 20, SOFT)


def draw():
    clear_canvas()
    prepare_mode.draw_scene()
    image('draw', 'panel.png').draw(W / 2, H / 2, W - 16, H - 12)
    text.draw('원소 안내', 46, 652, 30, INK)
    for b in all_buttons():
        b.draw()
    sel = tab_buttons[tab]   # 고른 칸: 밑에 펜 밑줄
    image('draw', 'ink_wave.png').draw(sel.x, sel.y - 36, 120, 12)
    {'elements': draw_elements, 'chart': draw_chart, 'status': draw_status}[tab]()
    for s in splashes:
        s.draw()
    if t < FADE_IN:
        fade = image('common', 'fade.png')
        fade.opacify(0.5 * (1 - t / FADE_IN))
        fade.draw(W / 2, H / 2, W, H)
        fade.opacify(1)
    title_mode.draw_cursor()
    update_canvas()
