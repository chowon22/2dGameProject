"""에피 1~7 보스 그림 (image/boss/*.png). 에피 0 보스(tools/gen_boss.py)와 같은 방식:
부위마다 보스마다 같은 크기 도화지에 제자리에 한 장씩 (부위마다 따로 흐려지고 사라진다), 빛 테두리 *_glow.png 도.
모두 왼쪽(아군 쪽)을 보고, 그림체는 그 에피 잡몹(tools/gen_monsters.py)과 맞춘다.

META: 부위 그림 이름 → data/monsters.toml part (도화지 PIL 좌표). 그림과 함께 고친다.
  z 그리는 순서(작을수록 뒤) / pivot 휘두르는 축 / point 체력바 자리 / hit 화살 겨눌 곳 / center 탑 칸 가운데

에피마다 중간보스(N-4)와 최종보스(N-7)는 생김새도 짜임도 다르다:
- 1-4 숯불 거북   (핵 + 한 부위가 감쌈): 머리(감쌈), 등 화산(뒤, 원거리), 등껍질 핵
- 1-7 잿불 새     (핵 + 세 부위가 감쌈): 부리, 불 날개, 번개 꼬리, 몸통 핵
- 2-4 늪 뱀       (탑): 꼬리 똬리 → 몸통 똬리 → 머리
- 2-7 식충 꽃 여왕 (핵 + 세 부위가 감쌈): 덩굴 채찍, 가시 잎, 독 꽃가루 주머니, 꽃 머리 핵
- 3-4 얼음 게     (핵 없음): 큰 집게, 작은 집게, 등딱지 — 모두 부숴야
- 3-7 서리 해파리 (핵 + 촉수 셋이 감쌈): 얼음 촉수, 물 촉수, 긴 촉수, 갓 핵
- 4-4 꼬리연 세 자매 (핵 없음): 큰 연, 가오리 연, 작은 연 — 한 얼레에 묶였다
- 4-7 풍차 거인   (핵 + 한 부위가 감쌈): 돌 주먹(감쌈), 풍차 날개(뒤, 원거리), 몸통 핵
- 5-4 모래 전갈   (핵 + 집게가 감쌈): 집게, 독 꼬리(원거리), 몸통 핵
- 5-7 모래시계 거인 (탑): 아래 유리 → 허리 → 위 유리
- 6-4 천둥 북 구름 (핵 + 북 둘이 감쌈): 왼 북, 오른 북, 구름 핵
- 6-7 하늘 고래   (핵 + 세 부위가 감쌈): 지느러미, 꼬리, 물기둥, 몸 핵
- 7-4 연필 지우개 자 (핵 없음): 연필, 지우개, 자
- 7-7 잉크통 지킴이 (핵 + 네 부위가 감쌈): 붓 팔, 펜 팔, 팔레트 날개, 물감 꼬리, 잉크통 핵

실행:  python tools/gen_boss_ep.py [이름 앞부분 ...]   (주면 그 보스만)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gen_cutscene as cut  # noqa: E402
import gen_title_bg as bg  # noqa: E402
from gen_boss import tube, flame, ink_drop, save, save_part  # noqa: E402
from gen_monsters import COL, BODY, WHITE, dark, light, eyes, cheeks, roundish, masked_fill  # noqa: E402
from sketch import Sheet, bezier, PLUM  # noqa: E402

RED, GREEN, BLUE = COL['red'], COL['green'], COL['blue']
YELLOW, CYAN, MAGENTA = COL['yellow'], COL['cyan'], COL['magenta']
COAL = (78, 70, 88)
META = {}


def sheet(w, h, seed):
    sh = Sheet(w, h, seed=seed)
    sh.line = PLUM
    return sh


def part(name, **m):
    META[name] = m


def brow(sh, x0, y0, x1, y1, width=3.0):
    sh.stroke([(x0, y0), (x1, y1)], width, amp=0.3)


def open_tube(sh, center, w0, w1, color, seed, width=3.4, light_c=None, alpha=235):
    """몸 뒤에서 뻗어 나온 관 (팔·목·꼬리). 몸 쪽 끝은 몸에 묻히므로 양옆 선만."""
    arm = tube(center, w0, w1)
    f = Sheet(*bg_size(), seed=seed)
    f.fill_poly(arm, color, alpha)
    if light_c:
        mx, my = center[len(center) // 2]
        f.wash(mx, my - w0 * 0.2, w0 * 0.9, w0 * 0.3, light_c, alpha=170, layers=2, blur=2)
    sh.masked(f, bg.poly_mask((sh.w, sh.h), arm))
    n = len(arm) // 2
    sh.stroke(arm[2:n], width)
    sh.stroke(arm[n:-2], width)
    return arm


_SIZE = [460, 400]


def bg_size():
    return _SIZE


def bolt(base, ang, ln, w):
    """base 에서 ang 쪽으로 뻗는 번개 모양 (꺾인 칼날, 끝이 뾰족)."""
    shape = [(0, -w), (0, w * 0.6), (0.42, w * 0.1), (0.40, w * 0.9), (1.0, -w * 0.2), (0.55, -w * 0.1), (0.57, -w * 0.9)]
    ca, sa = math.cos(ang), math.sin(ang)
    return [(base[0] + u * ln * ca - v * sa, base[1] + u * ln * sa + v * ca) for u, v in shape]


def drop_pts(x, y, r):
    return [(x + math.sin(a) * r * min(1.0, (1 - math.cos(a)) * 0.9), y - math.cos(a) * r * 1.5)
            for a in [2 * math.pi * k / 32 for k in range(32)]]


# ================================================================ 1-4 숯불 거북
def turtle():
    """숯덩이 같은 거북. 등껍질 틈마다 노란 불씨가 번쩍, 등 위엔 작은 화산이 부글부글, 긴 목 끝 머리는 빨갛게 달아올랐다."""
    W, H = _SIZE[:] = 460, 400
    sx, sy = 268, 290    # 등껍질 아래 가운데

    # 등 화산 (뒤): 등껍질 위에 앉은 원뿔, 꼭대기에서 용암이 넘친다
    sh = sheet(W, H, 3101)
    cone = [(sx - 62, sy - 96), (sx - 22, sy - 176), (sx + 16, sy - 178), (sx + 60, sy - 98)]
    cone = bezier(cone[0], (sx - 44, sy - 130), (sx - 30, sy - 160), cone[1], 16) + [cone[2]] + \
        bezier(cone[2], (sx + 30, sy - 156), (sx + 44, sy - 126), cone[3], 16)
    def paint(f):
        f.fill_poly(cone, COAL, 255)
        f.wash(sx, sy - 120, 40, 30, (110, 100, 120), alpha=200, layers=2, blur=3)
    masked_fill(sh, cone, paint, 3102)
    lava = bezier((sx - 22, sy - 176), (sx - 30, sy - 150), (sx - 10, sy - 140), (sx - 16, sy - 112), 12) + \
        bezier((sx - 16, sy - 112), (sx + 2, sy - 124), (sx + 6, sy - 150), (sx + 16, sy - 178), 12)[1:]
    cut.filled(sh, lava, RED, 245, (250, 196, 96), 3103, width=0)
    sh.stroke(cone, 3.6)
    flame(sh, sx - 3, sy - 172, 0.42, 3104)
    for i, (x, y) in enumerate(((sx - 50, sy - 228), (sx + 40, sy - 240), (sx - 4, sy - 262))):   # 튀는 불똥
        cut.filled(sh, roundish(x, y, 6, 6, 16), RED, 240, (250, 196, 96), 3105 + i, width=2.0)
    save_part(sh.result(), 'turtle_volcano')
    part('turtle_volcano', z=-1, pivot=[sx, sy - 100], point=[sx + 70, sy - 196], hit=[sx - 64, sy - 270, sx + 64, sy - 96])

    # 머리 (등껍질 앞 아래에서 뻗은 긴 목)
    sh = sheet(W, H, 3121)
    neck = bezier((sx - 110, sy - 14), (sx - 160, sy - 20), (sx - 170, sy - 70), (sx - 196, sy - 86), 24)
    open_tube(sh, neck, 46, 40, (104, 94, 112), 3122, light_c=(150, 120, 130))
    hx, hy = sx - 214, sy - 96
    head = roundish(hx, hy, 48, 36, 50, wob=0.05)
    def paint(f):
        f.fill_poly(head, (104, 94, 112), 255)
        f.wash(hx - 6, hy + 10, 40, 22, RED, alpha=210, layers=3, blur=4)      # 빨갛게 달아오른 볼과 입
        f.wash(hx - 14, hy - 18, 16, 8, (160, 150, 170), alpha=200, layers=2, blur=2)
    masked_fill(sh, head, paint, 3123)
    sh.stroke(head + [head[0]], 3.8)
    sh.stroke(bezier((hx - 46, hy + 8), (hx - 30, hy + 20), (hx - 6, hy + 18), (hx + 10, hy + 10), 12), 3.0)   # 꾹 다문 입
    eyes(sh, (hx - 20,), hy - 10, 6.5, white_ring=True)
    brow(sh, hx - 36, hy - 30, hx - 10, hy - 22)
    for i, (x, y) in enumerate(((hx - 56, hy + 16), (hx - 64, hy + 4))):   # 콧김 불씨
        bg.sparkle_stroke(sh, x, y, 5, (255, 200, 120), 230, 2.0)
    save_part(sh.result(), 'turtle_head')
    part('turtle_head', z=0, pivot=[sx - 110, sy - 16], point=[hx, hy - 56], hit=[hx - 50, hy - 40, hx + 50, hy + 38])

    # 등껍질 (핵): 둥근 껍질, 판 사이 틈마다 노란 불씨. 아래로 짧은 네 다리
    sh = sheet(W, H, 3141)
    for i, lx in enumerate((sx - 92, sx - 40, sx + 40, sx + 96)):   # 다리
        leg = roundish(lx, sy + 26, 24, 30, 30, wob=0.05)
        cut.filled(sh, leg, (104, 94, 112), 250, (150, 140, 160), 3142 + i, width=3.2, solid=True)
        for k in (-1, 0, 1):
            sh.stroke([(lx + k * 10, sy + 46), (lx + k * 10, sy + 54)], 2.2, amp=0.1)
    shell = bezier((sx - 150, sy + 4), (sx - 150, sy - 150), (sx + 150, sy - 150), (sx + 150, sy + 4), 50)
    rim = bezier((sx + 150, sy + 4), (sx + 60, sy + 26), (sx - 60, sy + 26), (sx - 150, sy + 4), 30)[1:]
    outline = shell + rim
    def paint(f):
        f.fill_poly(outline, COAL, 255)
        f.wash(sx, sy - 50, 110, 60, (98, 88, 106), alpha=220, layers=3, blur=6)
        f.wash(sx - 60, sy - 90, 40, 18, (140, 130, 150), alpha=200, layers=2, blur=3)   # 윤기
    masked_fill(sh, outline, paint, 3143)
    plates = (((sx - 30, sy - 104), (sx + 34, sy - 104), (sx + 46, sy - 50), (sx, sy - 24), (sx - 44, sy - 50)),)
    hexa = plates[0]
    cracks = [list(hexa) + [hexa[0]],
              [hexa[0], (sx - 70, sy - 104)], [hexa[1], (sx + 74, sy - 100)], [hexa[2], (sx + 120, sy - 30)],
              [hexa[4], (sx - 116, sy - 36)], [hexa[3], (sx, sy + 12)],
              [(sx - 70, sy - 104), (sx - 116, sy - 36)], [(sx + 74, sy - 100), (sx + 120, sy - 30)]]
    for c in cracks:   # 판 사이 틈: 노란 불씨가 이글
        sh.stroke(c, 8, YELLOW, 220, amp=0.5)
        sh.stroke(c, 2.6, (255, 244, 190), 240, amp=0.5)
    sh.wash(sx, sy - 64, 22, 16, (255, 236, 160), alpha=200, layers=2, blur=3)   # 한가운데 빛
    bg.sparkle_stroke(sh, sx + 2, sy - 64, 9, (255, 246, 200), 245, 2.4)
    sh.stroke(outline + [outline[0]], 4.4)
    sh.stroke(bezier((sx - 146, sy - 4), (sx - 60, sy + 14), (sx + 60, sy + 14), (sx + 146, sy - 4), 30), 2.6, amp=0.4)
    save_part(sh.result(), 'turtle_shell')
    part('turtle_shell', z=1, pivot=[sx, sy - 40], point=[sx + 20, sy + 70], hit=[sx - 150, sy - 120, sx + 150, sy + 30])


# ================================================================ 1-7 잿불 새
def bird():
    """통통하고 둥근 불새. 배 속엔 빨강이 이글이글, 머리엔 불꽃 볏, 뒤로 활활 타는 날개와 지그재그 번개 꼬리."""
    W, H = _SIZE[:] = 460, 400
    cx, cy, r = 222, 236, 100

    # 불 날개 (맨 뒤): 몸 뒤 위로 솟은 깃털 날개, 깃 끝이 불꽃처럼 일렁
    sh = sheet(W, H, 3201)
    root = (cx + 40, cy - 40)
    feathers = []
    for i, (ang, ln) in enumerate(((-1.95, 150), (-1.6, 170), (-1.25, 168), (-0.9, 146), (-0.55, 118))):
        tip = (root[0] + math.cos(ang) * ln + 30, root[1] + math.sin(ang) * ln)
        side = (-math.sin(ang) * 26, math.cos(ang) * 26)
        f_pts = bezier(root, (root[0] + side[0], root[1] + side[1]),
                       (tip[0] + side[0] * 0.8, tip[1] + side[1] * 0.8 + 10), tip, 16) + \
            bezier(tip, (tip[0] - side[0] * 0.6, tip[1] - side[1] * 0.6 + 14), (root[0] - side[0] * 0.5, root[1] - side[1] * 0.5),
                   root, 16)[1:]
        feathers.append((f_pts, tip, i))
    for f_pts, tip, i in feathers:
        col = RED if i % 2 == 0 else (236, 120, 70)
        cut.filled(sh, f_pts, col, 240, (250, 196, 96), 3202 + i, width=3.2)
        sh.wash(tip[0], tip[1] + 18, 10, 14, (255, 226, 150), alpha=200, layers=2, blur=3)
    for x, y in ((cx - 30, cy - 220), (cx + 150, cy - 170), (cx + 40, cy - 236)):
        bg.sparkle_stroke(sh, x, y, 7, (255, 210, 120), 235, 2.2)
    save_part(sh.result(), 'bird_wing')
    part('bird_wing', z=-1, pivot=list(root), point=[cx + 70, cy - 200], hit=[cx - 60, cy - 220, cx + 200, cy - 40])

    # 번개 꼬리 (뒤): 몸 오른쪽 아래로 뻗은 노란 지그재그 깃 셋
    sh = sheet(W, H, 3221)
    base = (cx + 80, cy + 30)
    for i, (ang, ln, w) in enumerate(((-0.35, 120, 20), (0.05, 140, 24), (0.45, 110, 18))):
        pts = bolt(base, ang, ln, w)
        cut.filled(sh, pts, YELLOW, 245, (255, 240, 180), 3222 + i, width=3.0)
        tx, ty = base[0] + math.cos(ang) * ln, base[1] + math.sin(ang) * ln
        bg.sparkle_stroke(sh, tx + 12, ty - 8, 6, (255, 236, 150), 235, 2.0)
    save_part(sh.result(), 'bird_tail')
    part('bird_tail', z=0, pivot=list(base), point=[cx + 170, cy + 10], hit=[cx + 80, cy - 20, cx + 230, cy + 90])

    # 부리 (앞): 몸 왼쪽에 붙은 뾰족한 주황 부리
    sh = sheet(W, H, 3241)
    bx, by = cx - r + 14, cy - 28
    beak = [(bx + 10, by - 26), (bx - 74, by + 2), (bx + 10, by + 30)]
    upper = bezier(beak[0], (bx - 20, by - 20), (bx - 56, by - 6), beak[1], 14)
    lower = bezier(beak[1], (bx - 50, by + 12), (bx - 20, by + 26), beak[2], 14)[1:]
    cut.filled(sh, upper + lower + [(bx + 20, by)], (240, 150, 70), 245, (255, 220, 160), 3242, width=3.6)
    sh.stroke([(bx + 8, by + 2), (bx - 70, by + 2)], 2.4, amp=0.3)
    save_part(sh.result(), 'bird_beak')
    part('bird_beak', z=2, pivot=[bx + 14, by], point=[bx - 40, by - 46], hit=[bx - 80, by - 30, bx + 20, by + 34])

    # 몸통 (핵): 운반자처럼 둥근 하얀 몸, 배 속에 빨강과 불씨 핵, 머리엔 불꽃 볏
    sh = sheet(W, H, 3261)
    for i, dx in enumerate((-30, 0, 30)):   # 볏 (몸 뒤에 살짝 묻힘)
        flame(sh, cx - 20 + dx, cy - r + 16 - (12 if dx == 0 else 0), 0.42 if dx else 0.55, 3262 + i)
    body = [(cx + math.cos(a) * r * (1 + 0.03 * math.sin(3 * a)), cy + math.sin(a) * r * (0.96 if math.sin(a) < 0 else 1.04))
            for a in [2 * math.pi * i / 90 for i in range(90)]]
    def paint(f):
        f.fill_poly(body, BODY, 252)
        f.wash(cx + 6, cy + 46, 86, 50, RED, alpha=255, layers=3, blur=3)
        f.wash(cx + 30, cy + 30, 34, 18, (236, 120, 70), alpha=210, layers=2, blur=2)
        f.wash(cx + 4, cy + 52, 22, 20, (250, 196, 96), alpha=230, layers=3, blur=3)
        f.wash(cx - 40, cy - 54, 26, 16, WHITE, alpha=220, layers=2, blur=2)
    masked_fill(sh, body, paint, 3265)
    surface = [(x, cy + 4 + 6 * math.sin((x - cx) / 12)) for x in range(cx - 90, cx + 94, 4)]
    sh.stroke(surface, 2.6, dark(RED), 230, amp=0.4)
    kx, ky = cx + 4, cy + 52   # 불씨 핵
    ember = bezier((kx, ky + 20), (kx - 22, ky + 10), (kx - 10, ky - 10), (kx, ky - 26), 10) + \
        bezier((kx, ky - 26), (kx + 10, ky - 10), (kx + 22, ky + 10), (kx, ky + 20), 10)[1:]
    cut.filled(sh, ember, (255, 226, 150), 245, WHITE, 3266, width=2.6)
    bg.sparkle_stroke(sh, kx + 24, ky - 20, 7, (255, 236, 170), 240, 2.0)
    sh.stroke(body + [body[0]], 4.4)
    eyes(sh, (cx - 54,), cy - 44, 8)
    brow(sh, cx - 70, cy - 68, cx - 40, cy - 60)
    cheeks(sh, (cx - 66,), cy - 18, 8)
    save_part(sh.result(), 'bird_core')
    part('bird_core', z=1, pivot=[cx, cy], point=[cx + 10, cy + 130], hit=[cx - 90, cy - 90, cx + 90, cy + 90])


# ================================================================ 2-4 늪 뱀 (탑)
SNAKE = (   # (이름, 무늬 색, 가운데 y, 반지름) 아래부터. 칸 가운데는 part.center 와 같다
    ('tail', GREEN, 324, 70),
    ('body', MAGENTA, 220, 60),
    ('head', MAGENTA, 112, 48),
)
SKIN = (176, 214, 150)


def coil(sh, cx, cy, r, mark, seed, tail=False):
    """똬리 한 칸: 옆에서 본 굵은 고리 (위로 뚫린 구멍), 등에 무늬, 배는 연한 줄."""
    rx, ry = r * 1.32, r * 0.62
    outer = roundish(cx, cy, rx, ry, 70, wob=0.02)
    hole = roundish(cx + 4, cy - ry * 0.32, rx * 0.56, ry * 0.32, 40, wob=0.02)
    if tail:   # 꼬리 끝: 오른쪽 뒤로 삐죽 나와 위로 말렸다 (몸 뒤)
        t = bezier((cx + rx * 0.8, cy + ry * 0.1), (cx + rx * 1.3, cy + ry * 0.2), (cx + rx * 1.4, cy - ry * 0.7),
                   (cx + rx * 1.16, cy - ry * 0.95), 18)
        cut.filled(sh, tube(t, 22, 4), SKIN, 255, None, seed + 7, width=3.0, solid=True)
    def paint(f):
        f.fill_poly(outer, SKIN, 255)
        f.wash(cx, cy + ry * 0.55, rx * 0.8, ry * 0.3, (232, 240, 210), alpha=230, layers=2, blur=3)   # 배 줄
        for k in range(7):   # 등 무늬 (담은 색)
            a = math.pi + math.pi * (k + 0.5) / 7
            f.wash(cx + math.cos(a) * rx * 0.78, cy + math.sin(a) * ry * 0.62 + ry * 0.12, r * 0.16, r * 0.11, mark,
                   alpha=230, layers=2, blur=1.5)
        f.wash(cx - rx * 0.4, cy - ry * 0.5, rx * 0.3, ry * 0.16, WHITE, alpha=170, layers=2, blur=2)
        f.fill_poly(hole, (70, 92, 70), 255)
    masked_fill(sh, outer, paint, seed)
    sh.stroke(outer + [outer[0]], 3.8)
    sh.stroke(hole + [hole[0]], 2.6)
    sh.stroke(bezier((cx - rx * 0.92, cy + ry * 0.3), (cx - rx * 0.4, cy + ry * 0.78), (cx + rx * 0.4, cy + ry * 0.78),
                     (cx + rx * 0.92, cy + ry * 0.3), 24), 2.0, (120, 150, 100), 200, amp=0.3)


def snake_piece(i):
    name, mark, cy, r = SNAKE[i]
    sh = sheet(300, 400, 3301 + i * 10)
    cx = 150
    if name != 'head':
        coil(sh, cx, cy, r, mark, 3302 + i * 10, tail=name == 'tail')
        if name == 'tail':   # 늪 물결 (밑동)
            sh.stroke(bezier((cx - 120, cy + 44), (cx - 60, cy + 54), (cx + 60, cy + 54), (cx + 120, cy + 44), 24), 2.4,
                      (120, 150, 100), 200, amp=0.5)
        return sh.result()
    # 머리: 아래 칸 구멍에서 솟은 목 끝, 둥근 볏(후드)에 자홍 무늬, 왼쪽을 보며 혀를 날름
    neck = bezier((cx + 10, cy + r * 1.4), (cx + 16, cy + r * 0.6), (cx + 4, cy + r * 0.2), (cx - 4, cy - r * 0.1), 18)
    open_tube(sh, neck, 40, 36, SKIN, 3305 + i, light_c=(232, 240, 210))
    hood = roundish(cx + 10, cy - r * 0.05, r * 1.0, r * 0.95, 50, wob=0.06, k=4)
    def paint(f):
        f.fill_poly(hood, SKIN, 255)
        f.wash(cx + 18, cy + 4, r * 0.5, r * 0.5, mark, alpha=200, layers=3, blur=3)
        f.wash(cx + 18, cy + 4, r * 0.2, r * 0.2, (250, 220, 240), alpha=200, layers=2, blur=2)
    masked_fill(sh, hood, paint, 3306)
    sh.stroke(hood + [hood[0]], 3.6)
    head = roundish(cx - 24, cy - r * 0.18, r * 0.72, r * 0.5, 40, wob=0.05)
    def paint(f):
        f.fill_poly(head, SKIN, 255)
        f.wash(cx - 40, cy - r * 0.36, r * 0.24, r * 0.1, WHITE, alpha=200, layers=2, blur=2)
        f.wash(cx - 24, cy + r * 0.1, r * 0.5, r * 0.14, (232, 240, 210), alpha=220, layers=2, blur=2)
    masked_fill(sh, head, paint, 3307)
    sh.stroke(head + [head[0]], 3.8)
    mx, my = cx - 24 - r * 0.72, cy - r * 0.06
    tongue = [(mx + 6, my), (mx - 18, my + 2), (mx - 26, my - 6), (mx - 20, my + 4), (mx - 28, my + 10)]
    sh.stroke(tongue, 3.2, (214, 70, 110), 255, amp=0.2)
    sh.stroke(bezier((mx + 4, my), (mx + 20, my + 8), (mx + 40, my + 8), (mx + 54, my + 2), 12), 2.6)
    eyes(sh, (cx - 40,), cy - r * 0.32, 6)
    brow(sh, cx - 54, cy - r * 0.58, cx - 28, cy - r * 0.48)
    for x, y in ((cx - 90, cy - 40), (cx + 70, cy - 60)):
        sh.wash(x, y, 5, 5, mark, alpha=200, layers=1, blur=1)
    return sh.result()


def snake():
    _SIZE[:] = 300, 400
    names = ('snake_tail', 'snake_body', 'snake_head')
    for i, n in enumerate(names):
        save_part(snake_piece(i), n)
        _, _, cy, r = SNAKE[i]
        top = i == 2
        part(n, z=i, center=[150, cy], pivot=[150, cy + (r if top else r * 0.6)],
             point=[150 + r * 1.6 + 10, cy - 10] if not top else [214, cy - 48],
             hit=[150 - r * 1.35, cy - r * (1 if top else 0.7), 150 + r * 1.35, cy + r * (1.3 if top else 0.7)])


# ================================================================ 2-7 식충 꽃 여왕
def flower():
    """파리지옥 같은 커다란 꽃 머리. 둘레엔 자홍 꽃잎, 이빨 난 입을 벌렸다. 긴 줄기 아래 잎 받침,
    앞으로 덩굴 채찍과 가시 잎, 뒤로 독 꽃가루가 부푼 주머니."""
    W, H = _SIZE[:] = 460, 400
    hx, hy = 236, 150    # 꽃 머리 가운데
    gy = 372             # 땅

    # 독 꽃가루 주머니 (맨 뒤): 줄기 뒤 오른쪽 위로 솟은 둥근 주머니, 구멍에서 꽃가루가 폴폴
    sh = sheet(W, H, 3401)
    stalk = bezier((hx + 30, gy - 40), (hx + 80, gy - 120), (hx + 150, gy - 160), (hx + 150, gy - 220), 24)
    open_tube(sh, stalk, 20, 16, (120, 180, 100), 3402)
    px, py = hx + 152, gy - 262
    sac = roundish(px, py, 48, 52, 50, wob=0.06, k=5)
    cut.filled(sh, sac, MAGENTA, 240, light(MAGENTA, 0.6), 3403, width=3.6)
    for dx, dy in ((-18, -20), (12, -30), (20, 4), (-10, 12)):
        sh.ellipse(px + dx, py + dy, 6, 5, 2.2, (250, 220, 244))
    for i, (x, y, r) in enumerate(((px - 60, py - 60, 6), (px - 20, py - 84, 4.5), (px + 40, py - 76, 5.5),
                                   (px - 70, py - 20, 4), (px + 62, py - 40, 4))):
        cut.filled(sh, roundish(x, y, r, r, 16), light(MAGENTA, 0.3), 220, None, 3404 + i, width=1.6)
    save_part(sh.result(), 'flower_pollen')
    part('flower_pollen', z=-2, pivot=[hx + 40, gy - 50], point=[px, py - 70], hit=[px - 52, py - 56, px + 52, py + 56])

    # 꽃 머리 (핵): 줄기와 잎 받침, 둘레 꽃잎, 이빨 난 두 턱
    sh = sheet(W, H, 3421)
    for i, d in enumerate((-1, 1)):   # 땅의 잎 받침
        leaf = bezier((hx, gy), (hx + d * 50, gy - 40), (hx + d * 120, gy - 30), (hx + d * 140, gy - 6), 16) + \
            bezier((hx + d * 140, gy - 6), (hx + d * 100, gy + 10), (hx + d * 40, gy + 10), (hx, gy), 16)[1:]
        cut.filled(sh, leaf, (110, 176, 96), 240, (190, 230, 170), 3422 + i, width=3.2)
    stem = bezier((hx + 6, gy - 4), (hx + 20, gy - 90), (hx - 20, gy - 150), (hx, hy + 60), 24)
    open_tube(sh, stem, 30, 26, (110, 176, 96), 3424, light_c=(170, 220, 150))
    for i in range(8):   # 꽃잎 고리
        a = 2 * math.pi * i / 8 + 0.2
        tip = (hx + math.cos(a) * 112, hy + math.sin(a) * 100)
        side = (-math.sin(a) * 34, math.cos(a) * 30)
        pet = bezier((hx, hy), (hx + side[0] + math.cos(a) * 60, hy + side[1] + math.sin(a) * 60),
                     (tip[0] + side[0] * 0.4, tip[1] + side[1] * 0.4), tip, 14) + \
            bezier(tip, (tip[0] - side[0] * 0.4, tip[1] - side[1] * 0.4),
                   (hx - side[0] + math.cos(a) * 60, hy - side[1] + math.sin(a) * 60), (hx, hy), 14)[1:]
        cut.filled(sh, pet, MAGENTA if i % 2 else (220, 120, 200), 240, light(MAGENTA, 0.6), 3425 + i, width=3.0)
    upper = bezier((hx - 86, hy + 4), (hx - 80, hy - 80), (hx + 70, hy - 90), (hx + 84, hy - 2), 30)
    lower = bezier((hx + 84, hy - 2), (hx + 70, hy + 74), (hx - 80, hy + 70), (hx - 86, hy + 4), 30)[1:]
    jaws = upper + lower
    def paint(f):
        f.fill_poly(jaws, (150, 206, 120), 255)
        f.wash(hx - 20, hy - 46, 50, 18, (200, 236, 180), alpha=220, layers=2, blur=3)
        f.wash(hx, hy + 40, 60, 20, (120, 180, 96), alpha=200, layers=2, blur=3)
    masked_fill(sh, jaws, paint, 3434)
    mouth = bezier((hx - 84, hy + 6), (hx - 50, hy - 8), (hx + 20, hy - 8), (hx + 70, hy + 2), 24) + \
        bezier((hx + 70, hy + 2), (hx + 20, hy + 40), (hx - 50, hy + 40), (hx - 84, hy + 6), 24)[1:]
    cut.filled(sh, mouth, (170, 50, 120), 250, (230, 120, 190), 3435, width=3.0, solid=True)
    for k in range(7):   # 이빨
        x = hx - 70 + k * 21
        sh.stroke([(x - 5, hy - 3 + abs(k - 3) * 1.6), (x, hy + 10), (x + 5, hy - 3 + abs(k - 3) * 1.6)], 7, WHITE, 255,
                  amp=0.1)
        y2 = hy + 30 - abs(k - 3) * 1.8
        sh.stroke([(x + 5, y2 + 4), (x + 10, y2 - 8), (x + 15, y2 + 4)], 6, WHITE, 255, amp=0.1)
    sh.stroke(jaws + [jaws[0]], 4.2)
    eyes(sh, (hx - 52, hx - 16), hy - 44, 7)
    brow(sh, hx - 66, hy - 66, hx - 40, hy - 58)
    brow(sh, hx - 2, hy - 66, hx - 28, hy - 58)
    for i, (dx, dy) in enumerate(((-30, -94), (10, -100), (50, -88))):   # 왕관 꽃술
        ink_drop(sh, hx + dx, hy + dy, 9, MAGENTA if i != 1 else (250, 210, 80), 3436 + i, 2.4)
    save_part(sh.result(), 'flower_core')
    part('flower_core', z=1, pivot=[hx, hy], point=[hx + 30, gy + 14], hit=[hx - 100, hy - 100, hx + 100, hy + 90])

    # 가시 잎 (줄기 앞 왼쪽 위): 가장자리에 자홍 가시
    sh = sheet(W, H, 3441)
    root = (hx - 6, gy - 110)
    tip = (hx - 196, gy - 170)
    edge1 = bezier(root, (hx - 60, gy - 190), (hx - 150, gy - 210), tip, 30)
    edge2 = bezier(tip, (hx - 150, gy - 130), (hx - 70, gy - 90), root, 30)[1:]
    for k in range(3, 28, 5):   # 가시 (잎 뒤로 삐죽)
        for e, dirn in ((edge1, -1), (edge2, 1)):
            x, y = e[k]
            sh.stroke([(x, y + dirn * 2), (x - 6, y + dirn * 14)], 3.4, MAGENTA, 240, amp=0.1)
    leaf = edge1 + edge2
    cut.filled(sh, leaf, (96, 170, 90), 240, (180, 226, 160), 3442, width=3.4)
    sh.stroke(bezier(root, (hx - 70, gy - 150), (hx - 130, gy - 164), tip, 20), 2.0, (54, 112, 58), 210, amp=0.3)
    save_part(sh.result(), 'flower_leaf')
    part('flower_leaf', z=2, pivot=list(root), point=[hx - 140, gy - 218], hit=[hx - 200, gy - 210, hx - 10, gy - 100])

    # 덩굴 채찍 (맨 앞 아래): 땅에서 앞으로 구불구불 뻗은 덩굴, 끝에 가시 혹
    sh = sheet(W, H, 3461)
    center = bezier((hx - 10, gy - 20), (hx - 90, gy - 10), (hx - 120, gy - 90), (hx - 200, gy - 60), 40)
    arm = tube(center, 30, 16)
    cut.filled(sh, arm, GREEN, 235, (150, 210, 130), 3462, width=0)
    n = len(arm) // 2
    sh.stroke(arm[2:n], 3.2)
    sh.stroke(arm[n:-2], 3.2)
    ex, ey = center[-1]
    for k in range(6):   # 혹 가시 (혹 뒤)
        a = 2 * math.pi * k / 6
        x, y = ex - 10 + math.cos(a) * 18, ey + math.sin(a) * 16
        sh.stroke([(x, y), (x + math.cos(a) * 12, y + math.sin(a) * 12)], 3.4, PLUM, 240, amp=0.1)
    knob = roundish(ex - 10, ey, 20, 18, 30, wob=0.08, k=5)
    cut.filled(sh, knob, GREEN, 245, (150, 210, 130), 3463, width=3.2)
    for i in range(1, 5):
        x, y = center[i * 8]
        sh.stroke([(x - 4, y - 9), (x + 3, y + 9)], 1.8, (54, 112, 58), 200, amp=0.3)
    save_part(sh.result(), 'flower_vine')
    part('flower_vine', z=3, pivot=[hx - 10, gy - 20], point=[hx - 150, gy - 116], hit=[hx - 230, gy - 100, hx - 10, gy])


# ================================================================ 3-4 얼음 게
ICE = (226, 240, 250)


def crystal(sh, x, y, size, color, seed, ang=0.0):
    """뾰족한 얼음 결정 (위로)."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(-0.35, 0), (-0.22, -0.7), (0, -1), (0.22, -0.7), (0.35, 0)]
    cut.filled(sh, [(x + (u * ca - v * sa) * size, y + (u * sa + v * ca) * size) for u, v in pts], color, 230,
               WHITE, seed, width=2.2)


