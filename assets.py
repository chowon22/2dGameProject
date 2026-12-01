"""image 폴더의 이미지를 경로로 불러오고, 같은 파일은 한 번만 읽는다."""
import os
import tempfile

from pico2d import load_image

import settings

ROOT = os.path.dirname(os.path.abspath(__file__))
IMAGE_DIR = os.path.join(ROOT, 'image')

_cache = {}

# 그림체(테마)마다 이미지 폴더가 다르다. 파일 이름은 같다.
THEME_FOLDERS = {
    'doodle': {'title': 'title_doodle', 'settings': 'settings_doodle'},
    'dreamy': {'title': 'title', 'settings': 'settings'},
    'sketchbook': {'title': 'title_sketch', 'settings': 'settings_sketch'},
    'ink': {'title': 'title_ink', 'settings': 'settings_ink'},
    'pastel': {'title': 'title_pastel', 'settings': 'settings_pastel'},
    'restore': {'title': 'title_restore', 'settings': 'settings_pastel'},
    'restore_night': {'title': 'title_restore_night', 'settings': 'settings_pastel'},
}


# 폴더에 없는 파일은 바탕이 되는 그림체 폴더에서 찾는다 (같은 그림을 복사해 두지 않으려고)
FALLBACK = {'title_restore_night': 'title_restore', 'title_restore': 'title_pastel'}


def _resolve(parts):
    path = os.path.join(IMAGE_DIR, *parts)
    if not os.path.exists(path) and parts and parts[0] in FALLBACK:
        return _resolve((FALLBACK[parts[0]],) + tuple(parts[1:]))
    return path


def exists(*parts):
    return os.path.exists(_resolve(parts))


_masks = {}


def mask(*parts, grow=6, cut=40):
    """mask('boss', 'chief_core.png') → 그림이 있는 픽셀 (누르는 곳). (w, h, bytes) 로 PIL 좌표(위가 0).
    가는 곳(덩굴 줄기)도 누르기 쉽게 grow 픽셀만큼 둘레를 넓힌다."""
    path = _resolve(parts)
    if path not in _masks:
        from PIL import Image, ImageFilter
        a = Image.open(path).convert('RGBA').getchannel('A').point(lambda p: 255 if p >= cut else 0)
        if grow:
            a = a.filter(ImageFilter.MaxFilter(grow * 2 + 1))
        _masks[path] = (a.width, a.height, a.tobytes())
    return _masks[path]


def mask_hit(m, px, py):
    w, h, data = m
    px, py = int(px), int(py)
    return 0 <= px < w and 0 <= py < h and data[py * w + px] != 0


def folder(name):
    """folder('title') → 지금 고른 그림체의 타이틀 이미지 폴더."""
    return THEME_FOLDERS[settings.get('title_theme')].get(name, name)


def image(*parts):
    """image('title', 'logo.png') → image/title/logo.png. open_canvas() 뒤에만 부를 수 있다."""
    path = _resolve(parts)
    if path not in _cache:
        _cache[path] = load_image(path)
        _paths[id(_cache[path])] = path
    return _cache[path]


_paths = {}     # 불러온 이미지 → 파일 경로 (흑백판을 만들 때)
_grays = {}
GRAY_DIR = os.path.join(tempfile.gettempdir(), 'whatareyoudoink_gray')   # 흑백판 그림 (게임이 만들어 쓰는 임시 파일)


def gray_of(img):
    """image() 로 불러온 이미지의 흑백판 (색을 빼앗긴 세상의 UI). 처음 한 번 임시 폴더에 만들어 둔다. 모르면 None."""
    path = _paths.get(id(img))
    if path is None:
        return None
    if path not in _grays:
        from PIL import Image
        rel = os.path.relpath(path, IMAGE_DIR)
        out = os.path.join(GRAY_DIR, rel)
        if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(path):
            os.makedirs(os.path.dirname(out), exist_ok=True)
            src = Image.open(path).convert('RGBA')
            g = src.convert('L')
            Image.merge('RGBA', (g, g, g, src.getchannel('A'))).save(out)
        _grays[path] = load_image(out)
    return _grays[path]
