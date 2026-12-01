"""에피 1~7 잡몹 그림 (image/monster/*.png). 에피 0 운반자(tools/gen_cutscene.py carrier)와 같은 그림체:
보랏빛 펜 선, 수채 번짐, 몸에 그 지역의 색을 담아 나른다 (담은 색 = 원소). 모두 왼쪽(아군 쪽)을 본다.

에피마다 생김새가 다르고, 같은 에피 안에서는 담은 색만 다르다.
- 에피 1 불타던 언덕   ember_*  숯덩이: 갈라진 틈으로 색이 이글이글, 머리에 불씨
- 에피 2 덩굴 늪       frog_*   개구리: 배에 색이 출렁, 등에 색 점
- 에피 3 얼어붙은 호수 snow_*   눈덩이: 두 덩이 눈사람, 아래 덩이 속에 언 색, 머리에 고드름
- 에피 4 바람 골짜기   kite_*   연: 색 종이 연, 리본 꼬리
- 에피 5 모래 들판     cactus_* 선인장: 몸 속에 색 즙, 머리에 색 꽃
- 에피 6 구름 다리     cloud_*  비구름: 아래가 색으로 물들고 색 빗방울이 똑똑
- 에피 7 남자의 작업실 tube_*   물감 튜브: 띠에 색, 꾹 짜낸 물감 방울

실행:  python tools/gen_monsters.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gen_cutscene as cut  # noqa: E402
import gen_title_bg as bg  # noqa: E402
from gen_boss import tube as arm_tube  # noqa: E402
from sketch import Sheet, bezier, PLUM, WATERCOLOR  # noqa: E402

OUT = os.path.join(cut.ROOT, 'image', 'monster')
WHITE = (255, 255, 255)
BODY = (250, 246, 252)
EYE = (44, 34, 58)
CHEEK = (248, 170, 180)
COL = {'red': WATERCOLOR['red'], 'green': WATERCOLOR['green'], 'blue': WATERCOLOR['blue'],
       'yellow': (234, 186, 58), 'cyan': (60, 182, 194), 'magenta': (196, 82, 172)}


def dark(c, k=0.72):
    return tuple(int(v * k) for v in c)


def light(c, k=0.55):
    return tuple(int(v + (255 - v) * k) for v in c)


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print('saved monster/' + name, img.size)


def masked_fill(sh, pts, paint, seed):
    """pts 윤곽 안쪽에만 paint(f) 로 칠한다 (f: 같은 크기 새 도화지)."""
    f = Sheet(sh.w, sh.h, seed=seed)
    paint(f)
    sh.masked(f, bg.poly_mask((sh.w, sh.h), pts))


def eyes(sh, xs, y, r=5, white_ring=False):
    """동그란 눈 (윤기 점). white_ring: 어두운 몸 위라 흰자를 먼저 깐다."""
    for ex in xs:
        if white_ring:
            sh.wash(ex, y, r * 1.9, r * 2.0, WHITE, alpha=255, layers=1, blur=0.6)
        sh.wash(ex, y, r, r * 1.2, EYE, alpha=255, layers=1, blur=0.6)
        sh.wash(ex - r * 0.3, y - r * 0.5, r * 0.32, r * 0.32, WHITE, alpha=255, layers=1, blur=0.2)


def cheeks(sh, xs, y, r=6):
    for ex in xs:
        sh.wash(ex, y, r, r * 0.58, CHEEK, alpha=170, layers=1, blur=1.5)


def smile(sh, x, y, w=6, width=2.4, color=None):
    sh.stroke(bezier((x - w, y), (x - w * 0.4, y + w * 0.8), (x + w * 0.4, y + w * 0.8), (x + w, y), 8), width,
              color)


def roundish(cx, cy, rx, ry, n=60, wob=0.04, k=3, phase=0.0):
    return [(cx + math.cos(a) * rx * (1 + wob * math.sin(k * a + phase)), cy + math.sin(a) * ry * (1 + wob * math.sin(k * a + phase)))
            for a in [2 * math.pi * i / n for i in range(n)]]


# ================================================================ 에피 1 숯덩이
def ember(color, seed):
    """울퉁불퉁한 숯덩이. 갈라진 틈과 배 속에서 담은 색이 이글이글, 머리엔 작은 불씨, 짧은 두 발."""
    w, h = 180, 180
    sh = Sheet(w, h, seed=seed)
    sh.line = PLUM
    cx, cy = 90, 100
    coal = (78, 70, 88)
    for d in (-1, 1):   # 발
        foot = roundish(cx + d * 22, cy + 52, 14, 8, 24)
        cut.filled(sh, foot, (96, 88, 104), 240, None, seed + 5 + d, width=2.6)
    body = [(x, y) for x, y in roundish(cx, cy, 56, 50, 40, wob=0.09, k=5, phase=seed)]
    def paint(f):
        f.fill_poly(body, coal, 255)
        f.wash(cx + 4, cy + 18, 42, 26, color, alpha=230, layers=3, blur=4)      # 배 속에서 이글이글
        f.wash(cx + 6, cy + 22, 20, 12, light(color, 0.5), alpha=220, layers=2, blur=3)
        f.wash(cx - 26, cy - 26, 16, 10, (140, 130, 150), alpha=200, layers=2, blur=2)   # 윤기
    masked_fill(sh, body, paint, seed + 1)
    for i, (x0, y0, x1, y1) in enumerate(((cx - 30, cy + 2, cx - 6, cy + 30), (cx + 20, cy - 20, cx + 38, cy + 8),
                                          (cx + 8, cy + 14, cx + 30, cy + 34))):   # 갈라진 틈
        crack = [(x0, y0), ((x0 + x1) / 2 + 6, (y0 + y1) / 2 - 4), (x1, y1)]
        sh.stroke(crack, 5.5, color, 235, amp=0.6)
        sh.stroke(crack, 2.0, light(color, 0.7), 240, amp=0.6)
    sh.stroke(body + [body[0]], 3.8)
    # 머리 불씨
    tx, ty = cx + 6, cy - 46
    fl = bezier((tx - 12, ty), (tx - 16, ty - 18), (tx - 2, ty - 22), (tx, ty - 36), 14) + \
        bezier((tx, ty - 36), (tx + 6, ty - 22), (tx + 16, ty - 16), (tx + 12, ty), 14)[1:]
    cut.filled(sh, fl, color, 240, light(color, 0.6), seed + 7, width=2.6)
    sh.wash(tx, ty - 8, 4, 6, (255, 246, 220), alpha=220, layers=1, blur=1.5)
    eyes(sh, (cx - 36, cx - 12), cy - 12, 5, white_ring=True)
    sh.stroke(bezier((cx - 26, cy + 8), (cx - 22, cy + 3), (cx - 16, cy + 3), (cx - 12, cy + 8), 8), 2.4, (240, 230, 240))
    for x, y in ((cx - 62, cy - 30), (cx + 54, cy - 44)):
        bg.sparkle_stroke(sh, x, y, 5, light(color, 0.3), 220, 1.8)
    return sh.result(crop=True)


# ================================================================ 에피 2 개구리
def frog(color, seed):
    """통통한 개구리. 둥근 눈이 머리 위로 톡, 배에 담은 색이 출렁, 등에 색 점. 쪼그려 앉아 있다."""
    w, h = 190, 170
    sh = Sheet(w, h, seed=seed)
    sh.line = PLUM
    cx, cy = 96, 96
    for d, (lx, ly) in ((-1, (cx - 46, cy + 48)), (1, (cx + 48, cy + 44))):   # 뒷다리
        leg = roundish(lx + d * 4, ly - 6, 26, 16, 30)
        cut.filled(sh, leg, light(color, 0.75), 240, None, seed + 3 + d, width=3.0)
    body = [(cx + math.cos(a) * 64 * (1 + 0.05 * math.sin(2 * a)), cy + math.sin(a) * (44 if math.sin(a) < 0 else 50))
            for a in [2 * math.pi * i / 60 for i in range(60)]]
    def paint(f):
        f.fill_poly(body, BODY, 250)
        f.wash(cx + 4, cy + 26, 52, 24, color, alpha=255, layers=3, blur=3)     # 배 속에 담긴 색
        for x, y, r in ((cx + 30, cy - 26, 9), (cx + 46, cy - 6, 6), (cx + 12, cy - 34, 6)):   # 등 점
            f.wash(x, y, r, r, color, alpha=220, layers=2, blur=1.5)
        f.wash(cx - 30, cy - 20, 16, 9, WHITE, alpha=220, layers=2, blur=2)
    masked_fill(sh, body, paint, seed + 1)
    surface = [(x, cy + 10 + 3.5 * math.sin((x - cx) / 8)) for x in range(cx - 54, cx + 58, 4)]
    sh.stroke(surface, 2.2, dark(color), 230, amp=0.4)
    sh.stroke(body + [body[0]], 3.8)
    for ex in (cx - 40, cx - 4):   # 머리 위로 톡 튀어나온 눈
        bump = roundish(ex, cy - 44, 17, 16, 30)
        cut.filled(sh, bump, BODY, 250, None, seed + 9 + ex, width=3.2)
        eyes(sh, (ex - 2,), cy - 44, 6)
    for d in (-1, 1):   # 앞발
        hand = roundish(cx - 26 + d * 18, cy + 48, 11, 6, 20)
        cut.filled(sh, hand, BODY, 250, None, seed + 20 + d, width=2.6)
    sh.stroke(bezier((cx - 60, cy - 8), (cx - 44, cy + 6), (cx - 20, cy + 8), (cx - 4, cy - 2), 14), 2.6)   # 넓은 입
    cheeks(sh, (cx - 52, cy + 8), cy - 8, 6)
    return sh.result(crop=True)


# ================================================================ 에피 3 눈덩이
def snow(color, seed):
    """두 덩이 눈사람. 아래 덩이 속에 담은 색이 꽁꽁 얼어 비치고, 나뭇가지 팔, 머리엔 색 고드름 모자."""
    w, h = 180, 200
    sh = Sheet(w, h, seed=seed)
    sh.line = PLUM
    cx = 90
    snowc = (246, 250, 255)
    for d in (-1, 1):   # 나뭇가지 팔 (몸 뒤)
        sx, sy = cx + d * 34, 118
        arm = [(sx, sy), (sx + d * 30, sy - 18), (sx + d * 50, sy - 30)]
        sh.stroke(arm, 4.2, (120, 92, 80), 255, amp=0.6)
        sh.stroke([arm[1], (arm[1][0] + d * 8, arm[1][1] - 16)], 3.0, (120, 92, 80), 255, amp=0.5)
    low = roundish(cx, 140, 52, 46, 50, wob=0.03)
    def paint_low(f):
        f.fill_poly(low, snowc, 255)
        f.wash(cx + 6, 150, 32, 24, color, alpha=230, layers=3, blur=4)          # 언 색
        f.wash(cx + 10, 146, 12, 8, light(color, 0.6), alpha=220, layers=2, blur=2)
        f.wash(cx - 22, 118, 16, 9, WHITE, alpha=230, layers=2, blur=2)
    masked_fill(sh, low, paint_low, seed + 1)
    for x0, y0 in ((cx - 4, 132), (cx + 18, 148), (cx - 4, 160)):   # 얼음 금
        sh.stroke([(x0, y0), (x0 + 8, y0 + 6), (x0 + 4, y0 + 14)], 1.6, light(color, 0.3), 220, amp=0.3)
    sh.stroke(low + [low[0]], 3.6)
    head = roundish(cx - 4, 78, 38, 34, 44, wob=0.03)
    def paint_head(f):
        f.fill_poly(head, snowc, 255)
        f.wash(cx + 16, 92, 16, 10, (210, 224, 244), alpha=200, layers=2, blur=3)
        f.wash(cx - 18, 62, 10, 7, WHITE, alpha=230, layers=2, blur=2)
    masked_fill(sh, head, paint_head, seed + 2)
    sh.stroke(head + [head[0]], 3.6)
    # 고드름 모자: 뾰족한 얼음 셋
    for i, (dx, hgt) in enumerate(((-18, 22), (-2, 32), (14, 20))):
        x = cx - 4 + dx
        spike = [(x - 9, 50 - abs(dx) * 0.15), (x, 50 - hgt - abs(dx) * 0.15), (x + 9, 50 - abs(dx) * 0.15)]
        cut.filled(sh, spike, color, 235, light(color, 0.6), seed + 4 + i, width=2.4)
    eyes(sh, (cx - 26, cx - 6), 76, 4.5)
    sh.stroke([(cx - 24, 90), (cx - 40, 94), (cx - 24, 96)], 3.0, (232, 140, 72), 255, amp=0.2)   # 당근 코 (왼쪽으로)
    cheeks(sh, (cx - 36, cx + 6), 88, 5)
    for x, y in ((cx - 70, 40), (cx + 66, 70), (cx - 62, 150)):
        bg.sparkle_stroke(sh, x, y, 5, (200, 226, 250), 220, 1.8)
    return sh.result(crop=True)


# ================================================================ 에피 4 연
def kite(color, seed):
    """마름모 종이 연. 네 칸 중 두 칸이 담은 색, 가운데 얼굴, 아래로 나비 매듭 꼬리가 바람에 살랑."""
    w, h = 190, 220
    sh = Sheet(w, h, seed=seed)
    sh.line = PLUM
    cx, cy = 96, 78
    top, left, bottom, right = (cx + 4, cy - 66), (cx - 58, cy - 2), (cx - 2, cy + 74), (cx + 60, cy + 4)
    # 꼬리 (뒤)
    tail = bezier(bottom, (bottom[0] + 40, bottom[1] + 30), (bottom[0] - 30, bottom[1] + 70), (bottom[0] + 30, bottom[1] + 120), 30)
    sh.stroke(tail, 2.4, PLUM, 230, amp=0.5)
    for i in (9, 18, 27):
        x, y = tail[i]
        for d in (-1, 1):
            bow = [(x, y), (x + d * 14, y - 8), (x + d * 14, y + 8)]
            cut.filled(sh, bow, color if i != 18 else light(color, 0.5), 235, None, seed + i + d, width=2.0)
    kite_pts = [top, left, bottom, right]
    poly = []
    for a, b in zip(kite_pts, kite_pts[1:] + kite_pts[:1]):
        poly += [(a[0] + (b[0] - a[0]) * k / 10, a[1] + (b[1] - a[1]) * k / 10 + 2 * math.sin(k)) for k in range(10)]
    def paint(f):
        f.fill_poly(poly, (252, 248, 240), 255)
        f.fill_poly([top, (cx + 1, cy + 1), right], color, 225)          # 오른쪽 위 칸
        f.fill_poly([left, (cx + 1, cy + 1), bottom], color, 225)        # 왼쪽 아래 칸
        f.wash(cx + 26, cy - 22, 22, 18, light(color, 0.4), alpha=150, layers=2, blur=3)
        f.wash(cx - 24, cy + 26, 20, 16, dark(color, 0.85), alpha=120, layers=2, blur=3)
    masked_fill(sh, poly, paint, seed + 1)
    sh.stroke([top, bottom], 2.2, (150, 120, 100), 230, amp=0.4)     # 살대
    sh.stroke([left, right], 2.2, (150, 120, 100), 230, amp=0.4)
    sh.stroke(poly + [poly[0]], 3.4)
    face = roundish(cx - 6, cy + 2, 26, 22, 30)
    cut.filled(sh, face, (252, 248, 240), 250, None, seed + 30, width=2.4)
    eyes(sh, (cx - 18, cx - 2), cy - 2, 4)
    smile(sh, cx - 10, cy + 10, 4)
    cheeks(sh, (cx - 26, cx + 6), cy + 6, 4.5)
    for i in range(3):   # 바람 줄
        y = 150 + i * 18
        sh.stroke(bezier((6, y), (30, y - 8), (50, y + 8), (70, y), 12), 1.6, (190, 180, 210), 180, amp=0.3)
    return sh.result(crop=True)


# ================================================================ 에피 5 선인장
def cactus(color, seed):
    """통통한 선인장. 몸 속에 담은 색 즙이 비치고, 머리엔 색 꽃, 두 팔을 번쩍. 가시가 송송."""
    w, h = 180, 210
    sh = Sheet(w, h, seed=seed)
    sh.line = PLUM
    cx = 92
    skin = (214, 230, 196)
    for d, (ax, ay, up) in ((-1, (cx - 30, 124, 44)), (1, (cx + 30, 110, 36))):   # 팔: 옆으로 나와 위로 꺾인 둥근 관
        center = bezier((ax, ay), (ax + d * 30, ay + 4), (ax + d * 30, ay - 10), (ax + d * 28, ay - up), 24)
        arm = arm_tube(center, 20, 18)
        cap = roundish(center[-1][0], center[-1][1], 9.5, 9.5, 20)
        cut.filled(sh, cap, skin, 255, None, seed + 52 + d, width=3.0, solid=True)
        cut.filled(sh, arm, skin, 255, None, seed + 50 + d, width=0, solid=True)
        n = len(arm) // 2
        sh.stroke(arm[:n - 1], 3.0)              # 끝(둥근 손)과 몸 쪽은 열어 둔다
        sh.stroke(arm[n + 1:], 3.0)
    body = [(cx + math.cos(a) * 40 * (1 + 0.03 * math.sin(4 * a)), 130 + math.sin(a) * (76 if math.sin(a) < 0 else 62))
            for a in [2 * math.pi * i / 60 for i in range(60)]]
    def paint(f):
        f.fill_poly(body, skin, 255)
        f.wash(cx + 4, 160, 30, 30, color, alpha=230, layers=3, blur=4)            # 담은 색 즙
        f.wash(cx - 18, 90, 10, 22, (240, 248, 232), alpha=220, layers=2, blur=2)
    masked_fill(sh, body, paint, seed + 1)
    for dx in (-18, 0, 18):   # 세로 골
        sh.stroke([(cx + dx, 70 + abs(dx) * 0.6), (cx + dx * 1.1, 130), (cx + dx, 186 - abs(dx) * 0.4)], 1.6,
                  (150, 176, 132), 200, amp=0.4)
    sh.stroke(body + [body[0]], 3.6)
    for i in range(14):   # 가시
        a = 2 * math.pi * i / 14 + 0.2
        x, y = cx + math.cos(a) * 41, 130 + math.sin(a) * (77 if math.sin(a) < 0 else 63)
        sh.stroke([(x, y), (x + math.cos(a) * 8, y + math.sin(a) * 8)], 1.4, PLUM, 220, amp=0.1)
    # 머리 꽃
    fx, fy = cx + 6, 54
    for i in range(5):
        a = 2 * math.pi * i / 5 - 0.3
        petal = roundish(fx + math.cos(a) * 10, fy + math.sin(a) * 9, 9, 7, 20)
        cut.filled(sh, petal, color, 240, light(color, 0.5), seed + 40 + i, width=2.0)
    sh.wash(fx, fy, 5, 5, (250, 226, 120), alpha=255, layers=1, blur=0.6)
    eyes(sh, (cx - 22, cx - 2), 104, 4.5)
    smile(sh, cx - 12, 118, 4)
    cheeks(sh, (cx - 30, cx + 6), 114, 4.5)
    return sh.result(crop=True)


# ================================================================ 에피 6 비구름
def cloud(color, seed):
    """뭉게뭉게 비구름. 아래쪽이 담은 색으로 물들고, 색 빗방울이 똑똑 떨어진다."""
    w, h = 200, 180
    sh = Sheet(w, h, seed=seed)
    sh.line = PLUM
    cx, cy = 100, 80
    for i, (x, r) in enumerate(((cx - 34, 6), (cx + 2, 7.5), (cx + 36, 5.5))):   # 빗방울 (뒤)
        for j, yy in enumerate((cy + 64, cy + 92)):
            if (i + j) % 2:
                continue
            rr = r * (1 - 0.25 * j)
            drop = [(x + j * 6 + math.sin(a) * rr * min(1.0, (1 - math.cos(a)) * 0.9), yy - math.cos(a) * rr * 1.5)
                    for a in [2 * math.pi * k / 28 for k in range(28)]]
            cut.filled(sh, drop, color, 235, light(color, 0.6), seed + 10 + i * 2 + j, width=2.0)
    puffs = ((cx - 46, cy + 10, 30), (cx - 18, cy - 18, 36), (cx + 22, cy - 22, 34), (cx + 50, cy + 6, 30), (cx, cy + 20, 40))
    outline = []
    for k in range(120):
        a = 2 * math.pi * k / 120
        best = 0
        for px, py, r in puffs:   # 둥근 뭉치들의 바깥 둘레
            dx, dy = math.cos(a), math.sin(a)
            ox, oy = px - cx, py - cy
            b = ox * dx + oy * dy
            c = ox * ox + oy * oy - r * r
            disc = b * b - c
            if disc >= 0:
                best = max(best, b + math.sqrt(disc))
        outline.append((cx + math.cos(a) * best, cy + min(math.sin(a) * best, 44)))
    def paint(f):
        f.fill_poly(outline, (250, 250, 255), 255)
        f.wash(cx, cy + 40, 76, 22, color, alpha=230, layers=3, blur=5)            # 아래가 색으로 물든다
        f.wash(cx - 24, cy - 30, 22, 12, WHITE, alpha=230, layers=2, blur=3)
    masked_fill(sh, outline, paint, seed + 1)
    sh.stroke(outline + [outline[0]], 3.6)
    eyes(sh, (cx - 30, cx - 6), cy + 2, 4.5)
    smile(sh, cx - 18, cy + 16, 4)
    cheeks(sh, (cx - 42, cx + 6), cy + 12, 5)
    return sh.result(crop=True)


# ================================================================ 에피 7 물감 튜브
def tube(color, seed):
    """세워 둔 물감 튜브. 몸통 띠가 담은 색, 머리 뚜껑에서 물감이 꾹 짜여 나와 방울로 맺혔다. 끝은 접혀 있다."""
    w, h = 160, 220
    sh = Sheet(w, h, seed=seed)
    sh.line = PLUM
    cx = 80
    body = bezier((cx - 30, 70), (cx - 40, 130), (cx - 44, 170), (cx - 44, 196), 20) + \
        [(cx - 44, 196), (cx + 44, 196)] + bezier((cx + 44, 196), (cx + 44, 170), (cx + 40, 130), (cx + 30, 70), 20)
    metal = (234, 232, 240)
    def paint(f):
        f.fill_poly(body, metal, 255)
        f.fill_poly([(cx - 46, 120), (cx + 46, 120), (cx + 46, 166), (cx - 46, 166)], color, 230)   # 색 띠
        f.wash(cx - 20, 100, 8, 40, WHITE, alpha=200, layers=2, blur=2)
        f.wash(cx + 22, 150, 14, 30, (200, 196, 214), alpha=150, layers=2, blur=3)
    masked_fill(sh, body, paint, seed + 1)
    sh.stroke([(cx - 40, 120), (cx + 40, 120)], 2.0, dark(color), 220, amp=0.3)
    sh.stroke([(cx - 43, 166), (cx + 43, 166)], 2.0, dark(color), 220, amp=0.3)
    sh.stroke(body + [body[0]], 3.6)
    sh.stroke([(cx - 44, 204), (cx + 44, 204)], 6, (214, 210, 222), 255, amp=0.3)   # 접힌 끝
    sh.stroke([(cx - 46, 200), (cx + 46, 200), (cx + 46, 208), (cx - 46, 208), (cx - 46, 200)], 2.4, amp=0.3)
    cap = [(cx - 16, 70), (cx - 14, 50), (cx + 14, 50), (cx + 16, 70)]
    cut.filled(sh, cap, (120, 110, 140), 245, None, seed + 3, width=2.8)
    # 짜낸 물감 방울
    blob = bezier((cx - 10, 50), (cx - 30, 40), (cx - 16, 14), (cx + 2, 20), 14) + \
        bezier((cx + 2, 20), (cx + 18, 4), (cx + 30, 34), (cx + 10, 50), 14)[1:]
    cut.filled(sh, blob, color, 245, light(color, 0.6), seed + 4, width=2.6)
    sh.wash(cx - 4, 26, 4, 3, WHITE, alpha=230, layers=1, blur=0.8)
    eyes(sh, (cx - 22, cx - 2), 100, 4.5)
    smile(sh, cx - 12, 110, 4)
    cheeks(sh, (cx - 30, cx + 6), 108, 4.5)
    return sh.result(crop=True)


# ================================================================ 7-7 그 남자
def man_battle():
    """7-7 잉크통 지킴이 뒤에 선 남자 (컷씬 man.png 를 왼쪽을 보게 뒤집고, 앞으로 뻗은 손에 검정 잉크 붓,
    몸 쪽 손에 빼앗은 색이 묻은 팔레트). 전투에서 부위를 고쳐 그린다."""
    from PIL import Image, ImageOps
    src = ImageOps.mirror(Image.open(os.path.join(cut.ROOT, 'image', 'cutscene', 'man.png')).convert('RGBA'))
    pad = 70
    w, h = src.width + pad * 2, src.height + 30
    sh = Sheet(w, h, seed=2501)
    sh.line = (150, 132, 190)
    base = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    base.alpha_composite(src, (pad, 30))
    hx, hy = pad + 30, 30 + 200        # 앞으로 뻗은 손 (뒤집힌 그림에서 왼쪽)
    # 붓: 손에서 앞 위로, 끝에 검정 잉크가 맺혀 똑똑
    handle = [(hx + 10, hy + 14), (hx - 52, hy - 70)]
    sh.stroke(handle, 9, (176, 128, 92), 255, amp=0.2)
    sh.stroke(handle, 2.0, (150, 132, 190), 230, amp=0.2)
    tip = bezier((hx - 48, hy - 66), (hx - 70, hy - 76), (hx - 80, hy - 100), (hx - 76, hy - 118), 12) +         bezier((hx - 76, hy - 118), (hx - 60, hy - 100), (hx - 46, hy - 90), (hx - 56, hy - 62), 12)[1:]
    cut.filled(sh, tip, (44, 38, 56), 255, (90, 80, 110), 2502, width=2.4)
    for i, (x, y, r) in enumerate(((hx - 84, hy - 96, 5), (hx - 88, hy - 76, 4), (hx - 86, hy - 56, 3))):
        drop = [(x + math.sin(a) * r * min(1.0, (1 - math.cos(a)) * 0.9), y - math.cos(a) * r * 1.5)
                for a in [2 * math.pi * k / 24 for k in range(24)]]
        cut.filled(sh, drop, (44, 38, 56), 250, None, 2503 + i, width=1.6)
    # 팔레트: 몸 쪽 손 (외투 앞)
    px, py = pad + 150, 30 + 250
    pal = roundish(px, py, 40, 26, 40, wob=0.06, k=3, phase=1.0)
    cut.filled(sh, pal, (236, 210, 170), 250, None, 2510, width=2.6, solid=True)
    for i, (dx, dy, c) in enumerate(((-18, -8, 'red'), (0, -12, 'yellow'), (18, -6, 'green'), (-8, 8, 'blue'), (14, 10, 'magenta'))):
        sh.wash(px + dx, py + dy, 7, 5, COL[c], alpha=245, layers=2, blur=0.8)
    base.alpha_composite(sh.result())
    return base


MOBS = {   # 이름 → (그리는 함수, 담은 색들)
    'ember': (ember, ('red', 'yellow')),
    'frog': (frog, ('green', 'magenta')),
    'snow': (snow, ('blue', 'cyan')),
    'kite': (kite, ('yellow', 'green')),
    'cactus': (cactus, ('red', 'magenta', 'yellow')),
    'cloud': (cloud, ('blue', 'yellow', 'cyan')),
    'tube': (tube, ('red', 'green', 'blue', 'yellow', 'cyan', 'magenta')),
}


def main():
    for i, (name, (fn, colors)) in enumerate(MOBS.items()):
        for j, c in enumerate(colors):
            save(fn(COL[c], 2001 + i * 40 + j * 7), f'{name}_{c}.png')
    save(man_battle(), 'man.png')


if __name__ == '__main__':
    main()
