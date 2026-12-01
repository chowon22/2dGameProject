"""전투 화면 배경 (image/battle/w<에피>_<층>.png). 에피마다 그 지역에 맞는 배경. 준비 화면 배경(tools/gen_prepare.py)과
같은 크기·같은 층이라 battle_mode 가 그대로 겹쳐 그린다:
- sky.png    1280x720 RGB  하늘 (또는 작업실 벽)
- far.png    1280x720      먼 풍경 (화면에선 80px 위로 올려 그린다)
- mid.png    1280x720      땅 바로 뒤 (땅 윗선 PIL y GROUND_Y)
- ground.png 1280x180      땅 띠 (화면에선 높이 270 으로 늘려 그린다, 윗선은 위에서 20px)
- *_tile.png (에피 1~7 far·mid·ground): 준비 화면에서 끝없이 흘러가는 층. 거울로 붙인 2560 폭 (prepare_mode)

에피 0 흑백 숲 / 1 불타던 언덕 / 2 덩굴 늪 / 3 얼어붙은 호수 / 4 바람 골짜기 / 5 모래 들판 / 6 구름 다리 / 7 남자의 작업실

실행:  python tools/gen_battle_bg.py [에피 ...]
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import gen_cutscene as cut  # noqa: E402
import gen_title_bg as bg  # noqa: E402
from sketch import Sheet, bezier, ellipse_points, paper, PASTEL, PAPER, PLUM  # noqa: E402

OUT = os.path.join(cut.ROOT, 'image', 'battle')
W, H = 1280, 720
GROUND_Y = 560
GH = 180                 # 땅 띠 높이
TOP = 20                 # 땅 띠 윗선
WHITE = (255, 255, 255)
SOFT = bg.SOFT_PLUM


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print('saved battle/' + name, img.size)


def sheet(h=H, seed=0):
    sh = Sheet(W, h, seed=seed)
    sh.line = PLUM
    return sh


def gradient(stops, h=H):
    """위(0) → 아래(1) 색 띠에 종이 결을 곱한다."""
    ys = np.linspace(0, 1, h)
    col = np.zeros((h, 3), np.float32)
    for c in range(3):
        col[:, c] = np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops])
    img = np.repeat(col[:, None, :], W, axis=1)
    grain = np.asarray(paper(W, h, seed=3).convert('RGB'), np.float32) / np.array(PAPER, np.float32)
    return Image.fromarray(np.clip(img * grain, 0, 255).astype(np.uint8)).convert('RGBA')


def hills(sh, tint, base_y, alpha, period, amp, phase, line=True, line_alpha=170, fill=None):
    """화면 폭 언덕 한 겹. fill 을 주면 그 색으로 바탕을 깔고 번짐을 얹는다."""
    def hy(x):
        return base_y - amp * math.sin(2 * math.pi * x / period + phase) - amp * 0.4 * math.sin(4 * math.pi * x / period + phase * 2)
    edge = [(x, hy(x)) for x in range(-20, W + 40, 20)]
    poly = edge + [(W + 40, H), (-20, H)]
    f = Sheet(W, sh.h, seed=sh.rng.randint(0, 9999))
    if fill:
        f.fill_poly(poly, fill, alpha)
    for x in range(0, W + 160, 160):
        f.wash(x, base_y + 70, 140, 110, tint, alpha=alpha, layers=2, blur=6)
    sh.masked(f, bg.poly_mask((W, sh.h), poly))
    if line:
        sh.stroke(edge, 2.4, SOFT, line_alpha, amp=2, taper=False)
    return hy


def clouds(sh, items):
    for x, y, w, h, tint in items:
        bg.cloud(sh, x, y, w, h, tint)


def bushes(sh, items, line=None):
    for x, r, tint in items:
        sh.wash(x, GROUND_Y - r * 0.45, r * 0.95, r * 0.6, tint, alpha=220, layers=3, blur=3)
        sh.stroke(ellipse_points(x, GROUND_Y - 2, r, r * 0.9, 40, math.pi * 1.02, math.pi * 0.96), 3.8, line)


def ground_base(sh, fill, wash, path=None, line=None):
    """땅 띠 바탕과 윗선."""
    sh.fill_poly([(0, TOP), (W, TOP), (W, GH), (0, GH)], fill, 255)
    for x in range(0, W + 160, 160):
        sh.wash(x, TOP + 70, 130, 70, wash, alpha=130, layers=2, blur=6)
    if path:
        for x in range(0, W + 160, 160):
            sh.wash(x, TOP + 46, 150, 16, path, alpha=150, layers=2, blur=4, wobble=0.1)
    edge = [(x, TOP + 3 * math.sin(2 * math.pi * x / 320) + 2 * math.sin(2 * math.pi * x / 128)) for x in range(0, W + 1, 16)]
    sh.stroke(edge, 4.2, line, amp=1.6, taper=False)


def dashes(sh, color, alpha=150, gap=52, length=16):
    for x in range(20, W, gap):
        y = TOP + 70 + (x * 7) % 50
        sh.stroke([(x, y), (x + length, y)], 2.2, color, alpha)


def tufts(sh, step=130):
    for x in range(40, W, step):
        bg.grass_tuft(sh, x + sh.rng.uniform(-20, 20), TOP + 4, sh.rng.uniform(0.8, 1.2))


def gray(c, k=0.0):
    """색을 회색으로 (k 만큼 색을 남긴다)."""
    v = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    return tuple(int(v + (ch - v) * k) for ch in c)


# ================================================================ 에피 0 흑백 숲
def w0():
    """색을 빼앗긴 숲: 준비 화면 숲과 같은 짜임을 잿빛으로."""
    sky = gradient([(0, (206, 204, 212)), (0.5, (228, 226, 230)), (0.78, (238, 236, 236)), (1, (232, 232, 230))])
    sh = sheet(seed=5001)
    clouds(sh, ((520, 140, 120, 34, (200, 198, 206)), (930, 90, 150, 40, (196, 196, 204)), (1180, 230, 90, 26, (204, 202, 210)),
                (300, 270, 70, 20, (210, 208, 214))))
    sh.wash(170, 130, 46, 46, (236, 236, 238), alpha=230, layers=3, blur=3)
    sh.ellipse(170, 130, 40, 40, 2.6, SOFT, 180)
    sky.alpha_composite(sh.result())
    far = sheet(seed=5002)
    hy = hills(far, (198, 196, 206), 400, 150, 640, 34, 0.6)
    for x in range(60, W, 230):
        far.wash(x, hy(x) - 26, 18, 22, (184, 186, 186), alpha=150, layers=2, blur=3)
        far.stroke([(x, hy(x) + 4), (x, hy(x) - 10)], 2.2, SOFT, 160)
    hills(far, (190, 194, 192), 470, 160, 1280 / 3, 22, 2.0)
    mid = sheet(seed=5003)
    g = GROUND_Y + 6
    for kind, x, hgt, size, tint in (('leafy', 80, 300, 88, (196, 192, 198)), ('pine', 300, 260, 66, (176, 182, 180)),
                                     ('leafy', 560, 340, 96, (188, 186, 194)), ('pine', 760, 230, 56, (182, 186, 192)),
                                     ('leafy', 980, 280, 84, (200, 194, 192)), ('pine', 1170, 300, 70, (184, 182, 190))):
        if kind == 'leafy':
            bg.leafy_tree(mid, x, g, hgt, size, tint)
        else:
            bg.pine_tree(mid, x, g - 2, hgt, size, tint)
    bushes(mid, ((200, 34, (190, 194, 192)), (450, 40, (200, 196, 200)), (680, 28, (188, 192, 198)), (880, 36, (190, 194, 192)),
                 (1080, 30, (200, 196, 200))))
    gr = sheet(GH, 5004)
    ground_base(gr, (232, 232, 230), (204, 206, 204), (214, 210, 206))
    dashes(gr, SOFT)
    tufts(gr)
    for x in (300, 820):
        bg.rock(gr, x, TOP + 8, 22, 12, (196, 194, 202))
    return sky, far, mid, gr


# ================================================================ 에피 1 불타던 언덕
EMBER = (244, 140, 70)


def dead_tree(sh, x, g, hgt, seed):
    """불에 그을린 앙상한 나무: 까만 줄기와 갈래 가지."""
    trunk = (86, 70, 80)
    sh.stroke([(x - 7, g), (x - 4, g - hgt)], 9, trunk, 255, amp=1.0)
    sh.stroke([(x - 11, g), (x - 7, g - hgt * 0.6), (x - 5, g - hgt)], 3.4, amp=1.0)
    sh.stroke([(x + 3, g), (x + 1, g - hgt * 0.6), (x - 2, g - hgt)], 3.4, amp=1.0)
    for k, (t, d, ln) in enumerate(((0.45, -1, 0.35), (0.6, 1, 0.3), (0.78, -1, 0.25), (0.86, 1, 0.2))):
        y = g - hgt * t
        end = (x + d * hgt * ln, y - hgt * ln * 0.7)
        sh.stroke([(x - 3, y), ((x + end[0]) / 2, y - hgt * ln * 0.2), end], 4.2, trunk, 255, amp=0.8)
        sh.stroke([(x - 3, y), ((x + end[0]) / 2, y - hgt * ln * 0.2), end], 2.0, amp=0.8)


def smoke(sh, x, y, h, seed):
    for k in range(5):
        sh.wash(x + 14 * math.sin(k * 1.3 + seed), y - k * h / 5, 26 + k * 6, 20 + k * 4, (150, 136, 150), alpha=120 - k * 12,
                layers=2, blur=6)


def w1():
    sky = gradient([(0, (124, 84, 118)), (0.38, (206, 112, 104)), (0.62, (244, 160, 110)), (0.8, (252, 206, 150)),
                    (1, (240, 200, 160))])
    sh = sheet(seed=5101)
    sh.wash(980, 300, 90, 90, (255, 200, 120), alpha=170, layers=3, blur=10)   # 뿌연 해
    sh.wash(980, 300, 44, 44, (255, 226, 170), alpha=230, layers=3, blur=4)
    clouds(sh, ((420, 130, 160, 40, (150, 110, 130)), (800, 80, 180, 44, (160, 110, 120)), (1180, 190, 100, 30, (170, 120, 130))))
    sky.alpha_composite(sh.result())
    far = sheet(seed=5102)
    # 먼 화산: 꼭대기에서 붉은 빛과 연기
    cone = [(160, 430), (300, 250), (350, 250), (500, 430)]
    f = Sheet(W, H, seed=5103)
    f.fill_poly(cone + [(500, H), (160, H)], (150, 96, 110), 255)
    f.wash(325, 270, 60, 30, (240, 120, 80), alpha=200, layers=3, blur=6)
    far.masked(f, bg.poly_mask((W, H), cone + [(500, H), (160, H)]))
    far.stroke(cone, 2.6, SOFT, 190, amp=1.4)
    smoke(far, 325, 230, 160, 1)
    far.wash(325, 252, 30, 12, (255, 170, 90), alpha=230, layers=2, blur=3)
    hy = hills(far, (196, 110, 104), 410, 170, 640, 34, 1.4, fill=(208, 140, 126))
    for x in (720, 1040):
        smoke(far, x, hy(x) - 10, 120, x)
    hills(far, (214, 136, 110), 478, 170, 1280 / 3, 20, 0.4, fill=(222, 160, 130))
    mid = sheet(seed=5104)
    g = GROUND_Y + 6
    for x, hgt in ((110, 250), (420, 300), (690, 220), (1000, 280), (1210, 230)):
        dead_tree(mid, x, g, hgt, x)
    for x, r in ((260, 30), (560, 36), (850, 30), (1110, 34)):   # 연기 나는 바위
        bg.rock(mid, x, GROUND_Y, r, r * 0.6, (150, 120, 130))
        mid.wash(x, GROUND_Y - r * 0.4, r * 0.4, r * 0.2, EMBER, alpha=180, layers=2, blur=3)
        smoke(mid, x, GROUND_Y - r - 20, 100, x)
    for i in range(26):   # 날리는 불똥
        x, y = mid.rng.uniform(0, W), mid.rng.uniform(250, 540)
        mid.wash(x, y, 2.4, 2.4, (255, 190, 110), alpha=230, layers=1, blur=0.8)
    gr = sheet(GH, 5105)
    ground_base(gr, (220, 196, 184), (190, 150, 140), (200, 170, 150))
    for x0 in (90, 410, 760, 1080):   # 용암 틈
        crack = [(x0, TOP + 60), (x0 + 40, TOP + 76), (x0 + 70, TOP + 66), (x0 + 120, TOP + 90)]
        gr.stroke(crack, 7, (236, 110, 70), 220, amp=0.8)
        gr.stroke(crack, 2.4, (255, 220, 150), 240, amp=0.8)
    dashes(gr, (150, 120, 130))
    for i in range(16):
        gr.wash(gr.rng.uniform(0, W), gr.rng.uniform(TOP + 30, GH - 10), 2.6, 2.6, EMBER, alpha=220, layers=1, blur=0.8)
    for x in (260, 940):
        bg.rock(gr, x, TOP + 8, 22, 12, (150, 120, 130))
    return sky, far, mid, gr


# ================================================================ 에피 2 덩굴 늪
SWAMP = (100, 150, 104)


def swamp_tree(sh, x, g, hgt, crown, seed):
    """늘어진 덩굴이 주렁주렁한 늪 나무."""
    bg.leafy_tree(sh, x, g, hgt, crown, (120, 170, 120))
    cy = g - hgt + crown * 0.9
    for k in range(7):
        vx = x - crown * 0.8 + k * crown * 0.27
        ln = crown * (0.6 + 0.5 * math.sin(k * 2.1 + seed))
        vine = bezier((vx, cy + crown * 0.3), (vx + 6, cy + crown * 0.3 + ln * 0.4), (vx - 6, cy + crown * 0.3 + ln * 0.7),
                      (vx + 2, cy + crown * 0.3 + ln), 12)
        sh.stroke(vine, 2.4, (70, 120, 80), 220, amp=0.6)
        for j in (4, 8, 12):
            px, py = vine[j]
            sh.wash(px + 4, py, 4, 2.6, (130, 190, 120), alpha=230, layers=1, blur=0.6)


def reeds(sh, x, y, n=4, hgt=60):
    for k in range(n):
        dx = (k - n / 2) * 7
        top = (x + dx + (k % 2) * 5, y - hgt * (0.7 + 0.1 * k))
        sh.stroke([(x + dx, y), top], 2.4, (90, 120, 90), 240, amp=0.6)
        if k % 2 == 0:
            sh.wash(top[0], top[1] + 10, 3.6, 10, (150, 110, 90), alpha=240, layers=1, blur=0.6)


def w2():
    sky = gradient([(0, (150, 176, 164)), (0.45, (196, 214, 186)), (0.75, (222, 230, 200)), (1, (214, 226, 196))])
    sh = sheet(seed=5201)
    for x, y in ((300, 260), (760, 200), (1100, 300)):   # 안개
        sh.wash(x, y, 260, 40, (236, 242, 230), alpha=140, layers=3, blur=10)
    clouds(sh, ((560, 110, 150, 36, (176, 200, 180)), (1000, 80, 130, 34, (170, 196, 186))))
    sky.alpha_composite(sh.result())
    far = sheet(seed=5202)
    hy = hills(far, (130, 172, 140), 420, 160, 640, 30, 0.2, fill=(160, 190, 160))
    for x in range(40, W, 140):   # 먼 나무 실루엣
        far.wash(x, hy(x) - 30, 26, 34, (110, 150, 120), alpha=180, layers=2, blur=3)
        far.stroke([(x, hy(x) + 4), (x, hy(x) - 12)], 2.2, SOFT, 160)
    for x in (200, 640, 1080):
        far.wash(x, 470, 300, 30, (236, 242, 230), alpha=150, layers=3, blur=10)
    hills(far, (140, 180, 130), 486, 160, 1280 / 3, 16, 1.8, fill=(170, 196, 150))
    mid = sheet(seed=5203)
    g = GROUND_Y + 6
    for x, hgt, crown in ((120, 310, 96), (520, 340, 104), (930, 300, 92), (1220, 260, 80)):
        swamp_tree(mid, x, g, hgt, crown, x)
    for x in (300, 380, 700, 780, 1080):
        reeds(mid, x, GROUND_Y + 4, 5, 70)
    bushes(mid, ((240, 30, (120, 170, 110)), (650, 36, (110, 160, 110)), (1010, 30, (130, 176, 120))))
    gr = sheet(GH, 5204)
    ground_base(gr, (182, 196, 160), (140, 160, 120), None)
    for x, y, rx in ((180, TOP + 70, 130), (620, TOP + 100, 160), (1060, TOP + 64, 120)):   # 물웅덩이와 연잎
        gr.wash(x, y, rx, 18, (92, 120, 110), alpha=230, layers=3, blur=3)
        gr.stroke(ellipse_points(x, y, rx, 18, 40), 2.2, SOFT, 180, amp=0.8)
        for k in range(3):
            lx = x - rx * 0.5 + k * rx * 0.5
            pad = ellipse_points(lx, y - 2 + (k % 2) * 6, 16, 6, 20, 0.4, 2 * math.pi - 0.8)
            gr.fill_poly(pad, (120, 180, 110), 240)
            gr.stroke(pad, 1.8, (60, 110, 70), 220, amp=0.3)
            if k == 1:
                bg.flower(gr, lx + 4, y - 6, PASTEL['pink'])
    for x in (420, 860, 1220):
        reeds(gr, x, TOP + 30, 4, 40)
    dashes(gr, (110, 130, 100))
    tufts(gr, 170)
    return sky, far, mid, gr


# ================================================================ 에피 3 얼어붙은 호수
def snow_pine(sh, x, g, hgt, width):
    bg.pine_tree(sh, x, g, hgt, width, (150, 186, 214))
    for t in range(3):   # 가지 위 눈
        base_y = g - hgt * 0.18 - t * hgt * 0.24
        top_y = base_y - hgt * (0.36 - t * 0.04)
        hw = width * (1 - t * 0.26)
        sh.wash(x - hw * 0.15, (base_y + top_y) / 2 - 4, hw * 0.45, 6, WHITE, alpha=240, layers=2, blur=1.5)
    sh.wash(x, g - hgt * 0.78, 6, 8, WHITE, alpha=240, layers=1, blur=1)


def w3():
    sky = gradient([(0, (170, 196, 236)), (0.5, (210, 228, 248)), (0.8, (236, 244, 252)), (1, (230, 240, 250))])
    sh = sheet(seed=5301)
    sh.wash(200, 120, 40, 40, (255, 252, 236), alpha=240, layers=3, blur=3)
    sh.ellipse(200, 120, 36, 36, 2.4, SOFT, 170)
    clouds(sh, ((560, 120, 140, 34, (200, 214, 240)), (980, 90, 160, 40, (210, 220, 244))))
    for i in range(50):   # 눈송이
        sh.wash(sh.rng.uniform(0, W), sh.rng.uniform(0, 520), 2.2, 2.2, WHITE, alpha=230, layers=1, blur=0.6)
    sky.alpha_composite(sh.result())
    far = sheet(seed=5302)
    for x0, top, w in ((-60, 230, 380), (260, 180, 440), (640, 240, 360), (930, 200, 420)):   # 눈 덮인 산
        peak = (x0 + w / 2, top)
        mtn = [(x0, 470), peak, (x0 + w, 470)]
        f = Sheet(W, H, seed=5303 + x0)
        f.fill_poly(mtn, (176, 196, 226), 255)
        f.wash(peak[0] + w * 0.15, 400, w * 0.25, 70, (150, 172, 210), alpha=180, layers=2, blur=6)
        f.fill_poly([(peak[0] - w * 0.16, top + 70), peak, (peak[0] + w * 0.16, top + 70), (peak[0] + w * 0.06, top + 56),
                     (peak[0] - w * 0.04, top + 74)], (250, 252, 255), 255)
        far.masked(f, bg.poly_mask((W, H), mtn))
        far.stroke(mtn, 2.4, SOFT, 180, amp=1.2)
    hills(far, (220, 232, 246), 480, 200, 1280 / 3, 14, 0.8, fill=(238, 244, 252))
    mid = sheet(seed=5304)
    g = GROUND_Y + 6
    for x, hgt, w in ((70, 300, 70), (240, 240, 56), (560, 320, 74), (820, 260, 60), (1060, 300, 70), (1220, 220, 54)):
        snow_pine(mid, x, g - 2, hgt, w)
    for x, r in ((400, 30), (700, 24), (940, 34)):   # 얼음 덩이
        blk = [(x - r, GROUND_Y + 2), (x - r * 0.7, GROUND_Y - r), (x + r * 0.2, GROUND_Y - r * 1.3), (x + r, GROUND_Y - r * 0.6),
               (x + r * 0.9, GROUND_Y + 2)]
        cut.filled(mid, blk, (180, 220, 236), 230, WHITE, 5305 + x, width=2.8)
    gr = sheet(GH, 5306)
    ground_base(gr, (226, 238, 248), (190, 214, 236), None)
    for x in range(0, W + 200, 200):   # 언 호수 반들반들
        gr.wash(x, TOP + 90, 180, 34, (180, 212, 236), alpha=160, layers=2, blur=5)
    for x0 in (120, 480, 860, 1150):   # 얼음 금
        gr.stroke([(x0, TOP + 70), (x0 + 30, TOP + 90), (x0 + 24, TOP + 116), (x0 + 60, TOP + 130)], 1.8, (140, 170, 210), 220, amp=0.3)
        gr.stroke([(x0 + 30, TOP + 90), (x0 + 70, TOP + 84)], 1.6, (140, 170, 210), 200, amp=0.3)
    for x in (300, 700, 1000):   # 눈더미
        gr.wash(x, TOP + 26, 70, 14, WHITE, alpha=240, layers=2, blur=2)
    for i in range(12):
        bg.sparkle_stroke(gr, gr.rng.uniform(0, W), gr.rng.uniform(TOP + 40, GH - 10), 5, WHITE, 230, 1.6)
    return sky, far, mid, gr


# ================================================================ 에피 4 바람 골짜기
def wind_line(sh, x, y, ln, alpha=170, curl=True):
    pts = bezier((x, y), (x + ln * 0.3, y - 10), (x + ln * 0.6, y + 10), (x + ln, y), 20)
    if curl:
        cx, cy = pts[-1]
        pts += [(cx + math.cos(a) * 12 * (1 - a / 8), cy - 12 + math.sin(a) * 12 * (1 - a / 8)) for a in [k * 0.4 for k in range(1, 16)]]
    sh.stroke(pts, 2.2, (170, 180, 210), alpha, amp=0.4)


def leaning_tree(sh, x, g, hgt, crown, tint):
    """바람에 한쪽으로 쏠린 나무."""
    top = (x - hgt * 0.35, g - hgt)
    sh.stroke(bezier((x - 10, g), (x - 10, g - hgt * 0.5), (top[0] + 20, top[1] + 40), (top[0] + 10, top[1] + crown * 0.5), 20), 4)
    sh.stroke(bezier((x + 10, g), (x + 6, g - hgt * 0.5), (top[0] + 36, top[1] + 50), (top[0] + 24, top[1] + crown * 0.5), 20), 4)
    sh.wash(top[0], top[1], crown * 1.2, crown * 0.6, tint, alpha=210, layers=4, blur=4)
    sh.stroke(ellipse_points(top[0], top[1], crown * 1.2, crown * 0.62, 60), 4.0)


def w4():
    sky = gradient([(0, (140, 188, 232)), (0.5, (196, 224, 246)), (0.8, (236, 244, 236)), (1, (228, 238, 220))])
    sh = sheet(seed=5401)
    clouds(sh, ((380, 110, 200, 30, PASTEL['sky']), (900, 160, 220, 28, PASTEL['lavender'])))
    for x, y, ln in ((120, 220, 160), (560, 260, 200), (980, 230, 170), (700, 90, 140)):
        wind_line(sh, x, y, ln)
    sky.alpha_composite(sh.result())
    far = sheet(seed=5402)
    for d in (-1, 1):   # 양옆 골짜기 벼랑
        x0 = 0 if d < 0 else W
        edge = [(x0 - d * (340 - 60 * math.sin(y / 70) - 30 * math.sin(y / 23)), y) for y in range(120, 520, 20)]
        wall = edge + [(x0, 520), (x0, 120)]
        f = Sheet(W, H, seed=5403 + d)
        f.fill_poly(wall, (170, 176, 196), 255)
        for y in range(160, 520, 70):
            f.wash(x0 - d * 120, y, 100, 30, (200, 206, 220), alpha=180, layers=2, blur=5)
        far.masked(f, bg.poly_mask((W, H), wall))
        far.stroke(edge, 2.6, SOFT, 190, amp=1.2)
    hy = hills(far, (150, 196, 150), 470, 170, 640, 24, 0.5, fill=(176, 210, 166))
    for x in (480, 820):   # 먼 풍차
        y = hy(x)
        far.stroke([(x - 8, y), (x - 4, y - 60), (x + 4, y - 60), (x + 8, y)], 2.2, SOFT, 200, amp=0.4)
        for a in (0.4, 2.0, 3.6, 5.2):
            far.stroke([(x, y - 60), (x + math.cos(a) * 30, y - 60 + math.sin(a) * 30)], 2.0, SOFT, 200, amp=0.2)
    mid = sheet(seed=5404)
    g = GROUND_Y + 6
    for x, hgt, crown, tint in ((160, 260, 60, PASTEL['mint']), (600, 300, 70, (170, 214, 150)), (1080, 250, 58, PASTEL['mint'])):
        leaning_tree(mid, x, g, hgt, crown, tint)
    x = 10.0
    while x < W:   # 바람에 눕는 긴 풀: 포기마다 간격·키·눕는 정도·잎 수가 다르고, 군데군데 비어 있다
        r = mid.rng
        n = r.choice((1, 2, 2, 3, 3, 4, 5))
        hgt = r.uniform(18, 46)
        lean = r.uniform(0.5, 1.1)
        for k in range(n):
            bx = x + k * r.uniform(4, 9)
            h = hgt * r.uniform(0.6, 1.15)
            l = h * lean * r.uniform(0.7, 1.2)
            mid.stroke(bezier((bx, GROUND_Y + 4), (bx - l * 0.1, GROUND_Y - h * 0.5), (bx - l * 0.45, GROUND_Y - h * 0.85),
                              (bx - l * 0.8, GROUND_Y - h), 10), r.uniform(1.8, 2.6), (110, 150, 110), r.randint(170, 230), amp=0.3)
        x += r.uniform(28, 120) if r.random() > 0.15 else r.uniform(140, 220)
    for i in range(14):   # 날리는 잎
        x, y = mid.rng.uniform(0, W), mid.rng.uniform(260, 520)
        mid.wash(x, y, 6, 3, (130, 190, 120), alpha=230, layers=1, blur=0.6)
    for x, y in ((300, 400), (850, 360)):
        wind_line(mid, x, y, 150, 200)
    gr = sheet(GH, 5405)
    ground_base(gr, (214, 236, 204), (170, 210, 160), (226, 220, 190))
    for x in range(30, W, 46):
        y = TOP + 50 + (x * 13) % 90
        gr.stroke(bezier((x, y), (x - 6, y - 8), (x - 14, y - 12), (x - 24, y - 14), 8), 2.0, (120, 160, 110), 200, amp=0.2)
    tufts(gr, 150)
    return sky, far, mid, gr


# ================================================================ 에피 5 모래 들판
def cactus(sh, x, g, hgt):
    green = (150, 190, 130)
    body = [(x - 14, g)] + bezier((x - 14, g), (x - 16, g - hgt), (x + 16, g - hgt), (x + 14, g), 20)
    cut.filled(sh, body, green, 240, (200, 230, 180), int(x), width=3.0, solid=True)
    for d, y0, up in ((-1, 0.5, 0.25), (1, 0.62, 0.2)):
        y = g - hgt * y0
        arm = [(x + d * 12, y), (x + d * 30, y), (x + d * 30, y - hgt * up)]
        sh.stroke(arm, 14, green, 255, amp=0.3)
        sh.stroke([(x + d * 12, y + 7), (x + d * 37, y + 7), (x + d * 37, y - hgt * up)], 2.6, amp=0.3)
        sh.stroke([(x + d * 12, y - 7), (x + d * 23, y - 7), (x + d * 23, y - hgt * up)], 2.6, amp=0.3)
        sh.stroke(ellipse_points(x + d * 30, y - hgt * up, 7, 4, 16, math.pi, math.pi), 2.6)


def w5():
    sky = gradient([(0, (240, 180, 120)), (0.45, (250, 214, 160)), (0.75, (255, 236, 196)), (1, (250, 230, 190))])
    sh = sheet(seed=5501)
    sh.wash(1040, 150, 70, 70, (255, 240, 180), alpha=240, layers=3, blur=4)
    sh.wash(1040, 150, 120, 120, (255, 220, 140), alpha=120, layers=3, blur=12)
    sh.ellipse(1040, 150, 64, 64, 2.6, SOFT, 170)
    for k in range(12):
        a = 2 * math.pi * k / 12
        sh.stroke([(1040 + math.cos(a) * 82, 150 + math.sin(a) * 82), (1040 + math.cos(a) * 104, 150 + math.sin(a) * 104)], 2.4,
                  (240, 180, 110), 200)
    clouds(sh, ((380, 130, 120, 24, PASTEL['peach']),))
    sky.alpha_composite(sh.result())
    far = sheet(seed=5502)
    for x0, w, top in ((120, 220, 330), (900, 180, 350)):   # 먼 메사
        mesa = [(x0, 470), (x0 + 30, top), (x0 + w - 30, top), (x0 + w, 470)]
        cut.filled(far, mesa, (214, 150, 120), 230, (236, 180, 150), 5503 + x0, width=2.4)
        far.stroke([(x0 + 40, top + 40), (x0 + w - 40, top + 44)], 1.6, (180, 120, 100), 180, amp=0.6)
    hills(far, (236, 196, 140), 430, 170, 640, 30, 1.0, fill=(240, 210, 160))
    hills(far, (244, 210, 150), 490, 190, 1280 / 3, 18, 2.4, fill=(246, 222, 170))
    mid = sheet(seed=5504)
    for x, hgt in ((140, 150), (470, 110), (760, 170), (1150, 130)):
        cactus(mid, x, GROUND_Y + 4, hgt)
    for x, r in ((300, 26), (620, 20), (960, 30)):
        bg.rock(mid, x, GROUND_Y + 2, r, r * 0.6, (214, 170, 140))
    for x, y in ((240, 420), (880, 380)):   # 모래바람
        mid.stroke(bezier((x, y), (x + 60, y - 10), (x + 120, y + 10), (x + 180, y), 16), 2.0, (230, 190, 140), 180, amp=0.3)
    gr = sheet(GH, 5505)
    ground_base(gr, (246, 228, 180), (236, 206, 150), None)
    for row in range(5):   # 모래 물결
        y = TOP + 40 + row * 26
        gr.stroke([(x, y + 4 * math.sin(x / 40 + row)) for x in range(0, W + 20, 20)], 1.8, (214, 180, 130), 180, amp=0.3)
    for i in range(18):
        gr.wash(gr.rng.uniform(0, W), gr.rng.uniform(TOP + 30, GH - 10), 3, 2, (190, 160, 130), alpha=220, layers=1, blur=0.6)
    return sky, far, mid, gr


# ================================================================ 에피 6 구름 다리
def puff_row(sh, y, xs, r, tint, line=True):
    for x in xs:
        sh.wash(x, y, r * 1.3, r * 0.8, tint, alpha=200, layers=3, blur=5)
        sh.wash(x - r * 0.3, y - r * 0.3, r * 0.6, r * 0.4, WHITE, alpha=200, layers=2, blur=4)
        if line:
            sh.stroke(ellipse_points(x, y, r * 1.3, r * 0.8, 30, math.pi * 1.05, math.pi * 0.9), 2.4, SOFT, 170, amp=0.6)


def w6():
    sky = gradient([(0, (120, 160, 230)), (0.45, (176, 204, 244)), (0.8, (226, 234, 252)), (1, (236, 240, 252))])
    sh = sheet(seed=5601)
    for k, c in enumerate(((240, 150, 160), (250, 200, 140), (240, 230, 150), (170, 220, 170), (160, 200, 240), (190, 170, 230))):
        r = 470 - k * 16   # 무지개
        sh.stroke(ellipse_points(820, 560, r, r * 0.8, 80, math.pi * 1.08, math.pi * 0.62), 14, c, 150, amp=0.4)
    for i in range(30):
        bg.sparkle_stroke(sh, sh.rng.uniform(0, W), sh.rng.uniform(20, 300), sh.rng.uniform(3, 6), WHITE, 200, 1.4)
    sky.alpha_composite(sh.result())
    far = sheet(seed=5602)
    puff_row(far, 420, range(-40, W + 120, 150), 80, (226, 230, 248))
    puff_row(far, 470, range(30, W + 120, 170), 70, (240, 242, 252))
    mid = sheet(seed=5603)
    for x in (130, 420, 760, 1100):   # 구름 위 떠 있는 작은 구름섬
        puff_row(mid, 330 + (x % 3) * 30, (x - 40, x + 40), 36, (246, 246, 255))
    for x in range(-20, W + 80, 120):   # 다리 난간 기둥과 밧줄
        mid.stroke([(x, GROUND_Y + 4), (x, GROUND_Y - 60)], 6, (190, 150, 110), 255, amp=0.2)
        mid.stroke([(x - 3, GROUND_Y + 4), (x - 3, GROUND_Y - 60)], 1.8, PLUM, 200, amp=0.2)
        mid.stroke(bezier((x, GROUND_Y - 56), (x + 40, GROUND_Y - 36), (x + 80, GROUND_Y - 36), (x + 120, GROUND_Y - 56), 16),
                   2.4, (170, 130, 100), 230, amp=0.3)
    gr = sheet(GH, 5604)
    gr.fill_poly([(0, TOP), (W, TOP), (W, GH), (0, GH)], (244, 244, 252), 255)
    for x in range(0, W + 160, 130):   # 구름 바닥
        gr.wash(x, TOP + 90, 90, 50, (220, 226, 246), alpha=160, layers=2, blur=6)
    # 나무 널판 다리: 위에서 비스듬히 내려다본 바닥. 널판은 먼 쪽(위)으로 갈수록 좁아져 화면 가운데 소실점으로 모인다
    far_y, near_y, vx, squeeze = TOP + 2, TOP + 112, W / 2, 0.8   # 유닛이 서는 줄(먼 줄 ~ 가까운 줄)을 다 덮는다
    step = 58
    for i, x in enumerate(range(-step * 2, W + step * 2, step)):
        x0, x1 = x + 3, x + step - 3
        quad = [(vx + (x0 - vx) * squeeze, far_y), (vx + (x1 - vx) * squeeze, far_y), (x1, near_y), (x0, near_y)]
        f = Sheet(W, GH, seed=5610 + i)
        f.fill_poly(quad, (214, 176, 134) if i % 3 else (206, 166, 124), 255)
        f.wash((x0 + x1) / 2 * 0.9 + vx * 0.1, far_y + 14, step * 0.6, 14, (170, 130, 100), alpha=150, layers=2, blur=3)  # 먼 쪽 그늘
        gr.img.alpha_composite(f.img)
        gr.stroke(quad + [quad[0]], 2.0, PLUM, 210, amp=0.3)
        mx = (x0 + x1) / 2
        gr.stroke([(vx + (mx - 8 - vx) * 0.86, far_y + 40), (mx - 8 + (mx - vx) * 0.02, far_y + 70)], 1.4, (170, 130, 100), 190, amp=0.2)
    gr.stroke([(0, far_y), (W, far_y)], 3.6, amp=1.0, taper=False)                  # 먼 쪽 가장자리
    gr.stroke([(0, near_y + 2), (W, near_y + 2)], 6, (160, 120, 90), 255, amp=0.6, taper=False)   # 가까운 쪽 들보
    gr.stroke([(0, near_y + 6), (W, near_y + 6)], 2.6, amp=0.8, taper=False)
    for x in range(40, W, 200):
        gr.wash(x, TOP + 140, 60, 16, WHITE, alpha=230, layers=2, blur=4)
    return sky, far, mid, gr


# ================================================================ 에피 7 남자의 작업실
INKS = [(222, 84, 96), (70, 170, 108), (72, 124, 214), (234, 186, 58), (60, 182, 194), (196, 82, 172), (60, 52, 74)]


def bottle(sh, x, base, w, h, color, seed):
    body = [(x - w / 2, base), (x - w / 2, base - h * 0.7), (x - w * 0.22, base - h * 0.82), (x - w * 0.22, base - h),
            (x + w * 0.22, base - h), (x + w * 0.22, base - h * 0.82), (x + w / 2, base - h * 0.7), (x + w / 2, base)]
    cut.filled(sh, body, (240, 240, 248), 220, None, seed, width=2.6)
    sh.fill_poly([(x - w / 2 + 3, base - 2), (x - w / 2 + 3, base - h * 0.5), (x + w / 2 - 3, base - h * 0.5), (x + w / 2 - 3, base - 2)],
                 color, 220)
    sh.fill_poly([(x - w * 0.2, base - h), (x - w * 0.2, base - h * 1.12), (x + w * 0.2, base - h * 1.12), (x + w * 0.2, base - h)],
                 (176, 128, 92), 255)


def w7():
    sky = gradient([(0, (214, 196, 176)), (0.6, (232, 218, 198)), (1, (226, 210, 190))])   # 작업실 벽
    sh = sheet(seed=5701)
    for x in range(0, W, 64):   # 벽지 줄무늬
        sh.stroke([(x, 0), (x, H)], 10, (238, 226, 208), 120, amp=0.4, taper=False)
    win = [(860, 60), (1140, 60), (1140, 300), (860, 300)]   # 창문: 바깥은 밤하늘
    f = Sheet(W, H, seed=5702)
    f.fill_poly(win, (70, 64, 116), 255)
    f.wash(1060, 120, 30, 30, (255, 244, 210), alpha=230, layers=2, blur=2)
    sh.masked(f, bg.poly_mask((W, H), win))
    for i in range(12):
        bg.sparkle_stroke(sh, 880 + sh.rng.uniform(0, 240), 80 + sh.rng.uniform(0, 200), 3, WHITE, 220, 1.4)
    sh.stroke(win + [win[0]], 8, (176, 128, 92), 255, amp=0.3)
    sh.stroke([(1000, 60), (1000, 300)], 6, (176, 128, 92), 255, amp=0.3)
    sh.stroke([(860, 180), (1140, 180)], 6, (176, 128, 92), 255, amp=0.3)
    sh.stroke(win + [win[0]], 2.4, amp=0.3)
    for x, y, w, h in ((180, 90, 150, 110), (380, 120, 100, 80)):   # 벽에 붙인 스케치
        cut.filled(sh, [(x, y), (x + w, y + 6), (x + w - 4, y + h), (x - 4, y + h - 4)], (250, 248, 240), 255, None, x, width=2.2,
                   solid=True)
        sh.stroke(ellipse_points(x + w / 2, y + h / 2, w * 0.25, h * 0.25, 20), 1.6, (120, 110, 130), 180, amp=1.4)
        sh.wash(x + w / 2, y + 4, 5, 5, (222, 84, 96), alpha=255, layers=1, blur=0.5)
    sky.alpha_composite(sh.result())
    far = sheet(seed=5703)
    for y in (330, 450):   # 선반 두 칸
        far.fill_poly([(-10, y), (W + 10, y), (W + 10, y + 16), (-10, y + 16)], (176, 128, 92), 255)
        far.stroke([(-10, y), (W + 10, y)], 2.4, SOFT, 220, amp=0.6, taper=False)
        far.stroke([(-10, y + 16), (W + 10, y + 16)], 2.0, SOFT, 200, amp=0.6, taper=False)
    for i, x in enumerate(range(60, W, 90)):   # 잉크병과 책
        if i % 3 == 2:
            for k in range(3):
                far.fill_poly([(x - 20 + k * 14, 330), (x - 20 + k * 14, 260 - k * 10), (x - 8 + k * 14, 260 - k * 10), (x - 8 + k * 14, 330)],
                              INKS[(i + k) % 6], 220)
                far.stroke([(x - 20 + k * 14, 330), (x - 20 + k * 14, 260 - k * 10), (x - 8 + k * 14, 260 - k * 10), (x - 8 + k * 14, 330)],
                           2.0, SOFT, 200, amp=0.3)
        else:
            bottle(far, x, 330, 40, 56, INKS[i % 7], 5704 + i)
        bottle(far, x + 40, 450, 34, 46, INKS[(i + 3) % 7], 5750 + i)
    mid = sheet(seed=5705)
    jx = 200   # 붓통
    jar = [(jx - 50, GROUND_Y + 4), (jx - 46, GROUND_Y - 110), (jx + 46, GROUND_Y - 110), (jx + 50, GROUND_Y + 4)]
    for k, c in enumerate(INKS[:5]):
        bx = jx - 34 + k * 17
        mid.stroke([(bx, GROUND_Y - 60), (bx - 10 + k * 5, GROUND_Y - 230)], 6, (190, 150, 110), 255, amp=0.2)
        mid.wash(bx - 10 + k * 5, GROUND_Y - 238, 6, 14, c, alpha=240, layers=2, blur=1)
    cut.filled(mid, jar, (200, 210, 230), 230, WHITE, 5706, width=3.0)
    for x, n in ((640, 4), (1080, 3)):   # 책 더미
        for k in range(n):
            y = GROUND_Y + 4 - k * 26
            w = 150 - k * 14
            book = [(x - w / 2, y), (x - w / 2, y - 24), (x + w / 2, y - 24), (x + w / 2, y)]
            cut.filled(mid, book, INKS[(k + x // 100) % 6], 220, None, 5707 + x + k, width=2.6, solid=True)
            mid.stroke([(x - w / 2 + 6, y - 6), (x + w / 2 - 6, y - 6)], 1.6, (250, 244, 228), 230, amp=0.2)
    for x, ang, c in ((400, -1.25, (234, 186, 58)), (860, -1.9, (72, 124, 214))):   # 세워 둔 큰 연필
        ln = 260
        tip = (x + math.cos(ang) * ln, GROUND_Y + math.sin(ang) * ln)
        mid.stroke([(x, GROUND_Y), tip], 22, c, 255, amp=0.2)
        mid.stroke([(x - 11, GROUND_Y), (tip[0] - 11, tip[1])], 2.4, amp=0.2)
        mid.stroke([(x + 11, GROUND_Y), (tip[0] + 11, tip[1])], 2.4, amp=0.2)
    gr = sheet(GH, 5708)
    ground_base(gr, (214, 172, 128), (196, 150, 110), None)   # 책상 나무판
    for y in range(TOP + 24, GH, 22):   # 나뭇결
        gr.stroke([(x, y + 3 * math.sin(x / 90 + y)) for x in range(0, W + 20, 20)], 1.6, (180, 134, 96), 170, amp=0.4)
    for i in range(9):   # 물감 얼룩
        x, y = gr.rng.uniform(40, W - 40), gr.rng.uniform(TOP + 40, GH - 20)
        c = INKS[i % 7]
        gr.wash(x, y, gr.rng.uniform(14, 30), gr.rng.uniform(6, 12), c, alpha=200, layers=2, blur=1.5)
        gr.splatter(x, y, 30, c, count=5, size=(1.5, 3.5), alpha=210)
    return sky, far, mid, gr


WORLDS = (w0, w1, w2, w3, w4, w5, w6, w7)


def main():
    want = [int(a) for a in sys.argv[1:]] or range(len(WORLDS))
    for w in want:
        sky, far, mid, gr = WORLDS[w]()
        layers = {'sky': sky, 'far': far.result(), 'mid': mid.result(), 'ground': gr.result()}
        for name, img in layers.items():
            if w == 0:   # 흑백 숲: 남은 색(나무 줄기 등)까지 모두 잿빛으로
                img = desaturate(img)
            save(img.convert('RGB') if name == 'sky' else img, f'w{w}_{name}.png')
            if name != 'sky' and w > 0:   # 준비 화면은 층이 옆으로 끝없이 흘러가서, 거울로 붙인 두 배 폭 이음매 없는 한 장
                save(mirror_tile(img), f'w{w}_{name}_tile.png')


def mirror_tile(img):
    """그림 + 좌우 뒤집은 그림을 이어 붙인 두 배 폭 한 장 (양 끝과 가운데 이음매가 꼭 맞아 끝없이 이어 그릴 수 있다)."""
    from PIL import ImageOps
    out = Image.new('RGBA', (img.width * 2, img.height), (0, 0, 0, 0))
    out.paste(img, (0, 0))
    out.paste(ImageOps.mirror(img), (img.width, 0))
    return out


def desaturate(img):
    img = img.convert('RGBA')
    g = img.convert('L')
    out = Image.merge('RGBA', (g, g, g, img.getchannel('A')))
    return out


if __name__ == '__main__':
    main()
