"""개발자 콘솔: 어느 화면에서든 ` 키로 열고 닫는다. 명령은 dev_commands (help 로 목록).

모든 화면이 pico2d.get_events / update_canvas 를 직접 부르므로, 화면 모듈을 불러오기 전에(main.py) install() 로
그 둘을 감싼다:
- 콘솔이 열려 있으면 키·마우스 입력을 콘솔이 다 가져간다 (창 닫기만 화면에 넘긴다)
- 화면을 다 그리고 화면에 내보내기 직전에 콘솔을 위에 덧그린다
글자는 KEYDOWN 키 코드로 받는다 (영문 소문자·숫자·- _ . 띄어쓰기). 한/영 상태와 상관없이 적힌다.
ENABLED 를 False 로 두면 ` 키가 아무것도 안 한다 (내보내는 판).
"""
import pico2d
from sdl2 import (SDL_QUIT, SDL_KEYDOWN, SDL_TEXTINPUT, SDL_TEXTEDITING, SDL_GetModState, KMOD_SHIFT,
                  SDLK_BACKQUOTE, SDLK_RETURN, SDLK_KP_ENTER, SDLK_BACKSPACE, SDLK_ESCAPE, SDLK_UP, SDLK_DOWN,
                  SDLK_MINUS, SDLK_SPACE, SDLK_PERIOD)

import dev_commands

ENABLED = True
W = 1280
TOP = 720
HEIGHT = 300
LOG_LINES = 9
BG = (30, 24, 40)
TEXT = (236, 230, 244)
DIM = (176, 164, 196)
INPUT = (255, 226, 150)

is_open = False
line = ''
log = ['개발자 콘솔 | help 로 명령 목록 | ` 로 닫기']
history = []
hist_at = 0
_blink = 0
pending = None   # 화면을 바꾸는 명령은 그리기가 끝난 뒤에 (화면 처리 도중에 쌓인 화면을 비우지 않게)


def install():
    """화면 모듈을 불러오기 전에 한 번. pico2d 의 get_events·update_canvas 와 name_field.get_events 를 감싼다."""
    if not ENABLED:
        return
    pico2d.get_events = _wrap_events(pico2d.get_events)
    _real_update = pico2d.update_canvas

    def update_canvas():
        global pending
        if is_open:
            draw()
        _real_update()
        if pending:
            action, pending = pending, None
            action()
    pico2d.update_canvas = update_canvas
    import name_field
    name_field.get_events = _wrap_events(name_field.get_events)
    dev_commands.hooks.update(reload_title=_reload_title, win=_win, ending=_ending)


def _wrap_events(real):
    def get_events():
        global is_open
        out = []
        for e in real():
            if e.type == SDL_QUIT:
                out.append(e)
            elif e.type == SDL_KEYDOWN and e.key == SDLK_BACKQUOTE:
                is_open = not is_open
            elif e.type in (SDL_TEXTINPUT, SDL_TEXTEDITING) and getattr(e, 'text', '') == '`':
                pass
            elif is_open:
                if e.type == SDL_KEYDOWN:
                    _key(e.key)
            else:
                out.append(e)
        return out
    return get_events


def _key(k):
    global line, is_open, hist_at
    shift = SDL_GetModState() & KMOD_SHIFT
    if k in (SDLK_RETURN, SDLK_KP_ENTER):
        _submit()
    elif k == SDLK_ESCAPE:
        is_open = False
    elif k == SDLK_BACKSPACE:
        line = line[:-1]
    elif k in (SDLK_UP, SDLK_DOWN) and history:
        hist_at = max(0, min(len(history), hist_at + (-1 if k == SDLK_UP else 1)))
        line = history[hist_at] if hist_at < len(history) else ''
    elif k == SDLK_MINUS:
        line += '_' if shift else '-'
    elif k in (SDLK_SPACE, SDLK_PERIOD) or 48 <= k <= 57 or 97 <= k <= 122:
        line += chr(k)


def _submit():
    global line, hist_at
    cmd, line = line.strip(), ''
    if not cmd:
        return
    history.append(cmd)
    hist_at = len(history)
    log.append('> ' + cmd)
    try:
        log.extend(dev_commands.run(cmd))
    except Exception as ex:   # 개발용이라 게임이 꺼지지 않게 오류는 콘솔에만
        log.append(f'오류 | {type(ex).__name__}: {ex}')
    del log[:-60]


def _reload_title():
    import game_framework
    import title_mode
    if title_mode in game_framework.stack:
        title_mode.load_scene()


def _win():
    import game_framework
    import battle_mode
    if not game_framework.stack or game_framework.stack[-1] is not battle_mode:
        return '전투 중 아님'
    if battle_mode.result:
        return '이미 끝난 전투'
    for f in battle_mode.battle_state.enemies:
        f.hp = 0
    battle_mode.finish_battle('win')
    return f'승리 | {battle_mode.stage_id}'


def _ending():
    global pending, is_open

    def go():
        import game_framework
        import ending_mode
        game_framework.reset_mode(ending_mode)
    pending = go
    is_open = False
    return '엔딩 재생'


def draw():
    global _blink
    import text
    from assets import image
    _blink += 1
    shade = image('common', 'fade.png')
    shade.opacify(0.82)
    shade.draw(W / 2, TOP - HEIGHT / 2, W, HEIGHT)
    shade.opacify(1)
    y = TOP - 26
    for msg in log[-LOG_LINES:]:
        text.draw(msg, 24, y, 22, INPUT if msg.startswith('> ') else TEXT)
        y -= 27
    caret = '_' if _blink // 30 % 2 == 0 else ' '
    text.draw('> ' + line + caret, 24, TOP - HEIGHT + 24, 26, INPUT)
    text.draw('` 닫기 | 위아래 키 지난 명령', W - 20, TOP - HEIGHT + 24, 18, DIM, 'r')
