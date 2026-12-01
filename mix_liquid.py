"""잉크 섞기 그릇 속 물감 (mix_mode). pico2d 와 무관한 순수 numpy 그림이라 따로 테스트할 수 있다 (tests/test_mix.py).

그릇 입구(납작한 타원) 크기의 RGBA 한 장을 매 프레임 새로 그린다.
- 수위: 양이 많을수록 물감이 높이 차고(넓게), 적으면 바닥에 작게 고인다. 위에서 내려다봐 물감 둘레로 그릇 안쪽 벽이 보인다
- 마블링: 두 잉크(하양은 세 잉크)가 처음엔 나란히 부어져 있다. 저으면 가운데가 가장자리보다 빨리 돌아
  (가운데일수록 많이 도는 회전) 두 색이 점점 가늘고 촘촘한 나선 띠로 늘어난다
- 섞일수록(k) 띠 경계가 흐려지고 색이 섞은 잉크 색으로 바뀐다
- 가장자리 그늘, 왼쪽 위 빛 반사, 종이결 같은 옅은 얼룩
"""
import math

import numpy as np

DEPTH = 26            # 수위가 0 일 때 물감 면이 입구보다 이만큼 아래 (px)
WALL = np.array((246, 240, 232), np.float32)      # 그릇 안쪽 벽
WALL_DARK = np.array((214, 204, 210), np.float32)

_grain_cache = {}


def _grain(h, w):
    """늘 같은 옅은 얼룩 (프레임마다 바뀌면 지글거리므로 한 번만 만든다)."""
    if (h, w) not in _grain_cache:
        rng = np.random.default_rng(7)
        g = rng.normal(0, 1, (h // 4 + 2, w // 4 + 2))
        g = np.kron(g, np.ones((4, 4)))[:h, :w]
        k = np.ones(5) / 5   # 살짝 뭉개서 물감 얼룩처럼
        g = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, g)
        g = np.apply_along_axis(lambda c: np.convolve(c, k, 'same'), 0, g)
        _grain_cache[(h, w)] = (g / (np.abs(g).max() or 1)).astype(np.float32)
    return _grain_cache[(h, w)]


def surface(rx, ry, level):
    """수위 level(0~1) → 물감 면 (가운데가 입구 가운데보다 내려간 만큼, 가로 반지름, 세로 반지름).
    그릇이 아래로 좁아지므로 낮을수록 면이 작다."""
    s = 0.6 + 0.4 * level
    return (1 - level) * DEPTH, rx * s, ry * s


_geo_cache = {}


def _geometry(rx, ry, level, pad):
    """수위마다 바뀌지 않는 것들 (픽셀 자리, 벽 색, 물감 면 좌표). 프레임마다 새로 셈하지 않도록 담아 둔다."""
    key = (rx, ry, None if level is None else round(level, 3), pad)
    if key in _geo_cache:
        return _geo_cache[key]
    w, h = int(2 * (rx + pad)), int(2 * (ry + pad))
    x = np.arange(w, dtype=np.float32)[None, :] + 0.5 - w / 2
    y = h / 2 - (np.arange(h, dtype=np.float32)[:, None] + 0.5)      # 위가 +
    d_open = np.sqrt((x / rx) ** 2 + (y / ry) ** 2)
    alpha = (np.clip((1 - d_open) * ry, 0, 1) * 255).astype(np.uint8)  # 입구 밖은 투명 (1px 부드럽게)
    grain = _grain(h, w)
    depth_k = np.clip((ry - y) / (2 * ry), 0, 1)[..., None]          # 안쪽 벽: 아래(물감 쪽)로 갈수록 어둡게
    wall = WALL + (WALL_DARK - WALL) * depth_k ** 1.6 + grain[..., None] * 3
    geo = {'size': (h, w), 'alpha': alpha, 'wall': wall, 'liquid': None}
    if level is not None:
        drop, lrx, lry = surface(rx, ry, level)
        u, v = x / lrx, (y + drop) / lry
        u, v = np.broadcast_to(u, (h, w)), np.broadcast_to(v, (h, w))
        r = np.sqrt(u * u + v * v)
        # 물감: 물감 면 타원 안 (위에서 내려다보니 면 둘레로 안쪽 벽이 다 보인다. 입구 밖으로 나가는 앞쪽은 앞 테에 가려진다)
        liquid = np.clip((1 - r) * lry, 0, 1)[..., None]
        theta = np.arctan2(v, u)
        rc = np.minimum(r, 1.15)
        rim = np.clip((rc - 0.82) / 0.18, 0, 1)[..., None]
        hl = np.exp(-(((u + 0.42) / 0.32) ** 2 + ((v - 0.5) / 0.16) ** 2))[..., None]
        edge = np.exp(-((r - 1) * lry / 3.0) ** 2)[..., None]   # 물감이 벽에 닿는 선 둘레 옅은 그늘
        geo.update(liquid=liquid, rc=rc, spin_k=(1.0 - 0.85 * rc),
                   base_angle=theta + math.pi / 2 + 0.3 + 0.35 * np.sin(3.1 * rc + 1.3) + 0.12 * np.sin(2 * theta + 5 * rc),
                   shade=(1 - 0.16 * rim) * (1 + 0.035 * grain[..., None]), hl=0.35 * hl,
                   wall=wall * (1 - 0.08 * edge))
    if len(_geo_cache) > 64:
        _geo_cache.clear()
    _geo_cache[key] = geo
    return geo


def render(rx, ry, a, b, goal, k, twist, level, pad=2, c=None):
    """그릇 입구 (2rx+2pad) x (2ry+2pad) RGBA (첫 줄이 위).
    a, b: 두 잉크 색, goal: 섞은 잉크 색, k: 섞인 정도 0~1, twist: 저은 각도 (라디안, 방향 포함),
    level: 수위 0~1 (None 이면 빈 그릇). c: 세 번째 잉크 색 (주면 세 색이 1/3 씩 나란히)."""
    geo = _geometry(rx, ry, level, pad)
    h, w = geo['size']
    rgb = geo['wall']
    if level is not None:
        # 가운데일수록 많이 돈다 → 나선 띠
        sharp = 7.0 * (1 - k) ** 1.5 + 0.2
        ang = geo['base_angle'] - twist * geo['spin_k']
        mix = min(1.0, k) ** 1.3
        goal = np.asarray(goal, np.float32)
        if c is None:
            m = (0.5 + 0.5 * np.tanh(sharp * np.sin(ang)))[..., None]
            a, b = (np.asarray(x, np.float32) for x in (a, b))
            band = b + (a - b) * m
        else:   # 세 띠: 각도마다 가장 가까운 색 쪽으로 (경계는 sharp 만큼 또렷하게)
            wt = np.stack([np.exp(sharp * np.cos(ang - i * 2 * math.pi / 3)) for i in range(3)], -1)
            wt /= wt.sum(-1, keepdims=True)
            band = wt @ np.asarray((a, b, c), np.float32)
        col = band * (1 - mix) + goal * mix
        col = col * geo['shade']
        col = col + (255 - col) * geo['hl']
        lq = geo['liquid']
        rgb = rgb + (col - rgb) * lq
    out = np.empty((h, w, 4), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = geo['alpha']
    return out


def level_of(amount, full=150):
    """섞을 양 → 수위 0~1 (조금만 넣어도 바닥에 보이게, 많을수록 천천히 찬다). 0 이면 None (빈 그릇)."""
    if amount <= 0:
        return None
    return min(1.0, 0.3 + 0.7 * (amount / full) ** 0.5)
