"""원소 마크 생성 → image/common/elem_<원소>.png (전투 체력바 옆에 붙는 작은 원소 그림)

역할 마크(tools/gen_marks.py)와 같은 손그림: 보랏빛 펜 선(살짝 떨림) + 수채 물감. 물감은 그 원소 잉크 색 (painter.RGB).
불 = 불꽃, 풀 = 잎, 물 = 물방울, 번개 = 번개 줄기, 얼음 = 눈 결정, 독 = 독 거품, 빛 = 빛살 둥근 해.

실행: python tools/gen_element_marks.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sketch import Sheet, PLUM  # noqa: E402
from gen_marks import S, PEN, shape  # noqa: E402
import painter  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'image', 'common')
INK = {'fire': 'red', 'grass': 'green', 'water': 'blue', 'lightning': 'yellow', 'ice': 'cyan', 'poison': 'magenta', 'light': 'white'}


def tint(element, k=0.18):
    """잉크 색을 종이 쪽으로 살짝 (수채 물감이라 너무 탁하지 않게)."""
    return tuple(round(c + (255 - c) * k) for c in painter.RGB[INK[element]])


def circle(cx, cy, r, n=28):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def drop_pts(cx, cy, r, top):
    """물방울: 아래는 둥글고 위(top)는 뾰족."""
    pts = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(-30, 211, 10)]
    return [(cx, top)] + pts


def fire(sh):
    # 아래 둥근 몸 + 위로 일렁이는 세 갈래 끝
    pts = [(32, 57), (20, 53), (13, 43), (13, 33), (18, 24), (21, 31), (24, 18), (30, 9), (33, 20),
           (38, 13), (43, 25), (47, 21), (51, 33), (51, 43), (44, 53)]
    shape(sh, pts, tint('fire'), alpha=235)
    inner = [(32, 53), (25, 49), (23, 41), (27, 33), (30, 37), (33, 29), (37, 36), (41, 41), (39, 49)]
    shape(sh, inner, painter.RGB['yellow'], alpha=235)


def grass(sh):
    # 비스듬한 잎 하나 + 가운데 잎맥 + 곁맥
    a = math.radians(-45)
    u, p = (math.cos(a), math.sin(a)), (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
    base, L, W = (15, 50), 42, 15
    side = lambda s: [(base[0] + u[0] * L * k + p[0] * s * W * math.sin(math.pi * k) ** 0.8,   # noqa: E731
                       base[1] + u[1] * L * k + p[1] * s * W * math.sin(math.pi * k) ** 0.8) for k in [i / 12 for i in range(13)]]
    shape(sh, side(1) + side(-1)[::-1][1:-1], tint('grass'), alpha=230)
    tip = (base[0] + u[0] * L, base[1] + u[1] * L)
    sh.stroke([(base[0] - u[0] * 7, base[1] - u[1] * 7), (tip[0] - u[0] * 6, tip[1] - u[1] * 6)], 2.6, amp=0.3)   # 줄기·잎맥
    for k, s in ((0.35, 1), (0.5, -1), (0.65, 1)):
        m = (base[0] + u[0] * L * k, base[1] + u[1] * L * k)
        sh.stroke([m, (m[0] + (u[0] * 0.6 + p[0] * s) * 8, m[1] + (u[1] * 0.6 + p[1] * s) * 8)], 2.0, amp=0.2)


def water(sh):
    shape(sh, drop_pts(32, 40, 17, 6), tint('water'), alpha=230)
    sh.stroke([(24, 39), (25, 46), (30, 50)], 2.6, color=(255, 255, 255), amp=0.2)   # 반짝


def lightning(sh):
    pts = [(38, 5), (16, 35), (30, 35), (22, 59), (48, 26), (34, 26), (44, 5)]
    shape(sh, pts, tint('lightning', 0.05), alpha=245)


def ice(sh):
    shape(sh, circle(32, 32, 11, 6), tint('ice'), alpha=230)   # 가운데 육각
    for i in range(6):
        a = math.radians(90 + 60 * i)
        u = (math.cos(a), math.sin(a))
        end = (32 + u[0] * 26, 32 + u[1] * 26)
        sh.stroke([(32 + u[0] * 6, 32 + u[1] * 6), end], 3.0, amp=0.25)
        m = (32 + u[0] * 18, 32 + u[1] * 18)
        for s in (-1, 1):   # 가지
            b = math.radians(90 + 60 * i + s * 42)
            sh.stroke([m, (m[0] + math.cos(b) * 7, m[1] + math.sin(b) * 7)], 2.4, amp=0.2)


def poison(sh):
    for cx, cy, r in ((27, 38, 15), (46, 21, 8), (48, 46, 6)):
        shape(sh, circle(cx, cy, r), tint('poison'), alpha=225)
    sh.stroke([(20, 33), (22, 29), (26, 27)], 2.4, color=(255, 255, 255), amp=0.2)   # 반짝


def light(sh):
    # 둥근 해 + 둘레 여덟 개 짧고 통통한 빛살. 하양 잉크가 종이에 묻히지 않게 빛살은 금빛
    gold = (247, 212, 110)
    for i in range(8):
        a = math.radians(45 * i)
        side = a + math.pi / 2
        r0, r1, wd = 17, 28 if i % 2 == 0 else 25, 7.5
        pts = [(32 + math.cos(a) * r0 + math.cos(side) * wd, 32 + math.sin(a) * r0 + math.sin(side) * wd),
               (32 + math.cos(a) * r1, 32 + math.sin(a) * r1),
               (32 + math.cos(a) * r0 - math.cos(side) * wd, 32 + math.sin(a) * r0 - math.sin(side) * wd)]
        shape(sh, pts, gold, alpha=240)
    shape(sh, circle(32, 32, 15), painter.RGB['white'], alpha=250)
    sh.stroke([(24, 31), (25, 26), (29, 23)], 2.4, color=(255, 255, 255), amp=0.2)   # 반짝


DRAW = {'fire': fire, 'grass': grass, 'water': water, 'lightning': lightning, 'ice': ice, 'poison': poison, 'light': light}


def mark(element, seed):
    sh = Sheet(S, S, seed=seed)
    sh.line = PLUM
    DRAW[element](sh)
    return sh.result()


def main(only=None):
    os.makedirs(OUT, exist_ok=True)
    for i, el in enumerate(DRAW):
        if only and el not in only:
            continue
        img = mark(el, 2600 + i)
        img.save(os.path.join(OUT, f'elem_{el}.png'))
        print('saved common/elem_' + el, img.size)


if __name__ == '__main__':
    main(set(sys.argv[1:]))
