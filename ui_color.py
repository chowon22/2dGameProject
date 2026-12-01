"""UI 색: 가진 색 잉크(검정 말고 모든 색)가 많을수록 UI 가 컬러로, 적을수록 흑백으로 (색을 빼앗긴 세상, PRD 1장).
잉크를 모으면 컬러 쪽으로, 쓰면 다시 흑백 쪽으로 경계를 오간다. 바뀔 때는 천천히 넘어간다.

- level(): 지금 UI 색 (0 = 흑백, 1 = 컬러). 세이브를 고르기 전(타이틀)은 1
- target(data): 가진 색 잉크로 정해지는 색 (FULL_COLOR 개면 다 컬러)
- update(dt): level 을 target 쪽으로 다가가게 (화면마다 update 에서 부른다)
- draw(img, method, *args): 흑백판을 깔고 그 위에 컬러판을 level 만큼 겹쳐 그린다 (img.draw / composite_draw 와 같은 인자)
"""
import save_data
from assets import gray_of

FULL_COLOR = 900      # 색 잉크 합이 이만큼이면 UI 가 다 컬러
SPEED = 1.5           # 1 초에 다가가는 빠르기 (차이의 이만큼)

_level = None


def target(data):
    if not data:
        return 1.0
    total = sum(n for c, n in data.get('ink', {}).items() if c != 'black')
    return max(0.0, min(1.0, total / FULL_COLOR))


def level():
    global _level
    if _level is None:
        _level = target(save_data.current)
    return _level


def update(dt):
    global _level
    goal = target(save_data.current)
    cur = level()
    _level = cur + (goal - cur) * min(1.0, dt * SPEED)


def snap():
    """기다리지 않고 바로 지금 잉크에 맞춘다 (세이브를 고른 직후)."""
    global _level
    _level = target(save_data.current)


def draw(img, method='draw', *args, alpha=1.0):
    """img 를 흑백판 위에 컬러판을 level 만큼 겹쳐 그린다. method 는 'draw' / 'composite_draw'."""
    k = level()
    gray = gray_of(img) if k < 0.999 else None
    if gray is not None:
        gray.opacify(alpha)
        getattr(gray, method)(*args)
        gray.opacify(1)
    a = alpha * (k if gray is not None else 1.0)
    if a > 0.001:
        img.opacify(a)
        getattr(img, method)(*args)
        img.opacify(1)