def prism(sh, base, ang, ln, w, color, seed):
    """깎은 얼음 결정 기둥: base 에서 ang(0 = 위, 시계 방향 +) 쪽으로 ln 만큼, 끝이 뾰족하고 면이 나뉜다."""
    dx, dy = math.sin(ang), -math.cos(ang)      # 기둥 방향
    nx, ny = -dy, dx                             # 옆 방향

    def at(u, v):
        return (base[0] + dx * u + nx * v, base[1] + dy * u + ny * v)
    body = [at(0, -w * 0.5), at(ln * 0.72, -w * 0.5), at(ln, 0), at(ln * 0.72, w * 0.5), at(0, w * 0.5)]
    cut.filled(sh, body, color, 240, None, seed, width=0, solid=True)
    lit = [at(0, -w * 0.5), at(ln * 0.72, -w * 0.5), at(ln, 0), at(ln * 0.72, -w * 0.08), at(0, -w * 0.08)]
    sh.fill_poly(lit, light(color, 0.6), 220)                         # 빛 받는 면
    sh.stroke([at(ln * 0.06, -w * 0.08), at(ln * 0.72, -w * 0.08), at(ln, 0)], 1.6, dark(color, 0.8), 200, amp=0.1)
    sh.stroke([at(ln * 0.72, -w * 0.5), at(ln * 0.72, w * 0.5)], 1.4, dark(color, 0.8), 180, amp=0.1)
    sh.stroke([at(ln * 0.2, -w * 0.3), at(ln * 0.6, -w * 0.3)], 2.0, WHITE, 230, amp=0.1)   # 반짝 줄
    sh.stroke(body + [body[0]], 2.6, amp=0.3)


