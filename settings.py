"""게임 설정 값. data/settings.json 에 저장하고 불러온다 (PRD 9.2 #11: 데이터는 JSON으로 분리).

pico2d 와 무관한 순수 로직이라 따로 테스트할 수 있다.
"""
import json
import os
import time

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'settings.json')

DEFAULTS = {
    'bgm_volume': 0.7,   # 배경음 0~1 (사운드가 들어가면 사용)
    'sfx_volume': 0.8,   # 효과음 0~1
    'brush_trail': True,  # 마우스 붓자국 효과
    'light_motes': True,  # 떠다니는 빛 입자·비눗방울 효과
    'night_buttons': True,  # 되찾은 색 밤: True = 밤 전용 버튼 / False = 낮과 같은 버튼
    'battle_speed': 0,   # 전투 속도: BATTLE_SPEEDS 의 몇 번째 (0 = x1)
    'title_theme': 'doodle',  # 타이틀 그림체: 'doodle'(낙서체) / 'dreamy'(몽환) / 'sketchbook'(스케치북) / 'ink'(잉크로 물드는 동화) / 'pastel'(처음 만든 파스텔 수채화) / 'restore'(되찾은 색: 로고까지 물드는 파스텔, 시각 따라 낮·밤) / 'restore_night'(되찾은 색 밤 고정)
}

BATTLE_SPEEDS = (1.0, 1.5, 2.0)   # 전투 속도 배율 (전투 화면 속도 버튼으로 차례로 바꾼다)
NIGHT_FROM, NIGHT_TO = 19, 6   # 되찾은 색: 이 시각(시) 사이면 밤 그림 (19시 ~ 다음 날 6시 전)
THEMES = ('doodle', 'dreamy', 'sketchbook', 'ink', 'pastel', 'restore', 'restore_night')

_values = dict(DEFAULTS)
_night = False   # load() 때 정한 낮·밤 (화면 도중에 그림이 섞여 바뀌지 않게 한 번만 정한다)
night_force = None   # 개발자 콘솔 night on/off: True·False 면 시각 대신 이 값 (None = 시각대로)


def load(path=None):
    global _night
    _night = is_night() if night_force is None else night_force
    path = path or PATH
    _values.clear()
    _values.update(DEFAULTS)
    try:
        with open(path, encoding='utf-8') as f:
            saved = json.load(f)
    except (OSError, ValueError):
        return
    for key, default in DEFAULTS.items():
        if key in saved and type(saved[key]) is type(default):
            _values[key] = saved[key]
    for key in ('bgm_volume', 'sfx_volume'):
        _values[key] = min(1.0, max(0.0, float(_values[key])))
    if not 0 <= _values['battle_speed'] < len(BATTLE_SPEEDS):
        _values['battle_speed'] = DEFAULTS['battle_speed']
    if _values['title_theme'] not in THEMES:
        _values['title_theme'] = DEFAULTS['title_theme']


def save(path=None):
    path = path or PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(_values, f, ensure_ascii=False, indent=2)


def force_night(value):
    """개발자 콘솔: 낮·밤을 True(밤)·False(낮)로 고정, None 이면 다시 시각대로."""
    global night_force, _night
    night_force = value
    _night = is_night() if value is None else value


def is_night(now=None):
    hour = time.localtime(time.time() if now is None else now).tm_hour
    return hour >= NIGHT_FROM or hour < NIGHT_TO


def title_theme():
    """실제로 그릴 타이틀 그림체: 되찾은 색(restore)은 불러올 때 시각이 밤이면 밤 그림(restore_night)."""
    theme = _values['title_theme']
    return 'restore_night' if theme == 'restore' and _night else theme


def get(key):
    return _values[key]


def set(key, value):
    if key not in DEFAULTS:
        raise KeyError(key)
    if isinstance(DEFAULTS[key], float):
        value = min(1.0, max(0.0, float(value)))
    _values[key] = value