def claw(sh, base, tip_c, size, color, seed, open_=0.35):
    """게 집게: 팔(관) 끝에 둥근 집게, 위 집게발이 벌어져 있다."""
    arm_c = bezier(base, (base[0] - size * 0.5, base[1] - size * 0.1), (tip_c[0] + size * 0.5, tip_c[1] + size * 0.3),
                   tip_c, 20)
    open_tube(sh, arm_c, size * 0.42, size * 0.36, color, seed, light_c=light(color, 0.6))
    cx, cy = tip_c[0] - size * 0.3, tip_c[1]
    palm = roundish(cx, cy, size * 0.62, size * 0.46, 40, wob=0.04)
    cut.filled(sh, palm, color, 245, light(color, 0.6), seed + 1, width=3.6)
    lower = bezier((cx - size * 0.4, cy + size * 0.1), (cx - size * 0.9, cy + size * 0.2),
                   (cx - size * 1.2, cy + size * 0.05), (cx - size * 1.3, cy - size * 0.1), 14) + \
        bezier((cx - size * 1.3, cy - size * 0.1), (cx - size * 1.0, cy + size * 0.32),
               (cx - size * 0.6, cy + size * 0.42), (cx - size * 0.3, cy + size * 0.36), 14)[1:]
    cut.filled(sh, lower, color, 245, light(color, 0.6), seed + 2, width=3.2)
    ty = cy - size * (0.3 + open_)
    upper = bezier((cx - size * 0.4, cy - size * 0.2), (cx - size * 0.8, ty - size * 0.2),
                   (cx - size * 1.2, ty), (cx - size * 1.34, ty + size * 0.1), 14) + \
        bezier((cx - size * 1.34, ty + size * 0.1), (cx - size * 1.0, ty + size * 0.3),
               (cx - size * 0.6, cy - size * 0.08), (cx - size * 0.3, cy - size * 0.02), 14)[1:]
    cut.filled(sh, upper, color, 245, light(color, 0.6), seed + 3, width=3.2)
    for k in range(3):   # 집게 안쪽 톱니
        x = cx - size * (0.7 + 0.18 * k)
        sh.stroke([(x, cy + size * 0.08), (x - 4, cy - size * 0.02)], 2.0, amp=0.1)
    return cx, cy


def crab():
    """얼음 호수의 게. 넓적한 등딱지에 얼음 결정이 돋고, 눈자루 둘. 왼쪽으로 큰 얼음 집게와 작은 물 집게."""
    W, H = _SIZE[:] = 460, 400
    sx, sy = 300, 250    # 등딱지 가운데

    # 등딱지 (뒤): 다리 여섯, 넓적한 껍데기, 눈자루
    sh = sheet(W, H, 3501)
    for i in range(3):   # 다리 (껍데기 뒤)
        for d in (-1, 1):
            x0 = sx + d * (40 + i * 34)
            leg = [(x0, sy + 20), (x0 + d * 30, sy + 50 - i * 6), (x0 + d * 46, sy + 104 - i * 4)]
            sh.stroke(leg, 14, light(BLUE, 0.5), 255, amp=0.3)
            sh.stroke(leg, 2.6, PLUM, 230, amp=0.4)
    for d, h in ((-1, 70), (1, 60)):   # 눈자루
        ex = sx - 40 + d * 22
        sh.stroke([(ex, sy - 50), (ex - 6, sy - 50 - h)], 9, ICE, 255, amp=0.3)
        sh.stroke([(ex - 4, sy - 50), (ex - 10, sy - 50 - h)], 2.4, amp=0.3)
        sh.stroke([(ex + 4, sy - 50), (ex - 2, sy - 50 - h)], 2.4, amp=0.3)
        ball = roundish(ex - 6, sy - 56 - h, 16, 16, 30)
        cut.filled(sh, ball, WHITE, 255, None, 3502 + d, width=3.0, solid=True)
        eyes(sh, (ex - 12,), sy - 56 - h, 6)
    shell = bezier((sx - 140, sy + 10), (sx - 150, sy - 90), (sx + 150, sy - 100), (sx + 140, sy + 10), 50) + \
        bezier((sx + 140, sy + 10), (sx + 80, sy + 50), (sx - 80, sy + 50), (sx - 140, sy + 10), 30)[1:]
    def paint(f):
        f.fill_poly(shell, ICE, 255)
        f.wash(sx + 10, sy + 6, 120, 34, BLUE, alpha=200, layers=3, blur=5)      # 담은 물
        f.wash(sx - 60, sy - 50, 40, 16, WHITE, alpha=230, layers=2, blur=3)
    masked_fill(sh, shell, paint, 3505)
    sh.stroke(shell + [shell[0]], 4.2)
    for i, (dx, sz, a) in enumerate(((-70, 34, -0.3), (-20, 46, -0.1), (30, 40, 0.1), (80, 30, 0.35))):
        crystal(sh, sx + dx, sy - 70 + abs(dx) * 0.16, sz, CYAN if i % 2 else light(CYAN, 0.4), 3506 + i, a)
    sh.stroke(bezier((sx - 64, sy + 4), (sx - 50, sy - 6), (sx - 30, sy - 6), (sx - 16, sy + 4), 10), 2.8)   # 입
    cheeks(sh, (sx - 90, sx + 16), sy - 14, 8)
    save_part(sh.result(), 'crab_shell')
    part('crab_shell', z=0, pivot=[sx, sy], point=[sx + 30, sy + 120], hit=[sx - 150, sy - 100, sx + 150, sy + 50])

    # 작은 물 집게 (아래)
    sh = sheet(W, H, 3521)
    cx, cy = claw(sh, (sx - 110, sy + 20), (sx - 166, sy + 70), 52, BLUE, 3522, open_=0.25)
    save_part(sh.result(), 'crab_small')
    part('crab_small', z=1, pivot=[sx - 110, sy + 20], point=[cx - 30, cy + 54], hit=[cx - 80, cy - 40, cx + 40, cy + 40])

    # 큰 얼음 집게 (위, 맨 앞)
    sh = sheet(W, H, 3541)
    cx, cy = claw(sh, (sx - 120, sy - 30), (sx - 160, sy - 104), 70, CYAN, 3542, open_=0.4)
    for i, (dx, dy) in enumerate(((-30, -70), (10, -46))):
        crystal(sh, cx + dx, cy + dy, 22, light(CYAN, 0.5), 3546 + i, -0.4)
    save_part(sh.result(), 'crab_big')
    part('crab_big', z=2, pivot=[sx - 120, sy - 30], point=[cx - 40, cy - 100], hit=[cx - 110, cy - 80, cx + 50, cy + 50])


# ================================================================ 3-7 서리 해파리
def jelly():
    """둥둥 뜬 커다란 해파리. 비치는 갓 속에 청록 얼음 결정이 빛나고, 아래로 촉수 셋이 늘어졌다."""
    W, H = _SIZE[:] = 460, 400
    bx, by = 236, 124    # 갓 가운데
    bot = by + 66        # 갓 아래 가장자리

    def tentacle(name, pts, w0, w1, color, seed, icy=False):
        sh = sheet(W, H, seed)
        center = bezier(*pts, 40)
        arm = tube(center, w0, w1)
        f = Sheet(W, H, seed=seed + 1)
        f.fill_poly(arm, light(color, 0.45), 230)
        for k in range(4, 40, 7):
            x, y = center[k]
            f.wash(x, y, w0 * 0.5, w0 * 0.4, color, alpha=200, layers=2, blur=2)
        sh.masked(f, bg.poly_mask((W, H), arm))
        n = len(arm) // 2
        sh.stroke(arm[2:n], 3.0)
        sh.stroke(arm[n:-2], 3.0)
        ex, ey = center[-1]
        cut.filled(sh, roundish(ex, ey, w1 * 0.8, w1 * 0.8, 20), color, 245, WHITE, seed + 2, width=2.6)
        if icy:   # 고드름이 달렸다
            for k in (12, 22, 32):
                x, y = center[k]
                crystal(sh, x - w0 * 0.4, y + 6, 20, light(CYAN, 0.3), seed + 3 + k, math.pi * 0.85)
        save_part(sh.result(), name)
        return center

    # 긴 촉수 (뒤, 원거리)
    c = tentacle('jelly_long', ((bx + 70, bot - 6), (bx + 150, bot + 60), (bx + 110, bot + 150), (bx + 190, bot + 196)),
                 26, 12, BLUE, 3601)
    part('jelly_long', z=-1, pivot=[bx + 70, bot - 6], point=[c[-1][0], c[-1][1] - 40],
         hit=[bx + 90, bot + 40, bx + 210, bot + 210])
    # 물 촉수 (가운데)
    c = tentacle('jelly_water', ((bx + 4, bot), (bx - 30, bot + 70), (bx + 40, bot + 120), (bx + 4, bot + 186)),
                 34, 16, BLUE, 3621)
    part('jelly_water', z=1, pivot=[bx + 4, bot], point=[c[-1][0] + 50, c[-1][1] - 10],
         hit=[bx - 30, bot + 40, bx + 50, bot + 200])
    # 얼음 촉수 (앞 왼쪽)
    c = tentacle('jelly_ice', ((bx - 60, bot - 4), (bx - 120, bot + 40), (bx - 90, bot + 120), (bx - 170, bot + 170)),
                 36, 16, CYAN, 3641, icy=True)
    part('jelly_ice', z=2, pivot=[bx - 60, bot - 4], point=[c[-1][0] - 20, c[-1][1] - 60],
         hit=[bx - 190, bot + 60, bx - 70, bot + 190])

    # 갓 (핵)
    sh = sheet(W, H, 3661)
    for k in range(5):   # 갓 아래 주름 (갓 뒤)
        x = bx - 90 + k * 45
        frill = bezier((x - 20, bot - 6), (x - 26, bot + 20), (x + 26, bot + 26), (x + 20, bot - 6), 14)
        cut.filled(sh, frill, light(CYAN, 0.6), 230, None, 3662 + k, width=2.4)
    bell = bezier((bx - 140, bot), (bx - 150, by - 120), (bx + 150, by - 120), (bx + 140, bot), 50)
    rim = [(bx + 140 - 280 * k / 28, bot + 8 * math.sin(k * math.pi / 3.5)) for k in range(1, 28)]
    outline = bell + rim
    def paint(f):
        f.fill_poly(outline, (236, 246, 252), 240)
        f.wash(bx + 10, by + 20, 100, 44, CYAN, alpha=150, layers=3, blur=6)
        f.wash(bx - 60, by - 50, 40, 20, WHITE, alpha=230, layers=2, blur=3)
    masked_fill(sh, outline, paint, 3668)
    for i, (dx, dy, sz, a) in enumerate(((10, 40, 40, 0.0), (-16, 42, 28, -0.6), (36, 44, 28, 0.6))):   # 속의 얼음 결정
        crystal(sh, bx + dx, by + dy, sz, CYAN, 3669 + i, a)
    bg.sparkle_stroke(sh, bx + 54, by - 4, 8, WHITE, 240, 2.2)
    sh.stroke(outline + [outline[0]], 4.2)
    eyes(sh, (bx - 80, bx - 40), by - 30, 7)
    sh.stroke(bezier((bx - 70, by - 8), (bx - 64, by - 2), (bx - 56, by - 2), (bx - 50, by - 8), 8), 2.6)
    cheeks(sh, (bx - 98, bx - 22), by - 12, 8)
    for x, y in ((bx - 170, by - 60), (bx + 170, by - 80), (bx + 150, by + 40)):
        bg.sparkle_stroke(sh, x, y, 6, (200, 226, 250), 220, 2.0)
    save_part(sh.result(), 'jelly_core')
    part('jelly_core', z=3, pivot=[bx, by], point=[bx, by - 118], hit=[bx - 140, by - 100, bx + 140, bot])


# ================================================================ 4-4 꼬리연 세 자매
SPOOL = (236, 372)   # 세 연 줄이 모이는 얼레


def spool(sh):
    """얼레 (연마다 같은 자리·같은 모양으로 그려, 겹쳐도 하나로 보이고 연이 하나라도 남으면 남는다)."""
    x, y = SPOOL
    s = Sheet(sh.w, sh.h, seed=3799)
    s.line = PLUM
    s.stroke([(x - 30, y - 6), (x + 30, y - 6)], 3.0, (150, 110, 80), 255, amp=0.1)
    s.stroke([(x - 30, y + 18), (x + 30, y + 18)], 3.0, (150, 110, 80), 255, amp=0.1)
    drum = [(x - 22, y - 6), (x + 22, y - 6), (x + 22, y + 18), (x - 22, y + 18)]
    s.fill_poly(drum, (206, 170, 120), 255)
    for k in range(5):
        s.stroke([(x - 22, y - 2 + k * 4), (x + 22, y - 2 + k * 4)], 1.2, (170, 130, 90), 200, amp=0.1)
    s.stroke(drum + [drum[0]], 2.6, PLUM, 255, amp=0.1)
    sh.img.alpha_composite(s.img)


def kite_body(sh, pts, colors, seed, face_at, face_r=24):
    """연 몸: pts 윤곽을 colors 띠로 나눠 칠하고 살대를 긋고 얼굴을 얹는다."""
    def paint(f):
        f.fill_poly(pts, (252, 248, 240), 255)
        xs = [p[0] for p in pts]
        x0, x1 = min(xs), max(xs)
        step = (x1 - x0) / len(colors)
        for k, c in enumerate(colors):
            if c:
                f.fill_poly([(x0 + step * k, 0), (x0 + step * (k + 1), 0), (x0 + step * (k + 1), sh.h),
                             (x0 + step * k, sh.h)], c, 220)
        f.wash(face_at[0] + 20, face_at[1] - 30, 30, 16, WHITE, alpha=140, layers=2, blur=3)
    masked_fill(sh, pts, paint, seed)
    sh.stroke(pts + [pts[0]], 3.4)
    fx, fy = face_at
    face = roundish(fx, fy, face_r, face_r * 0.86, 30)
    cut.filled(sh, face, (252, 248, 240), 250, None, seed + 1, width=2.4, solid=True)
    eyes(sh, (fx - face_r * 0.5, fx + face_r * 0.1), fy - face_r * 0.1, face_r * 0.17)
    sh.stroke(bezier((fx - face_r * 0.4, fy + face_r * 0.3), (fx - face_r * 0.3, fy + face_r * 0.5),
                     (fx - face_r * 0.05, fy + face_r * 0.5), (fx + face_r * 0.05, fy + face_r * 0.3), 8), 2.2)
    cheeks(sh, (fx - face_r * 0.8, fx + face_r * 0.4), fy + face_r * 0.22, face_r * 0.2)


def bow_tail(sh, start, ctrl, n, color, seed, ln=120):
    tail = bezier(start, (start[0] + ctrl[0], start[1] + ctrl[1]), (start[0] - ctrl[0], start[1] + ln * 0.6),
                  (start[0] + ctrl[0] * 0.5, start[1] + ln), 30)
    sh.stroke(tail, 2.4, PLUM, 230, amp=0.5)
    for i in range(1, n + 1):
        x, y = tail[i * 30 // (n + 1)]
        for d in (-1, 1):
            cut.filled(sh, [(x, y), (x + d * 13, y - 8), (x + d * 13, y + 8)], color, 235, None, seed + i * 3 + d, width=2.0)


def kites():
    """얼레 하나에 묶인 연 셋. 큰 마름모 연(노랑 번개), 둥근 가오리 연(초록 풀), 높이 뜬 작은 연(노랑·초록 줄무늬)."""
    W, H = _SIZE[:] = 460, 400

    # 작은 연 (맨 뒤, 높이 떠서 원거리)
    sh = sheet(W, H, 3701)
    kx, ky = 340, 92
    sh.stroke(bezier((kx, ky + 40), (kx - 10, ky + 160), SPOOL, SPOOL, 30), 1.6, (120, 110, 140), 220, amp=0.4)
    spool(sh)
    bow_tail(sh, (kx + 4, ky + 44), (30, 20), 2, GREEN, 3702, ln=90)
    pts = [(kx, ky - 52), (kx - 40, ky - 4), (kx + 2, ky + 44), (kx + 40, ky - 2)]
    pts = [p for a, b in zip(pts, pts[1:] + pts[:1]) for p in [(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8)
                                                                for k in range(8)]]
    kite_body(sh, pts, (YELLOW, None, GREEN, None, YELLOW), 3703, (kx, ky), 17)
    save_part(sh.result(), 'kite_small')
    part('kite_small', z=-1, pivot=[kx, ky + 30], point=[kx, ky - 70], hit=[kx - 44, ky - 56, kx + 44, ky + 48])

    # 가오리 연 (가운데 오른쪽): 아래로 뾰족한 넓은 세모, 꼭짓점을 향해 겹친 V 줄무늬, 위 가장자리에 살대,
    # 양 날개 끝에서 긴 줄무늬 꼬리가 바람에 나부낀다
    sh = sheet(W, H, 3721)
    gx, gy = 318, 206
    lt, rt, tip = (gx - 92, gy - 36), (gx + 92, gy - 44), (gx + 4, gy + 62)
    sh.stroke(bezier(tip, (gx - 16, gy + 110), SPOOL, SPOOL, 30), 1.6, (120, 110, 140), 220, amp=0.4)
    spool(sh)
    for k, (root, c1, c2, end_) in enumerate(((lt, (-30, 50), (10, 100), (-14, 150)), (rt, (26, 60), (-16, 110), (20, 170)))):
        tail = bezier(root, (root[0] + c1[0], root[1] + c1[1]), (root[0] + c2[0], root[1] + c2[1]),
                      (root[0] + end_[0], root[1] + end_[1]), 30)
        for i in range(len(tail) - 1):   # 띠마다 색이 바뀌는 리본
            col = (GREEN, light(GREEN, 0.55), YELLOW, WHITE)[(i // 5) % 4]
            sh.stroke(tail[i:i + 2], 7, col, 245, amp=0.2, taper=False)
        sh.stroke(tube(tail, 8, 6)[:31], 1.6, PLUM, 210, amp=0.3)
        sh.stroke(tube(tail, 8, 6)[31:], 1.6, PLUM, 210, amp=0.3)
        ex, ey = tail[-1]
        sh.stroke([(ex - 5, ey), (ex - 8, ey + 12)], 2.4, PLUM, 220, amp=0.2)
        sh.stroke([(ex + 5, ey), (ex + 8, ey + 12)], 2.4, PLUM, 220, amp=0.2)
    delta = [lt, rt, tip]
    def paint(f):
        f.fill_poly(delta, (252, 250, 244), 255)
        for i, col in enumerate((GREEN, light(GREEN, 0.5), YELLOW, light(GREEN, 0.2))):   # 꼭짓점 쪽부터 겹친 V 줄무늬
            d = 16 + i * 17
            f.stroke([(lt[0], lt[1] - d), (tip[0], tip[1] - d * 1.6), (rt[0], rt[1] - d)], 13, col, 240, amp=0.2, taper=False)
        f.wash(gx - 30, gy - 24, 34, 10, WHITE, alpha=150, layers=2, blur=3)
    masked_fill(sh, delta, paint, 3722)
    sh.stroke(delta + [delta[0]], 3.4)
    sh.stroke([(lt[0] - 4, lt[1] + 1), (rt[0] + 4, rt[1] - 1)], 5, (60, 92, 70), 255, amp=0.3)   # 위 살대
    sh.stroke([(gx, gy - 40), tip], 1.8, (150, 120, 100), 200, amp=0.3)                          # 가운데 살
    fx, fy = gx - 4, gy - 8
    face = roundish(fx, fy, 22, 19, 30)
    cut.filled(sh, face, (252, 248, 240), 250, None, 3723, width=2.4, solid=True)
    eyes(sh, (fx - 11, fx + 2), fy - 2, 3.7)
    sh.stroke(bezier((fx - 9, fy + 7), (fx - 7, fy + 11), (fx - 1, fy + 11), (fx + 1, fy + 7), 8), 2.2)
    cheeks(sh, (fx - 18, fx + 9), fy + 5, 4.4)
    save_part(sh.result(), 'kite_ray')
    part('kite_ray', z=0, pivot=[gx, gy + 30], point=[gx + 10, gy - 62], hit=[gx - 94, gy - 50, gx + 94, gy + 64])

    # 큰 연 (맨 앞 왼쪽): 노랑 마름모, 번개 무늬, 나비 매듭 꼬리
    sh = sheet(W, H, 3741)
    bx, by = 140, 160
    sh.stroke(bezier((bx, by + 100), (bx + 20, by + 180), SPOOL, SPOOL, 30), 1.6, (120, 110, 140), 220, amp=0.4)
    spool(sh)
    bow_tail(sh, (bx, by + 100), (40, 30), 3, YELLOW, 3742, ln=110)
    pts = [(bx + 6, by - 104), (bx - 82, by - 4), (bx, by + 100), (bx + 84, by + 2)]
    pts = [p for a, b in zip(pts, pts[1:] + pts[:1]) for p in [(a[0] + (b[0] - a[0]) * k / 10, a[1] + (b[1] - a[1]) * k / 10)
                                                                for k in range(10)]]
    kite_body(sh, pts, (light(YELLOW, 0.4), YELLOW, YELLOW, light(YELLOW, 0.4)), 3743, (bx - 4, by - 4), 30)
    for i, (x, y, a) in enumerate(((bx + 36, by - 50, 0.9), (bx - 40, by + 44, 0.9))):
        cut.filled(sh, bolt((x - 16, y - 12), a, 34, 9), (250, 214, 90), 245, WHITE, 3746 + i, width=2.0)
    save_part(sh.result(), 'kite_big')
    part('kite_big', z=1, pivot=[bx, by + 80], point=[bx, by - 124], hit=[bx - 84, by - 104, bx + 84, by + 100])


# ================================================================ 4-7 풍차 거인
STONE = (196, 190, 200)


def windmill():
    """돌로 쌓은 풍차가 깨어난 거인. 창문 두 개가 눈, 문이 입, 담쟁이가 감겼다. 꼭대기엔 노란 돛 날개 넷,
    왼쪽엔 이끼 낀 커다란 돌 주먹."""
    W, H = _SIZE[:] = 460, 400
    tx, gy = 276, 380        # 탑 가운데 x, 땅
    hub = (tx, 134)

    # 풍차 날개 (맨 뒤 원거리): 축에서 X 로 뻗은 돛 넷
    sh = sheet(W, H, 3801)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2 + 0.15
        ca, sa = math.cos(a), math.sin(a)
        def at(u, v):
            return (hub[0] + ca * u - sa * v, hub[1] + sa * u + ca * v)
        sh.stroke([at(10, 0), at(128, 0)], 7, (170, 130, 90), 255, amp=0.2)
        sh.stroke([at(10, 0), at(128, 0)], 2.0, PLUM, 220, amp=0.2)
        sail = [at(36, 4), at(128, 4), at(128, 40), at(42, 34)]
        cut.filled(sh, sail, YELLOW if i % 2 == 0 else light(YELLOW, 0.4), 235, WHITE, 3802 + i, width=2.8)
        for k in (66, 98):
            sh.stroke([at(k, 6), at(k, 36)], 1.6, dark(YELLOW), 200, amp=0.2)
    save_part(sh.result(), 'windmill_blades')
    part('windmill_blades', z=-1, pivot=list(hub), point=[hub[0] + 120, hub[1] - 110],
         hit=[hub[0] - 110, hub[1] - 110, hub[0] + 110, hub[1] + 110])

    # 몸통 (핵): 돌탑, 지붕, 축 마개, 얼굴
    sh = sheet(W, H, 3821)
    body = [(tx - 96, gy), (tx - 70, 150), (tx + 70, 150), (tx + 96, gy)]
    body = bezier(body[0], (tx - 90, 300), (tx - 76, 200), body[1], 20) + [body[2]] + \
        bezier(body[2], (tx + 76, 200), (tx + 90, 300), body[3], 20)
    def paint(f):
        f.fill_poly(body, STONE, 255)
        for row in range(8):   # 돌 줄
            y = 170 + row * 27
            f.stroke([(tx - 100, y), (tx + 100, y)], 1.6, (150, 144, 160), 200, amp=0.6)
            off = 22 if row % 2 else 0
            for k in range(-3, 4):
                x = tx + k * 44 + off
                f.stroke([(x, y), (x, y + 27)], 1.4, (150, 144, 160), 180, amp=0.3)
        f.wash(tx - 40, 220, 30, 70, (230, 226, 236), alpha=200, layers=2, blur=4)
        f.wash(tx + 50, gy - 50, 60, 40, (160, 150, 170), alpha=150, layers=2, blur=4)
    masked_fill(sh, body, paint, 3822)
    sh.stroke(body + [(tx - 96, gy)], 4.2)
    roof = [(tx - 90, 156), (tx, 80), (tx + 90, 156)]
    roof = bezier(roof[0], (tx - 60, 130), (tx - 26, 96), roof[1], 14) + bezier(roof[1], (tx + 26, 96), (tx + 60, 130), roof[2], 14)[1:]
    cut.filled(sh, roof, (150, 96, 80), 245, (200, 140, 110), 3823, width=3.6, solid=True)
    cut.filled(sh, roundish(hub[0], hub[1], 18, 18, 24), (170, 130, 90), 250, None, 3824, width=3.2, solid=True)
    for i, ex in enumerate((tx - 46, tx + 4)):   # 창문 눈
        win = roundish(ex, 214, 20, 24, 30, wob=0.02)
        cut.filled(sh, win, (60, 54, 74), 255, None, 3825 + i, width=3.2, solid=True)
        sh.wash(ex - 4, 216, 7, 9, YELLOW, alpha=255, layers=1, blur=0.8)
        sh.wash(ex - 7, 211, 2.6, 2.6, WHITE, alpha=255, layers=1, blur=0.2)
    brow(sh, tx - 70, 182, tx - 30, 192, 3.6)
    brow(sh, tx + 26, 182, tx - 14, 192, 3.6)
    door = bezier((tx - 44, gy), (tx - 44, 280), (tx + 16, 280), (tx + 16, gy), 24)
    cut.filled(sh, door, (90, 64, 58), 255, None, 3827, width=3.4, solid=True)
    sh.stroke([(tx - 14, 286), (tx - 14, gy)], 2.0, (150, 110, 90), 200, amp=0.2)
    for k in range(9):   # 담쟁이 (담은 초록)
        y = 360 - k * 26
        x = tx + 60 + 14 * math.sin(k)
        cut.filled(sh, roundish(x, y, 11, 8, 16), GREEN, 235, light(GREEN, 0.5), 3828 + k, width=1.8)
    sh.stroke([(tx + 60 + 14 * math.sin(k), 360 - k * 26) for k in range(9)], 2.0, (54, 112, 58), 220, amp=0.4)
    save_part(sh.result(), 'windmill_core')
    part('windmill_core', z=1, pivot=[tx, 260], point=[tx + 10, gy + 10], hit=[tx - 96, 150, tx + 96, gy])

    # 돌 주먹 (맨 앞): 탑 왼쪽에서 뻗은 굵은 돌 팔과 이끼 낀 주먹
    sh = sheet(W, H, 3841)
    arm = bezier((tx - 70, 250), (tx - 130, 250), (tx - 160, 280), (tx - 186, 300), 24)
    open_tube(sh, arm, 56, 48, STONE, 3842, light_c=(230, 226, 236))
    fx, fy = tx - 206, 304
    fist = roundish(fx, fy, 52, 46, 40, wob=0.08, k=5)
    def paint(f):
        f.fill_poly(fist, STONE, 255)
        f.wash(fx - 10, fy - 30, 34, 14, GREEN, alpha=210, layers=3, blur=3)     # 이끼
        f.wash(fx + 10, fy + 20, 30, 16, (160, 150, 170), alpha=160, layers=2, blur=3)
    masked_fill(sh, fist, paint, 3843)
    sh.stroke(fist + [fist[0]], 4.0)
    for k in range(3):   # 손가락 마디
        y = fy - 18 + k * 16
        sh.stroke(bezier((fx - 50, y), (fx - 40, y - 6), (fx - 22, y - 6), (fx - 14, y + 2), 8), 2.4, amp=0.3)
    save_part(sh.result(), 'windmill_fist')
    part('windmill_fist', z=2, pivot=[tx - 70, 250], point=[fx, fy - 72], hit=[fx - 56, fy - 50, fx + 56, fy + 50])


# ================================================================ 5-4 모래 전갈
SAND = (230, 206, 158)


def scorpion():
    """모래빛 전갈. 마디진 몸 속에 빨강이 이글, 앞으로 빨간 집게 둘, 등 뒤로 높이 말아 올린 자홍 독침 꼬리."""
    W, H = _SIZE[:] = 460, 400
    bx, by = 268, 300    # 몸 가운데

    # 독 꼬리 (뒤, 원거리): 몸 뒤에서 마디마디 위로 말려 올라 앞을 겨눈 독침
    sh = sheet(W, H, 3901)
    path = bezier((bx + 80, by - 10), (bx + 170, by - 50), (bx + 150, by - 230), (bx + 40, by - 220), 9)
    tx, ty = path[-1]   # 독침: 마지막 마디 앞에 붙어 아래 앞쪽을 겨눈다 (마디보다 뒤에 그려 뿌리가 묻힌다)
    sting = bezier((tx + 6, ty - 16), (tx - 26, ty - 30), (tx - 56, ty - 10), (tx - 66, ty + 22), 14) + \
        bezier((tx - 66, ty + 22), (tx - 40, ty + 6), (tx - 14, ty + 16), (tx + 6, ty + 14), 14)[1:]
    cut.filled(sh, sting, MAGENTA, 245, light(MAGENTA, 0.6), 3910, width=3.2)
    for i, (x, y) in enumerate(((tx - 70, ty + 40), (tx - 66, ty + 58))):
        cut.filled(sh, drop_pts(x, y, 5 - i), MAGENTA, 235, WHITE, 3911 + i, width=1.8)
    for i, (x, y) in reversed(list(enumerate(path))):   # 마디 (끝에서 몸 쪽으로, 몸 쪽 마디가 앞)
        r = 30 - i * 1.6
        seg = roundish(x, y, r, r * 0.9, 30, wob=0.03)
        cut.filled(sh, seg, SAND, 250, (250, 236, 200), 3902 + i, width=3.2, solid=True)
        sh.wash(x + 3, y + 3, r * 0.45, r * 0.36, MAGENTA, alpha=110 + i * 12, layers=2, blur=2)
    save_part(sh.result(), 'scorpion_tail')
    part('scorpion_tail', z=-2, pivot=[bx + 90, by - 10], point=[bx + 140, by - 270], hit=[bx - 30, by - 280, bx + 200, by - 20])

    # 몸통 (핵): 다리 여덟, 마디 몸, 얼굴
    sh = sheet(W, H, 3921)
    for i in range(4):
        for d in (-1, 1):
            x0 = bx - 50 + i * 36
            leg = [(x0, by + 10), (x0 + d * 10 - 10, by + 30), (x0 + d * 18 - 24, by + 70)]
            sh.stroke(leg, 10, dark(SAND, 0.9), 255, amp=0.3)
            sh.stroke(leg, 2.4, PLUM, 230, amp=0.4)
    body = roundish(bx, by, 120, 56, 60, wob=0.03)
    def paint(f):
        f.fill_poly(body, SAND, 255)
        f.wash(bx + 20, by + 20, 90, 26, RED, alpha=230, layers=3, blur=4)      # 배 속 빨강
        f.wash(bx - 40, by - 30, 40, 12, (250, 240, 216), alpha=230, layers=2, blur=3)
    masked_fill(sh, body, paint, 3922)
    for k in range(4):   # 마디 줄
        x = bx - 30 + k * 36
        sh.stroke(bezier((x, by - 54), (x + 8, by - 20), (x + 8, by + 20), (x, by + 54), 12), 2.2, (180, 150, 110), 220, amp=0.3)
    sh.stroke(body + [body[0]], 4.0)
    eyes(sh, (bx - 96, bx - 70), by - 18, 6)
    brow(sh, bx - 110, by - 38, bx - 86, by - 30)
    brow(sh, bx - 56, by - 38, bx - 80, by - 30)
    sh.stroke([(bx - 100, by + 12), (bx - 90, by + 6), (bx - 80, by + 12), (bx - 70, by + 6)], 2.4, amp=0.2)
    save_part(sh.result(), 'scorpion_core')
    part('scorpion_core', z=0, pivot=[bx, by], point=[bx + 30, by + 90], hit=[bx - 120, by - 56, bx + 120, by + 56])

    # 집게 (몸 뒤에서 앞으로): 빨간 집게 둘, 팔 뿌리는 머리 뒤에 숨는다
    sh = sheet(W, H, 3941)
    claw(sh, (bx - 64, by - 30), (bx - 150, by - 116), 54, RED, 3942, open_=0.4)
    cx, cy = claw(sh, (bx - 70, by + 26), (bx - 166, by + 34), 54, RED, 3946, open_=0.3)
    save_part(sh.result(), 'scorpion_claw')
    part('scorpion_claw', z=-1, pivot=[bx - 70, by], point=[bx - 200, by - 170],
         hit=[cx - 90, by - 160, bx - 90, by + 60])


# ================================================================ 5-7 모래시계 거인 (탑)
GLASS = (236, 244, 250)
WOOD = (176, 128, 92)
HOURGLASS = (   # (이름, 모래 색, 가운데 y, 반지름) 아래부터
    ('low', YELLOW, 318, 66),
    ('waist', MAGENTA, 214, 36),
    ('top', RED, 116, 58),
)


def bulb_outline(cx, cy, r, up):
    """모래시계 유리 방울: 넓은 쪽(up 이면 위)은 둥글고 반대쪽은 목으로 좁아진다. 목 끝은 가운데 ± NECK."""
    s = -1 if up else 1                      # 목이 있는 쪽 (위 방울은 위로, 아래 방울은 아래로 뾰족하다)
    neck = cy + s * r * 1.0
    wide = cy - s * r * 0.45
    far = cy - s * r * 0.95
    left = bezier((cx - NECK, neck), (cx - r * 0.3, cy + s * r * 0.55), (cx - r * 1.08, cy + s * r * 0.2), (cx - r, wide), 18)
    cap = bezier((cx - r, wide), (cx - r * 0.95, far), (cx + r * 0.95, far), (cx + r, wide), 24)[1:]
    right = [(2 * cx - x, y) for x, y in reversed(left)][1:]
    return left + cap + right, neck, far


NECK = 9


def hourglass_piece(i):
    name, sand, cy, r = HOURGLASS[i]
    W, H = 300, 400
    sh = sheet(W, H, 4001 + i * 10)
    cx = 150
    if name == 'waist':
        # 허리: 가는 유리 목에 자홍 모래가 졸졸, 나무 띠에 자홍 보석, 양옆으로 나무 팔
        for d in (-1, 1):
            arm = bezier((cx + d * 34, cy), (cx + d * 62, cy + 8), (cx + d * 80, cy - 4), (cx + d * 88, cy - 30), 14)
            sh.stroke(arm, 11, WOOD, 255, amp=0.3)
            sh.stroke(tube(arm, 11, 11)[:15], 2.2, PLUM, 220, amp=0.3)
            sh.stroke(tube(arm, 11, 11)[15:], 2.2, PLUM, 220, amp=0.3)
            cut.filled(sh, roundish(cx + d * 89, cy - 36, 11, 10, 20), (214, 170, 130), 255, None, 4002 + d, width=2.6, solid=True)
        neck = bezier((cx - 26, cy - r), (cx - NECK, cy - r * 0.6), (cx - NECK, cy + r * 0.6), (cx - 26, cy + r), 16) + \
            bezier((cx + 26, cy + r), (cx + NECK, cy + r * 0.6), (cx + NECK, cy - r * 0.6), (cx + 26, cy - r), 16)
        def paint(f):
            f.fill_poly(neck, GLASS, 235)
            f.stroke([(cx, cy - r), (cx + 1, cy + r)], 4, sand, 240, amp=0.2, taper=False)   # 졸졸 흐르는 모래
            f.wash(cx - 10, cy - r * 0.5, 3, 10, WHITE, alpha=220, layers=1, blur=1)
        masked_fill(sh, neck, paint, 4004)
        sh.stroke(neck[:17], 3.2)
        sh.stroke(neck[17:], 3.2)
        band = [(cx - 38, cy - 9), (cx + 38, cy - 9), (cx + 38, cy + 9), (cx - 38, cy + 9)]
        cut.filled(sh, band, WOOD, 250, (214, 170, 130), 4005, width=3.0, solid=True)
        gem = [(cx, cy - 12), (cx + 10, cy), (cx, cy + 12), (cx - 10, cy)]
        cut.filled(sh, gem, sand, 250, WHITE, 4006, width=2.4)
        return sh.result()
    up = name == 'top'
    outline, neck_y, far_y = bulb_outline(cx, cy, r, up)
    def paint(f):
        f.fill_poly(outline, GLASS, 235)
        if up:   # 위 방울: 모래가 목 쪽으로 가라앉는다 (가운데가 움푹 꺼진 면)
            surf = cy + r * 0.3
            f.fill_poly([(cx - r * 1.2, surf - 4), (cx - r * 0.4, surf + 2), (cx, surf + 12), (cx + r * 0.4, surf + 2),
                         (cx + r * 1.2, surf - 4), (cx + r * 1.2, cy + r * 1.3), (cx - r * 1.2, cy + r * 1.3)], sand, 235)
            f.wash(cx + r * 0.3, surf + 14, r * 0.3, 8, light(sand, 0.4), alpha=180, layers=2, blur=2)
        else:    # 아래 방울: 가운데로 쌓인 모래 언덕, 위에서 모래가 떨어진다
            base = cy + r * 0.95
            f.fill_poly([(cx - r * 1.2, base), (cx - r * 0.8, cy + r * 0.45), (cx - r * 0.2, cy + r * 0.05), (cx, cy),
                         (cx + r * 0.2, cy + r * 0.05), (cx + r * 0.8, cy + r * 0.45), (cx + r * 1.2, base), (cx + r * 1.2, base + 40),
                         (cx - r * 1.2, base + 40)], sand, 235)
            f.stroke([(cx, neck_y), (cx + 1, cy)], 4, sand, 240, amp=0.2, taper=False)
            f.wash(cx + r * 0.3, cy + r * 0.4, r * 0.3, 10, light(sand, 0.4), alpha=170, layers=2, blur=2)
        f.wash(cx - r * 0.5, (cy + far_y) / 2, r * 0.13, r * 0.35, WHITE, alpha=230, layers=2, blur=2)   # 유리 반짝
    masked_fill(sh, outline, paint, 4007 + i)
    sh.stroke(outline + [outline[0]], 3.8)   # 뾰족한 끝도 막는다
    # 나무 틀: 넓은 쪽 판 + 양옆 기둥 (기둥은 목 높이까지)
    plate_y = far_y - 10 if up else far_y + 10
    plate = [(cx - r * 1.28, plate_y - 10), (cx + r * 1.28, plate_y - 10), (cx + r * 1.28, plate_y + 10), (cx - r * 1.28, plate_y + 10)]
    for d in (-1, 1):
        px = cx + d * r * 1.16
        post = [(px, plate_y), (px, neck_y)]
        sh.stroke(post, 9, WOOD, 255, amp=0.2)
        sh.stroke([(px - 4.5, plate_y), (px - 4.5, neck_y)], 2.0, PLUM, 210, amp=0.2)
        sh.stroke([(px + 4.5, plate_y), (px + 4.5, neck_y)], 2.0, PLUM, 210, amp=0.2)
        sh.wash(px, neck_y, 7, 5, (214, 170, 130), alpha=255, layers=1, blur=0.6)   # 기둥 끝 마디
    cut.filled(sh, plate, WOOD, 250, (214, 170, 130), 4008 + i, width=3.2, solid=True)
    if up:   # 얼굴: 모래 위 맑은 유리 너머로, 뚜껑 위 손잡이
        cut.filled(sh, roundish(cx, plate_y - 18, 12, 9, 20), WOOD, 250, (214, 170, 130), 4011, width=2.6, solid=True)
        ey = cy - r * 0.32
        eyes(sh, (cx - 20, cx + 8), ey, 6)
        brow(sh, cx - 34, ey - 20, cx - 10, ey - 12)
        brow(sh, cx + 22, ey - 20, cx - 2, ey - 12)
        sh.stroke(bezier((cx - 14, ey + 16), (cx - 10, ey + 11), (cx - 2, ey + 11), (cx + 2, ey + 16), 8), 2.4)
        cheeks(sh, (cx - 32, cx + 20), ey + 9, 6)
    else:    # 받침 아래 작은 나무 발 둘
        for d in (-1, 1):
            cut.filled(sh, roundish(cx + d * r * 0.85, plate_y + 16, 13, 8, 20), WOOD, 250, None, 4012 + d, width=2.6, solid=True)
    return sh.result()


def hourglass():
    _SIZE[:] = 300, 400
    for i, (name, _sand, cy, r) in enumerate(HOURGLASS):
        n = 'hourglass_' + name
        save_part(hourglass_piece(i), n)
        part(n, z=i, center=[150, cy], pivot=[150, cy + r], point=[150 + r * 1.3 + 40, cy - 6],
             hit=[150 - r * 1.2, cy - r, 150 + r * 1.2, cy + r])


# ================================================================ 6-4 천둥 북 구름
def puff_outline(cx, cy, puffs, flat=None, n=120):
    """둥근 뭉치들(puffs: (x, y, r) 가운데 기준)의 바깥 둘레. flat: 아래를 이 높이(가운데 기준)에서 평평하게."""
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        dx, dy = math.cos(a), math.sin(a)
        best = 0
        for px, py, r in puffs:
            b = px * dx + py * dy
            disc = b * b - (px * px + py * py - r * r)
            if disc >= 0:
                best = max(best, b + math.sqrt(disc))
        y = dy * best
        if flat is not None:
            y = min(y, flat)
        out.append((cx + dx * best, cy + y))
    return out


def drum(sh, x, y, r, color, seed, stick_side=1):
    """둥근 북: 옆에서 본 통에 위 가죽, 몸통에 번개·물결 무늬, 위로 북채 하나."""
    body = [(x - r, y - r * 0.3), (x + r, y - r * 0.3), (x + r * 0.9, y + r * 0.7), (x - r * 0.9, y + r * 0.7)]
    body = [body[0], body[1]] + bezier(body[1], (x + r * 1.05, y + r * 0.1), (x + r * 1.0, y + r * 0.5), body[2], 10)[1:] + \
        bezier(body[2], (x + r * 0.4, y + r * 0.9), (x - r * 0.4, y + r * 0.9), body[3], 14)[1:] + \
        bezier(body[3], (x - r * 1.0, y + r * 0.5), (x - r * 1.05, y + r * 0.1), body[0], 10)[1:-1]
    cut.filled(sh, body, color, 245, light(color, 0.5), seed, width=3.6, solid=True)
    for k in range(6):   # 테 못
        u = -0.8 + k * 0.32
        sh.wash(x + u * r, y - r * 0.18 + abs(u) * r * 0.06, 3, 3, (250, 236, 180), alpha=255, layers=1, blur=0.4)
    top = roundish(x, y - r * 0.3, r, r * 0.32, 40, wob=0.0)
    cut.filled(sh, top, (250, 244, 230), 255, None, seed + 1, width=3.2, solid=True)
    sh.ellipse(x, y - r * 0.3, r * 0.35, r * 0.11, 2.2, dark(color))
    stick = [(x + stick_side * r * 0.3, y - r * 0.5), (x + stick_side * r * 0.9, y - r * 1.3)]
    sh.stroke(stick, 7, WOOD, 255, amp=0.2)
    sh.stroke(stick, 2.0, PLUM, 220, amp=0.2)
    cut.filled(sh, roundish(stick[1][0], stick[1][1], 10, 10, 20), (250, 244, 230), 255, None, seed + 2, width=2.6, solid=True)


def drumcloud():
    """먹구름 하나가 양옆에 북 둘을 매달고 둥둥. 구름 아래는 청록 얼음빛으로 물들어 우박이 맺혔다.
    왼 북은 노랑 번개, 오른 북은 파랑 물."""
    W, H = _SIZE[:] = 460, 400
    cx, cy = 236, 150

    # 오른 북 (뒤)
    sh = sheet(W, H, 4101)
    sh.stroke([(cx + 100, cy + 30), (cx + 136, cy + 96)], 2.4, (120, 110, 140), 230, amp=0.3)
    drum(sh, cx + 150, cy + 140, 56, BLUE, 4102, stick_side=1)
    for i in range(3):   # 물결 무늬
        y = cy + 150 + i * 12
        sh.stroke([(cx + 108 + k * 8, y + 4 * math.sin(k)) for k in range(11)], 2.0, light(BLUE, 0.6), 220, amp=0.2)
    save_part(sh.result(), 'drum_right')
    part('drum_right', z=-1, pivot=[cx + 100, cy + 30], point=[cx + 150, cy + 220], hit=[cx + 90, cy + 60, cx + 210, cy + 200])

    # 구름 (핵)
    sh = sheet(W, H, 4121)
    for i, (dx, dy) in enumerate(((-60, 98), (-10, 112), (40, 100), (80, 116))):   # 맺힌 우박 (구름 뒤)
        crystal(sh, cx + dx, cy + dy, 22, light(CYAN, 0.3), 4122 + i, math.pi)
    puffs = ((-110, 20, 56), (-56, -26, 70), (20, -40, 74), (90, -10, 62), (120, 30, 48), (0, 26, 80))
    outline = puff_outline(cx, cy, puffs, flat=86)
    def paint(f):
        f.fill_poly(outline, (226, 224, 238), 255)
        f.wash(cx, cy + 66, 150, 30, CYAN, alpha=220, layers=3, blur=6)         # 아래가 청록으로 물든다
        f.wash(cx - 40, cy - 70, 60, 22, (250, 250, 255), alpha=230, layers=2, blur=4)
        f.wash(cx + 60, cy + 10, 60, 30, (190, 186, 210), alpha=160, layers=2, blur=5)
    masked_fill(sh, outline, paint, 4127)
    sh.stroke(outline + [outline[0]], 4.2)
    eyes(sh, (cx - 74, cx - 30), cy - 2, 7)
    brow(sh, cx - 90, cy - 26, cx - 60, cy - 16)
    brow(sh, cx - 14, cy - 26, cx - 44, cy - 16)
    sh.stroke(bezier((cx - 66, cy + 30), (cx - 58, cy + 22), (cx - 46, cy + 22), (cx - 38, cy + 30), 8), 2.8)
    cheeks(sh, (cx - 92, cx - 12), cy + 14, 8)
    save_part(sh.result(), 'drum_core')
    part('drum_core', z=0, pivot=[cx, cy], point=[cx + 10, cy - 128], hit=[cx - 160, cy - 110, cx + 170, cy + 90])

    # 왼 북 (앞)
    sh = sheet(W, H, 4141)
    sh.stroke([(cx - 120, cy + 40), (cx - 150, cy + 100)], 2.4, (120, 110, 140), 230, amp=0.3)
    drum(sh, cx - 160, cy + 150, 60, YELLOW, 4142, stick_side=-1)
    cut.filled(sh, bolt((cx - 176, cy + 136), 1.2, 54, 12), (255, 240, 170), 245, WHITE, 4145, width=2.4)
    save_part(sh.result(), 'drum_left')
    part('drum_left', z=1, pivot=[cx - 120, cy + 40], point=[cx - 170, cy + 232], hit=[cx - 224, cy + 66, cx - 96, cy + 210])


# ================================================================ 6-7 하늘 고래
def whale():
    """구름 사이를 헤엄치는 고래. 파란 등과 하얀 배 속에 물이 출렁, 앞 지느러미, 노란 번개 꼬리,
    머리 위 숨구멍에서 청록 얼음 물기둥이 솟는다."""
    W, H = _SIZE[:] = 460, 400
    cx, cy = 206, 270

    # 얼음 물기둥 (맨 뒤, 원거리): 숨구멍에서 솟구친 물이 그대로 얼어 깎은 얼음 결정 다발이 되었다
    sh = sheet(W, H, 4201)
    sx, sy = cx - 10, cy - 76
    spikes = ((-0.95, 62, 15), (0.9, 66, 15), (-0.55, 100, 19), (0.5, 96, 19), (-0.22, 132, 22), (0.24, 124, 21), (0.0, 156, 25))
    for i, (ang, ln, w) in enumerate(spikes):   # 옆(뒤)부터 가운데(앞)로
        prism(sh, (sx + ang * 10, sy + 4), ang, ln, w, light(CYAN, 0.25 + 0.05 * (i % 3)), 4202 + i)
    for i, (dx, dy, size, a) in enumerate(((-78, -120, 16, -0.6), (74, -128, 14, 0.7), (-36, -160, 12, -0.3),
                                           (44, -152, 13, 0.4), (-96, -70, 10, -1.0), (92, -64, 10, 1.1))):   # 튀는 얼음 조각
        prism(sh, (sx + dx, sy + dy), a, size * 2, size * 0.7, light(CYAN, 0.45), 4220 + i)
    for x, y, r in ((sx - 20, sy - 150, 8), (sx + 30, sy - 186, 7), (sx - 60, sy - 40, 6), (sx + 58, sy - 96, 7)):
        bg.sparkle_stroke(sh, x, y, r, WHITE, 245, 2.0)
    cut.filled(sh, roundish(sx, sy + 2, 26, 9, 24), light(CYAN, 0.5), 240, WHITE, 4230, width=2.6)   # 숨구멍 서리
    save_part(sh.result(), 'whale_spout')
    part('whale_spout', z=-2, pivot=[sx, sy], point=[sx + 100, sy - 150], hit=[sx - 80, sy - 190, sx + 80, sy])

    # 꼬리 (뒤, 원거리): 몸 오른쪽 끝에서 위로 젖힌 꼬리지느러미, 노란 번개 무늬
    sh = sheet(W, H, 4221)
    stem = bezier((cx + 140, cy + 10), (cx + 176, cy), (cx + 190, cy - 20), (cx + 192, cy - 50), 16)
    open_tube(sh, stem, 50, 26, BLUE, 4222)
    tx, ty = stem[-1]
    fluke = bezier((tx, ty + 6), (tx - 40, ty - 10), (tx - 60, ty - 50), (tx - 40, ty - 80), 16) + \
        bezier((tx - 40, ty - 80), (tx - 20, ty - 50), (tx, ty - 40), (tx + 4, ty - 30), 10)[1:] + \
        bezier((tx + 4, ty - 30), (tx + 10, ty - 50), (tx + 30, ty - 70), (tx + 30, ty - 96), 10)[1:] + \
        bezier((tx + 30, ty - 96), (tx + 50, ty - 50), (tx + 30, ty - 10), (tx, ty + 6), 16)[1:]
    cut.filled(sh, fluke, YELLOW, 245, light(YELLOW, 0.5), 4223, width=3.4)
    cut.filled(sh, bolt((tx - 4, ty - 20), -1.7, 50, 9), (255, 244, 190), 245, None, 4224, width=2.0)
    save_part(sh.result(), 'whale_tail')
    part('whale_tail', z=-1, pivot=[cx + 140, cy + 10], point=[tx - 10, ty - 116], hit=[tx - 70, ty - 100, tx + 50, ty + 30])

    # 몸 (핵)
    sh = sheet(W, H, 4241)
    body = bezier((cx - 180, cy + 10), (cx - 190, cy - 100), (cx + 60, cy - 110), (cx + 160, cy - 10), 40) + \
        bezier((cx + 160, cy - 10), (cx + 140, cy + 60), (cx - 20, cy + 90), (cx - 180, cy + 10), 40)[1:]
    def paint(f):
        f.fill_poly(body, (240, 244, 252), 255)
        f.fill_poly(bezier((cx - 190, cy - 4), (cx - 60, cy + 30), (cx + 80, cy + 20), (cx + 170, cy - 20), 30) +
                    [(cx + 200, cy - 200), (cx - 200, cy - 200)], BLUE, 235)
        f.wash(cx - 10, cy + 40, 110, 26, light(BLUE, 0.5), alpha=220, layers=3, blur=4)   # 배 속 물
        f.wash(cx - 80, cy - 60, 60, 16, (170, 200, 240), alpha=220, layers=2, blur=3)
    masked_fill(sh, body, paint, 4242)
    for k in range(5):   # 배 주름
        y = cy + 30 + k * 10
        sh.stroke([(cx - 130 + k * 8, y - 6), (cx + 40 - k * 6, y + 2)], 1.6, (150, 180, 220), 200, amp=0.4)
    sh.stroke(body + [body[0]], 4.4)
    eyes(sh, (cx - 120,), cy - 20, 8)
    sh.stroke(bezier((cx - 176, cy + 14), (cx - 150, cy + 30), (cx - 116, cy + 26), (cx - 96, cy + 10), 12), 3.0)
    cheeks(sh, (cx - 136,), cy + 8, 8)
    for x, y in ((cx - 30, cy - 50), (cx + 20, cy - 70), (cx + 70, cy - 50)):   # 등 물방울 점
        sh.wash(x, y, 6, 6, (210, 228, 250), alpha=230, layers=1, blur=1)
    save_part(sh.result(), 'whale_core')
    part('whale_core', z=0, pivot=[cx, cy], point=[cx, cy + 112], hit=[cx - 180, cy - 90, cx + 160, cy + 80])

    # 지느러미 (맨 앞)
    sh = sheet(W, H, 4261)
    fin = bezier((cx - 60, cy + 30), (cx - 90, cy + 60), (cx - 120, cy + 100), (cx - 150, cy + 112), 16) + \
        bezier((cx - 150, cy + 112), (cx - 90, cy + 116), (cx - 30, cy + 80), (cx - 10, cy + 40), 16)[1:]
    cut.filled(sh, fin, BLUE, 245, light(BLUE, 0.5), 4262, width=3.6)
    sh.stroke(bezier((cx - 40, cy + 50), (cx - 70, cy + 80), (cx - 100, cy + 96), (cx - 130, cy + 106), 12), 1.8,
              light(BLUE, 0.4), 220, amp=0.3)
    save_part(sh.result(), 'whale_fin')
    part('whale_fin', z=1, pivot=[cx - 40, cy + 34], point=[cx - 150, cy + 76], hit=[cx - 154, cy + 30, cx - 10, cy + 118])


# ================================================================ 7-4 연필 지우개 자
def stationery():
    """남자의 책상에서 깨어난 문구 셋. 비스듬히 겨눈 노란 연필, 통통한 자홍 지우개, 뒤에 우뚝 선 청록 자."""
    W, H = _SIZE[:] = 460, 400

    # 자 (맨 뒤 오른쪽)
    sh = sheet(W, H, 4301)
    rx0, rx1, ry0, ry1 = 330, 392, 40, 380
    ruler = [(rx0, ry0), (rx1, ry0 + 6), (rx1, ry1), (rx0, ry1)]
    cut.filled(sh, ruler, light(CYAN, 0.35), 245, WHITE, 4302, width=3.6, solid=True)
    for k in range(17):   # 눈금
        y = ry0 + 16 + k * 20
        ln = 18 if k % 5 == 0 else 10
        sh.stroke([(rx1 - 2, y), (rx1 - 2 - ln, y)], 1.8, dark(CYAN), 220, amp=0.1)
    eyes(sh, (rx0 + 14, rx0 + 34), 120, 5)
    sh.stroke([(rx0 + 16, 140), (rx0 + 32, 140)], 2.4, amp=0.2)
    cheeks(sh, (rx0 + 8, rx0 + 42), 132, 5)
    save_part(sh.result(), 'desk_ruler')
    part('desk_ruler', z=-1, pivot=[(rx0 + rx1) / 2, ry1], point=[(rx0 + rx1) / 2, ry0 - 20], hit=[rx0, ry0, rx1, ry1])

    # 지우개 (가운데 아래)
    sh = sheet(W, H, 4321)
    ex, ey = 236, 318
    block = roundish(ex, ey, 74, 50, 50, wob=0.02, k=4)
    block = [(x if abs(x - ex) < 64 else ex + math.copysign(64, x - ex), y) for x, y in block]   # 모서리가 둥근 네모
    def paint(f):
        f.fill_poly(block, light(MAGENTA, 0.45), 255)
        f.fill_poly([(ex + 10, ey - 60), (ex + 80, ey - 60), (ex + 80, ey + 60), (ex + 10, ey + 60)], (90, 120, 200), 230)   # 종이 띠
        f.wash(ex - 34, ey - 30, 20, 8, WHITE, alpha=220, layers=2, blur=2)
    masked_fill(sh, block, paint, 4322)
    sh.stroke(block + [block[0]], 3.8)
    for i, (x, y) in enumerate(((ex - 92, ey + 40), (ex - 104, ey + 30), (ex - 86, ey + 22))):   # 지우개 가루
        sh.stroke([(x, y), (x - 6, y + 2)], 3.0, light(MAGENTA, 0.3), 230, amp=0.3)
    eyes(sh, (ex - 40, ex - 14), ey - 10, 6)
    brow(sh, ex - 52, ey - 30, ex - 30, ey - 24)
    sh.stroke(bezier((ex - 36, ey + 14), (ex - 32, ey + 8), (ex - 22, ey + 8), (ex - 18, ey + 14), 8), 2.6)
    cheeks(sh, (ex - 56, ex + 2), ey + 6, 6)
    save_part(sh.result(), 'desk_eraser')
    part('desk_eraser', z=0, pivot=[ex, ey + 50], point=[ex - 10, ey - 74], hit=[ex - 74, ey - 50, ex + 74, ey + 50])

    # 연필 (맨 앞 왼쪽): 뒤끝이 오른쪽 위, 뾰족한 심이 왼쪽 아래를 겨눈다
    sh = sheet(W, H, 4341)
    ang = math.radians(150)          # 뒤끝 → 심 쪽 방향
    ca, sa = math.cos(ang), math.sin(ang)
    back = (290, 70)
    def at(u, v):
        return (back[0] + ca * u - sa * v, back[1] + sa * u + ca * v)
    w = 28
    cut.filled(sh, [at(-14, -w), at(16, -w), at(16, w), at(-14, w)], light(MAGENTA, 0.5), 250, None, 4342, width=3.2, solid=True)
    cut.filled(sh, [at(16, -w), at(40, -w), at(40, w), at(16, w)], (200, 200, 210), 250, None, 4343, width=3.2, solid=True)
    body = [at(40, -w), at(230, -w), at(230, w), at(40, w)]
    def paint(f):
        f.fill_poly(body, YELLOW, 255)
        f.fill_poly([at(40, -w * 0.33), at(230, -w * 0.33), at(230, w * 0.33), at(40, w * 0.33)], light(YELLOW, 0.3), 255)
    masked_fill(sh, body, paint, 4344)
    sh.stroke(body + [body[0]], 3.6)
    wood = [at(230, -w), at(296, -w * 0.25), at(296, w * 0.25), at(230, w)]
    cut.filled(sh, wood, (240, 214, 170), 255, None, 4345, width=3.2, solid=True)
    cut.filled(sh, [at(296, -w * 0.25), at(318, 0), at(296, w * 0.25)], (60, 54, 74), 255, None, 4346, width=2.6, solid=True)
    fx, fy = at(150, 0)
    eyes(sh, (fx - 18, fx + 6), fy - 6, 5.5)
    brow(sh, fx - 30, fy - 24, fx - 8, fy - 16)
    sh.stroke([(fx - 14, fy + 12), (fx + 2, fy + 12)], 2.4, amp=0.2)
    save_part(sh.result(), 'desk_pencil')
    part('desk_pencil', z=1, pivot=list(back), point=[120, 90],
         hit=[at(318, 0)[0], back[1] - 30, back[0] + 20, at(318, 0)[1] + 20])


# ================================================================ 7-7 잉크통 지킴이
def inkbottle():
    """봉인 장소의 검정 잉크통이 일어난 지킴이. 유리병 속에 검정 잉크가 출렁, 상표에 얼굴, 마개 위엔 여섯 색 방울 왕관.
    왼쪽 위 붓 팔(빨강), 왼쪽 아래 펜 팔(파랑), 뒤로 팔레트 날개(노랑), 오른쪽 아래 물감 튜브 꼬리(초록).
    팔·꼬리는 모두 병 뒤에서 나와 유리병 위에 이음매가 없다. 꼬리가 옆으로 뻗을 자리가 있게 도화지를 넓혔다
    (병은 도화지 가운데에서 오른쪽으로 50 — 넓히기 전과 화면 자리가 같다)."""
    W, H = _SIZE[:] = 560, 400
    cx, cy = 330, 250
    INKC = (52, 44, 66)
    INK_LIGHT = (104, 94, 126)        # 잉크 팔 위쪽 윤기

    def fist(x, y, r=17):
        """쥔 손: 둥근 주먹 + 윤기 + 감아쥔 엄지 (손잡이 위에 그린다)."""
        cut.filled(sh, roundish(x, y, r, r * 0.9, 24, wob=0.06), INKC, 255, None, seed + 1, width=3.0, solid=True)
        sh.wash(x - r * 0.3, y - r * 0.35, r * 0.45, r * 0.25, INK_LIGHT, alpha=200, layers=2, blur=1.5)
        sh.stroke(bezier((x - r * 0.9, y + r * 0.1), (x - r * 0.4, y + r * 0.6), (x + r * 0.3, y + r * 0.6), (x + r * 0.7, y + r * 0.2), 8),
                  2.4, amp=0.2)

    # 팔레트 날개 (맨 뒤, 원거리)
    sh = sheet(W, H, 4401)
    px, py = cx + 70, cy - 150
    pal = roundish(px, py, 96, 66, 60, wob=0.06, k=3, phase=1.0)
    cut.filled(sh, pal, (236, 210, 170), 250, (250, 236, 210), 4402, width=3.6, solid=True)
    sh.ellipse(px + 50, py + 24, 14, 11, 3.0)
    for i, (dx, dy, c) in enumerate(((-56, -10, YELLOW), (-24, -36, CYAN), (14, -40, MAGENTA), (46, -16, YELLOW),
                                     (-36, 26, GREEN))):
        cut.filled(sh, roundish(px + dx, py + dy, 17, 14, 24, wob=0.1, k=5), c, 245, light(c, 0.5), 4403 + i, width=2.4)
    save_part(sh.result(), 'ink_palette')
    part('ink_palette', z=-3, pivot=[cx + 40, cy - 80], point=[px + 30, py - 82], hit=[px - 96, py - 66, px + 96, py + 66])

    # 물감 튜브 꼬리 (뒤 오른쪽 아래, 원거리): 병 뒤 아래에서 오른쪽 밖으로 낮게 뻗어 나와 끝만 위로 말린다.
    # 은빛 물감 튜브 (유리병과 다른 색), 가운데 초록 상표 띠, 끝 뚜껑에서 초록 물감이 짜여 나온다
    sh = sheet(W, H, 4421)
    seed = 4421
    tail = bezier((cx + 60, cy + 96), (cx + 150, cy + 134), (cx + 196, cy + 118), (cx + 180, cy + 56), 24)
    TUBE = (212, 212, 226)
    open_tube(sh, tail, 44, 34, TUBE, 4422, light_c=(246, 246, 252))
    k = int(len(tail) * 0.55)   # 상표 띠: 관을 가로지르는 초록 띠
    (ax, ay), (bx, by) = tail[k - 2], tail[k + 2]
    d = math.hypot(bx - ax, by - ay) or 1
    ux, uy = (bx - ax) / d, (by - ay) / d
    nx, ny = -uy, ux
    mx, my = tail[k]
    hw = (44 + (34 - 44) * k / (len(tail) - 1)) / 2 + 1
    band = [(mx - ux * 9 + nx * hw, my - uy * 9 + ny * hw), (mx + ux * 9 + nx * hw, my + uy * 9 + ny * hw),
            (mx + ux * 9 - nx * hw, my + uy * 9 - ny * hw), (mx - ux * 9 - nx * hw, my - uy * 9 - ny * hw)]
    cut.filled(sh, band, GREEN, 245, light(GREEN, 0.5), 4426, width=2.6, solid=True)
    tx, ty = tail[-1]
    cut.filled(sh, [(tx - 18, ty + 4), (tx + 18, ty + 4), (tx + 14, ty - 14), (tx - 14, ty - 14)], (120, 110, 140), 250,
               None, 4424, width=2.6, solid=True)   # 목
    cut.filled(sh, [(tx - 11, ty - 14), (tx + 11, ty - 14), (tx + 11, ty - 32), (tx - 11, ty - 32)], GREEN, 250,
               light(GREEN, 0.5), 4423, width=2.8, solid=True)   # 뚜껑
    blob = bezier((tx - 6, ty - 32), (tx - 26, ty - 46), (tx - 10, ty - 72), (tx + 4, ty - 62), 12) +         bezier((tx + 4, ty - 62), (tx + 22, ty - 72), (tx + 28, ty - 46), (tx + 6, ty - 32), 12)[1:]
    cut.filled(sh, blob, GREEN, 245, light(GREEN, 0.6), 4425, width=2.6)
    save_part(sh.result(), 'ink_tube')
    part('ink_tube', z=-2, pivot=[cx + 60, cy + 96], point=[tx, ty - 90], hit=[cx + 114, ty - 76, tx + 30, cy + 130])

    # 잉크통 (핵)
    sh = sheet(W, H, 4441)
    bottle = bezier((cx - 40, cy - 120), (cx - 42, cy - 96), (cx - 110, cy - 90), (cx - 112, cy - 40), 16) + \
        [(cx - 114, cy + 110), (cx + 114, cy + 110)] + \
        bezier((cx + 112, cy - 40), (cx + 110, cy - 90), (cx + 42, cy - 96), (cx + 40, cy - 120), 16)
    def paint(f):
        f.fill_poly(bottle, (232, 236, 246), 240)
        f.fill_poly([(cx - 130, cy - 30), (cx + 130, cy - 30), (cx + 130, cy + 130), (cx - 130, cy + 130)], INKC, 250)   # 검정 잉크
        f.wash(cx - 70, cy - 70, 16, 24, WHITE, alpha=230, layers=2, blur=2)
        f.wash(cx + 60, cy + 70, 40, 24, (90, 80, 110), alpha=180, layers=2, blur=4)
    masked_fill(sh, bottle, paint, 4442)
    sh.stroke([(x, cy - 30 + 6 * math.sin((x - cx) / 14)) for x in range(cx - 108, cx + 110, 4)], 2.4, (120, 110, 140), 230, amp=0.4)
    sh.stroke(bottle + [bottle[0]], 4.4)
    label = [(cx - 70, cy + 4), (cx + 70, cy + 4), (cx + 70, cy + 84), (cx - 70, cy + 84)]
    cut.filled(sh, label, (250, 244, 228), 255, None, 4443, width=3.0, solid=True)
    eyes(sh, (cx - 40, cx - 6), cy + 34, 7)
    brow(sh, cx - 56, cy + 14, cx - 28, cy + 22)
    brow(sh, cx + 10, cy + 14, cx - 18, cy + 22)
    sh.stroke(bezier((cx - 34, cy + 66), (cx - 28, cy + 58), (cx - 16, cy + 58), (cx - 10, cy + 66), 8), 2.8)
    cork = [(cx - 44, cy - 120), (cx + 44, cy - 120), (cx + 40, cy - 156), (cx - 40, cy - 156)]
    cut.filled(sh, cork, (176, 128, 92), 250, (214, 170, 130), 4444, width=3.4, solid=True)
    for i, (dx, c) in enumerate(((-50, RED), (-30, YELLOW), (-10, GREEN), (10, CYAN), (30, BLUE), (50, MAGENTA))):
        ink_drop(sh, cx + dx, cy - 170 - (8 if abs(dx) == 10 else 0), 10, c, 4445 + i, 2.4)
    save_part(sh.result(), 'ink_core')
    part('ink_core', z=0, pivot=[cx, cy], point=[cx, cy + 134], hit=[cx - 114, cy - 160, cx + 114, cy + 110])

    # 펜 팔 (아래): 병 왼쪽 뒤에서 나와 팔꿈치를 굽혀 앞으로 내민 손이 펜을 쥐었다. 펜촉 끝에 파란 잉크가 맺힌다
    sh = sheet(W, H, 4461)
    seed = 4461
    arm = bezier((cx - 80, cy + 64), (cx - 156, cy + 84), (cx - 182, cy + 64), (cx - 194, cy + 40), 20)
    open_tube(sh, arm, 34, 26, INKC, 4462, light_c=INK_LIGHT)
    hx, hy = arm[-1]
    sh.stroke([(hx + 14, hy - 4), (hx - 44, hy + 6)], 13, BLUE, 255, amp=0.2)        # 펜대
    sh.stroke([(hx + 14, hy - 4), (hx - 44, hy + 6)], 2.2, PLUM, 220, amp=0.2)
    nx, ny = hx - 44, hy + 6
    nib = bezier((nx, ny - 9), (nx - 18, ny - 6), (nx - 36, ny + 2), (nx - 52, ny + 8), 10) +         bezier((nx - 52, ny + 8), (nx - 36, ny + 10), (nx - 18, ny + 12), (nx, ny + 9), 10)[1:]
    cut.filled(sh, nib, (214, 214, 226), 250, WHITE, 4463, width=3.0, solid=True)
    sh.stroke([(nx - 4, ny + 1), (nx - 46, ny + 7)], 1.8, amp=0.2)
    sh.wash(nx - 50, ny + 8, 6, 5, BLUE, alpha=240, layers=2, blur=1)
    cut.filled(sh, drop_pts(nx - 54, ny + 30, 6), BLUE, 240, WHITE, 4464, width=2.0)
    fist(hx, hy)
    save_part(sh.result(), 'ink_pen')
    part('ink_pen', z=-1, pivot=[cx - 80, cy + 64], point=[hx - 30, hy - 60], hit=[nx - 56, hy - 24, cx - 112, cy + 100])

    # 붓 팔 (위): 병 왼쪽 어깨 뒤에서 나와 팔꿈치를 굽혀 굵은 붓을 위로 치켜든다, 붓끝에 빨강
    sh = sheet(W, H, 4481)
    seed = 4481
    arm = bezier((cx - 80, cy - 14), (cx - 156, cy - 4), (cx - 184, cy - 42), (cx - 184, cy - 86), 20)
    open_tube(sh, arm, 34, 26, INKC, 4482, light_c=INK_LIGHT)
    hx, hy = arm[-1]
    handle = [(hx + 8, hy + 30), (hx - 14, hy - 60)]   # 거의 곧추 세워 쥔다
    sh.stroke(handle, 14, (176, 128, 92), 255, amp=0.2)
    sh.stroke(handle, 2.4, PLUM, 220, amp=0.2)
    tipc = bezier((hx - 22, hy - 56), (hx - 42, hy - 70), (hx - 46, hy - 100), (hx - 36, hy - 126), 12) +         bezier((hx - 36, hy - 126), (hx - 18, hy - 104), (hx - 4, hy - 84), (hx - 8, hy - 58), 12)[1:]
    cut.filled(sh, tipc, RED, 245, light(RED, 0.5), 4483, width=3.0)
    fist(hx, hy)
    save_part(sh.result(), 'ink_brush')
    part('ink_brush', z=-1, pivot=[cx - 80, cy - 14], point=[hx - 30, hy - 140], hit=[hx - 52, hy - 130, cx - 112, cy + 10])


# 보스 크기 배율 (실제 크기 기반: 유닛 하나를 1m 쯤으로 보고 크기를 눌러 맞춘다. 전투 화면은 도화지 아래 가운데를 땅에 두고 키운다).
# 에피 7 작업실은 종이 그림인 유닛보다 문구가 큰 세상이라 연필·잉크통이 크다
BOSS_SCALE = {'turtle': 1.0, 'bird': 0.9, 'snake': 1.0, 'flower': 1.0, 'crab': 0.85, 'jelly': 0.95, 'kite': 0.85,
              'windmill': 1.3, 'scorpion': 0.85, 'hourglass': 1.05, 'drum': 1.1, 'whale': 1.25, 'desk': 1.0, 'ink': 1.0}

BOSSES = {'turtle': turtle, 'bird': bird, 'snake': snake, 'flower': flower, 'crab': crab, 'jelly': jelly,
          'kite': kites, 'windmill': windmill, 'scorpion': scorpion, 'hourglass': hourglass,
          'drum': drumcloud, 'whale': whale, 'desk': stationery, 'ink': inkbottle}


# ================================================================ 체력바 자리
# 전투 화면은 부위 체력바를 point 에서 BAR_DY 아래(PIL)에 그리고, 그 위에 이름, 오른쪽에 원소 마크·잠김을 쓴다
BAR_DY = 18
BAR_LEFT, BAR_RIGHT, BAR_UP, BAR_DOWN = 46, 96, 34, 10   # 체력바 가운데 기준 글씨까지 차지하는 칸
BAR_GAP = 10                                               # 부위 그림 위 끝과 체력바 사이
SCREEN_ROOM = 520                                          # 땅(도화지 아래)에서 화면 위 버튼 줄 아래까지 높이


def place_bars(names, scale=1.0):
    """부위마다 체력바 자리(point)를 그림에서 정한다: 부위 그림 가운데 위로, 다른 부위 체력바와 겹치면 더 위로,
    위에 자리가 없으면 부위 아래로. 탑 칸(center)은 손으로 정한 옆자리 그대로."""
    from PIL import Image, ImageChops
    cores = {k: m.get('core', False) for k, m in load_monsters().items()}
    boxes = []
    todo = []
    # 체력바·글씨 크기는 화면에서 그대로라 도화지 좌표로는 배율만큼 나눈다
    left, right, up, down, gap, dy = (c / scale for c in (BAR_LEFT, BAR_RIGHT, BAR_UP, BAR_DOWN, BAR_GAP, BAR_DY))
    masks = {n: Image.open(os.path.join(cut.ROOT, 'image', 'boss', n + '.png')).getchannel('A').point(lambda a: 255 if a > 60 else 0)
             for n in names}
    for n in names:
        if 'center' in META[n]:
            continue
        seen = masks[n]
        for o in names:   # 앞 부위에 가려진 곳은 빼고 보이는 데만
            if META[o]['z'] > META[n]['z']:
                seen = ImageChops.subtract(seen, masks[o])
        box = seen.getbbox() or masks[n].getbbox()
        x0, y0, x1, y1 = box
        core = cores.get(n, False)
        half = (0, y0, seen.size[0], (y0 + y1) // 2) if not core else (0, (y0 + y1) // 2, seen.size[0], y1 + 1)
        hx0, _, hx1, _ = seen.crop(half).getbbox() or box   # 위 절반(핵은 아래 절반)의 가운데: 줄·꼬리에 끌려가지 않게
        todo.append((y0, n, (hx0, y0, hx1, y1), seen.size, core))
    for _, n, (x0, y0, x1, y1), (w, h), core in sorted(todo, key=lambda t: (t[4], t[0])):
        cx = min(max((x0 + x1) / 2, left + 4), w - right - 4)
        if core:   # 몸통(핵)은 몸 바로 아래 (에피 0 대장처럼): 뒤 부위 위에 얹히지 않게
            by = y1 + gap + up
            while any(overlap(cx, by, b, left, right, up, down) for b in boxes):
                by += up + down + 4
            boxes.append((cx, by))
            META[n]['point'] = [round(cx), round(by - dy)]
            continue
        by = y0 - gap - down
        while any(overlap(cx, by, b, left, right, up, down) for b in boxes):
            by -= up + down + 4
        if by - up < h - SCREEN_ROOM / scale:   # 위에 자리가 없다 (화면 위 버튼 줄까지): 부위 아래로
            by = y1 + gap + up
            while any(overlap(cx, by, b, left, right, up, down) for b in boxes):
                by += up + down + 4
        boxes.append((cx, by))
        META[n]['point'] = [round(cx), round(by - dy)]


def overlap(cx, by, other, left, right, up, down):
    ox, oy = other
    return cx - left < ox + right and ox - left < cx + right and by - up < oy + down and oy - up < by + down


def load_monsters():
    sys.path.insert(0, cut.ROOT)
    import toml_io
    return toml_io.load(os.path.join(cut.ROOT, 'data', 'monsters.toml'))


def sync_points():
    """data/monsters.toml 의 부위 part(z·center·pivot·point·hit) 를 META 와 맞춘다 (part 줄만 바꾼다)."""
    import re
    sys.path.insert(0, cut.ROOT)
    import toml_io
    path = os.path.join(cut.ROOT, 'data', 'monsters.toml')
    text = open(path, encoding='utf-8').read()
    for n, m in META.items():
        part_ = {k: ([round(v) for v in m[k]] if isinstance(m[k], list) else m[k])
                 for k in ('z', 'center', 'pivot', 'point', 'hit', 'scale') if k in m}
        line = 'part = ' + toml_io.value(part_)
        head = r'^\[%s\]\n(?:(?!\[).*\n)*?' % re.escape(n)   # [이름] 표 안에서만 찾는다
        text, k = re.subn('(' + head + ')part = .*$', lambda mo: mo.group(1) + line, text, count=1, flags=re.M)
        if not k:   # part 줄이 아직 없으면 표 끝에 붙인다
            body = r'^\[%s\]\n(?:(?!\[).+\n)*' % re.escape(n)
            text, k = re.subn('(' + body + ')', lambda mo: mo.group(1) + line + '\n', text, count=1, flags=re.M)
        if not k:
            print('no toml entry', n)
    toml_io.save(path, text)


def main():
    want = sys.argv[1:]
    for name, fn in BOSSES.items():
        if not want or any(name.startswith(w) for w in want):
            before = set(META)
            fn()
            mine = [n for n in META if n not in before]
            for n in mine:
                META[n]['scale'] = BOSS_SCALE[name]
            place_bars(mine, BOSS_SCALE[name])
    sync_points()


if __name__ == '__main__':
    main()
