"""전투 상태 이상 그림 (image/status/*.png). 글씨 대신 유닛 몸에 겹쳐 그린다 (battle_mode.draw_status).
에피 0 보스(tools/gen_boss.py)와 같은 그림체: 보랏빛 펜 선, 수채 번짐. 덩굴은 보스 덩굴 팔, 불꽃은 보스 불꽃 팔과 같은 모양.

도화지 W x H 는 유닛 한 명 크기를 뜻한다: 아래 가운데가 발, 위가 머리. 전투 화면은 유닛 크기에 맞춰 늘려 그린다.
- bind_back.png / bind_front.png: 묶임. 땅에서 올라온 굵은 덩굴이 허리를 한 바퀴 감았다. 큰 잎이 달리고 끝이 말렸다
  (뒤로 돌아가는 반쪽은 유닛 뒤에, 앞으로 오는 반쪽은 유닛 앞에)
- burn_0..3.png: 화상. 발밑에서 몸을 휘감고 올라오는 큰 불꽃 셋 (돌려 가며 그려 일렁인다)
- ice.png: 얼림. 몸을 가둔 비치는 얼음 덩어리. frost.png 얼리는 순간 터지는 얼음 가시, shard.png 깨질 때 조각
- poison_0..5.png: 독. 발밑 독 웅덩이에서 보글보글 올라와 터지는 보라 거품. poison_burst.png 걸리는 순간 튀는 거품
- soak_0..3.png: 물(약화·느려짐). 머리 위 비구름에서 떨어지는 물방울 + 물웅덩이. splash_0..3.png 맞는 순간 물보라
- bolt_0..2.png: 번개. 하늘에서 꽂히는 번개 (120x380, 아래 끝이 꽂히는 자리). arc_0..2.png 옆 적에게 이어지는 전기 (가로)
- grow_0..5.png: 풀 회복. 발밑 새싹이 돋고 잎이 빙글 올라온다 (한 번 재생)
- flash.png: 빛(눈부심). 눈앞에서 번쩍 퍼지는 빛살과 반짝이 (걸리는 순간, 눈부셔 헛칠 때)

실행:  python tools/gen_status.py
"""
import math
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import gen_cutscene as cut  # noqa: E402
import gen_title_bg as bg  # noqa: E402
from sketch import Sheet, bezier, PASTEL, PLUM, WATERCOLOR  # noqa: E402
from gen_boss import tube  # noqa: E402

OUT = os.path.join(cut.ROOT, 'image', 'status')
W, H = 160, 200
CX, FOOT = W / 2, H - 8
GREEN, RED = WATERCOLOR['green'], WATERCOLOR['red']
LEAF = (126, 200, 106)
VEIN = (54, 112, 58)
FRAMES = 4


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print('saved status/' + name, img.size)


# ---------------------------------------------------------------- 묶임
WAIST = FOOT - 74          # 덩굴이 감는 허리 높이
RX, RY = W * 0.34, 12      # 한 바퀴 타원 (몸에 바짝)
TILT = -0.12               # 살짝 기울게 감는다 (라디안)
THICK = 17                 # 덩굴 굵기


def vine_piece(sh, center, w0, w1, seed):
    """굵은 덩굴 토막 (보스 덩굴 팔처럼): 초록 수채 + 보랏빛 양옆 선 + 마디 + 윤기."""
    body = tube(center, w0, w1)
    f = Sheet(W, H, seed=seed)
    f.fill_poly(body, GREEN, 230)
    xs, ys = [p[0] for p in center], [p[1] for p in center]
    f.wash((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (max(xs) - min(xs)) / 2 + 8, (max(ys) - min(ys)) / 2 + 8,
           (120, 196, 104), alpha=200, layers=3, blur=3)
    sh.masked(f, bg.poly_mask((W, H), body))
    n = len(body) // 2
    sh.stroke(body[:n], 3.0)
    sh.stroke(body[n:], 3.0)
    for i in range(3, len(center) - 3, 7):   # 마디
        x, y = center[i]
        sh.stroke([(x - 2, y - 5), (x + 2, y + 5)], 2.2, VEIN, 200, amp=0.2)
    hi = [(x - 1, y - w0 * 0.22) for x, y in center[2:-2]]   # 윤기
    sh.stroke(hi, 2.4, PASTEL['mint'], 170, amp=0.3)


def leaf(sh, x, y, side, size, seed):
    """둥근 잎 (보스 덩굴 팔과 같은 모양)."""
    tip = (x + side * size * 0.5, y - size)
    pts = bezier((x, y), (x - side * size * 0.5, y - size * 0.3), (tip[0] - side * size * 0.6, tip[1] + size * 0.2), tip, 12) + \
        bezier(tip, (tip[0] + side * size * 0.6, tip[1] + size * 0.3), (x + side * size * 0.6, y - size * 0.2), (x, y), 12)[1:]
    cut.filled(sh, pts, LEAF, 240, PASTEL['mint'], seed, width=2.6)
    sh.stroke(bezier((x, y), (x + side * 2, y - size * 0.4), (tip[0], tip[1] + size * 0.4), tip, 10)[:7],
              2.0, VEIN, 200, amp=0.2)


def on_ring(a):
    x, y = RX * math.cos(a), RY * math.sin(a)
    return CX + x * math.cos(TILT) - y * math.sin(TILT), WAIST + x * math.sin(TILT) + y * math.cos(TILT)


def ring(a0, a1, n=40):
    return [on_ring(a0 + (a1 - a0) * i / (n - 1)) for i in range(n)]


def bind():
    back = Sheet(W, H, seed=7101)
    back.line = PLUM
    front = Sheet(W, H, seed=7102)
    front.line = PLUM
    # 뒤 반쪽: 허리 뒤로 돌아가는 위쪽 호 (PIL y 가 작은 쪽)
    vine_piece(back, ring(math.pi + 0.05, 2 * math.pi - 0.05), THICK - 2, THICK - 2, 7110)
    # 땅에서 올라와 오른쪽 옆구리로 이어지는 줄기 (앞)
    rx, ry = on_ring(0.0)
    stem = bezier((CX + 22, FOOT + 6), (CX + 52, FOOT - 14), (rx + 12, ry + 34), (rx, ry + 2), 24)
    vine_piece(front, stem, THICK + 3, THICK, 7111)
    # 앞 반쪽: 몸 앞을 지나는 아래쪽 호. 끝이 조금 겹쳐 매듭처럼
    vine_piece(front, ring(-0.05, math.pi + 0.15), THICK, THICK - 3, 7112)
    # 끝: 왼쪽 옆구리에서 위로 돌돌 말린 덩굴손
    ex, ey = on_ring(math.pi + 0.1)
    curl = [(ex - 6 + math.cos(a + 3.6) * (11 - a * 1.3), ey - 12 + math.sin(a + 3.6) * (11 - a * 1.3))
            for a in [i * 0.3 for i in range(26)]]
    front.stroke([(ex, ey)] + curl, 7, GREEN, 255, amp=0.3)
    front.stroke([(ex, ey)] + curl, 2.4, PLUM, 230, amp=0.4)
    # 큰 둥근 잎
    for i, (a, side, size) in enumerate(((0.5, 1, 28), (2.5, -1, 26))):
        x, y = on_ring(a)
        leaf(front, x, y - 2, side, size, 7120 + i)
    x, y = stem[9]
    leaf(front, x + 6, y, 1, 22, 7130)
    save(back.result(), 'bind_back.png')
    save(front.result(), 'bind_front.png')


# ---------------------------------------------------------------- 화상
def flame(sh, cx, base, k, lean, seed):
    """보스 불꽃(gen_boss.flame)과 같은 모양, k 배 크기, 끝이 lean 만큼 옆으로 휜다."""
    def p(dx, dy):   # 밑동에서 (dx, dy) 떨어진 점: 높이 올라갈수록 lean 만큼 기운다
        return cx + dx * k + lean * (dy / 150), base - dy * k

    outer = bezier(p(0, 0), p(-70, 6), p(-46, 90), p(-8, 150), 30) + \
        bezier(p(-8, 150), p(6, 110), p(30, 120), p(26, 96), 14)[1:] + \
        bezier(p(26, 96), p(64, 60), p(62, 4), p(0, 0), 24)[1:]
    cut.filled(sh, outer, RED, 235, PASTEL['peach'], seed, width=3.0)
    inner = bezier(p(0, 8), p(-34, 10), p(-22, 60), p(-2, 88), 20) + \
        bezier(p(-2, 88), p(24, 56), p(30, 12), p(0, 8), 20)[1:]
    cut.filled(sh, inner, (250, 196, 96), 245, (255, 244, 200), seed + 1, width=2.2)
    sh.wash(*p(0, 30), 12 * k, 16 * k, (255, 250, 228), alpha=210, layers=2, blur=2)


def burn(frame):
    sh = Sheet(W, H, seed=7300 + frame)
    sh.line = PLUM
    u = frame / FRAMES * 2 * math.pi
    sh.wash(CX, FOOT - 40, 58, 46, (255, 150, 90), alpha=80, layers=3, blur=7)   # 달아오른 빛
    # 양옆 작은 불꽃 → 가운데 큰 불꽃 (몸을 휘감고 올라온다)
    for i, (dx, k) in enumerate(((-34, 0.42), (36, 0.38), (2, 0.62))):
        kk = k * (1 + 0.08 * math.sin(u + i * 2.1))
        lean = 10 * math.sin(u + i * 1.7)
        flame(sh, CX + dx, FOOT + 4, kk, lean, 7400 + i * 7 + frame)
    for i in range(3):   # 튀어 오르는 불티
        rise = ((frame + i * 1.3) % FRAMES) / FRAMES
        x, y = CX - 30 + i * 30 + 6 * math.sin(u + i), FOOT - 104 - rise * 40
        bg.sparkle_stroke(sh, x, y, 5 * (1 - rise * 0.5), (255, 200, 110), int(230 * (1 - rise * 0.5)), 2.2)
    save(sh.result(), f'burn_{frame}.png')


# ---------------------------------------------------------------- 공용 모양
ICE = (150, 214, 240)
ICE_LINE = (64, 128, 186)
WATER = WATERCOLOR['blue']
POISON = (176, 84, 172)
BOLT = (250, 222, 96)


def drop(sh, x, y, r, color, seed, ang=-math.pi / 2, width=2.0):
    """물방울: 둥근 밑동, 뾰족한 끝이 ang 쪽 (기본은 위)."""
    tip = (x + math.cos(ang) * r * 2.1, y + math.sin(ang) * r * 2.1)
    side = ang + math.pi / 2
    a = (x + math.cos(side) * r, y + math.sin(side) * r)
    b = (x - math.cos(side) * r, y - math.sin(side) * r)
    back = (x - math.cos(ang) * r * 1.3, y - math.sin(ang) * r * 1.3)
    pts = bezier(tip, a, (a[0] - math.cos(ang) * r, a[1] - math.sin(ang) * r), back, 10) + \
        bezier(back, (b[0] - math.cos(ang) * r, b[1] - math.sin(ang) * r), b, tip, 10)[1:]
    cut.filled(sh, pts, color, 235, (236, 246, 255), seed, width=width)


def bubble(sh, x, y, r, color, seed):
    """거품: 비치는 동그라미 + 펜 테두리 + 윤기 점."""
    f = Sheet(sh.w, sh.h, seed=seed)
    f.wash(x, y, r, r, color, alpha=170, layers=2, edge=1.8, blur=1.2)
    sh.masked(f, bg.poly_mask((sh.w, sh.h), [(x + r * math.cos(a / 12 * 2 * math.pi), y + r * math.sin(a / 12 * 2 * math.pi))
                                            for a in range(12)]))
    sh.ellipse(x, y, r, r, 1.8, PLUM, 220, amp=0.3)
    sh.stroke([(x - r * 0.45, y - r * 0.2), (x - r * 0.2, y - r * 0.5)], max(1.4, r * 0.28), (255, 255, 255), 230, amp=0.1)


def zigzag(x0, y0, x1, y1, n, amp, rng):
    """(x0, y0) → (x1, y1) 사이를 n 번 꺾이는 번개 선 (가운데 선, 점마다 촘촘히)."""
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d, dx / d
    keys = [(x0, y0)]
    for i in range(1, n):
        u = i / n
        o = amp * (1 if i % 2 else -1) * rng.uniform(0.5, 1.0)
        keys.append((x0 + dx * u + nx * o, y0 + dy * u + ny * o))
    keys.append((x1, y1))
    out = []
    for (ax, ay), (bx, by) in zip(keys, keys[1:]):   # 꺾인 곳 사이를 촘촘히 (tube 굵기가 고르게)
        for k in range(6):
            out.append((ax + (bx - ax) * k / 6, ay + (by - ay) * k / 6))
    return out + [keys[-1]]


def bolt_shape(sh, center, w0, w1, seed):
    body = tube(center, w0, w1)
    sh.fill_poly(body, BOLT, 255)
    n = len(body) // 2
    sh.stroke(body[:n], 2.4, PLUM, 235, amp=0.2)
    sh.stroke(body[n:], 2.4, PLUM, 235, amp=0.2)
    sh.stroke(center[3:-3], max(1.2, min(w0, w1) * 0.25), (255, 253, 232), 220, amp=0.2)   # 가운데 하얀 심


# ---------------------------------------------------------------- 얼림: 몸을 가둔 얼음 덩어리 (비쳐 보인다)
def ice():
    sh = Sheet(W, H, seed=7501)
    sh.line = ICE_LINE
    shell = [(CX - 60, FOOT + 4), (CX - 72, FOOT - 54), (CX - 62, FOOT - 132), (CX - 30, FOOT - 182),
             (CX + 22, FOOT - 188), (CX + 62, FOOT - 140), (CX + 74, FOOT - 62), (CX + 60, FOOT + 4)]
    f = Sheet(W, H, seed=7502)
    f.fill_poly(shell, ICE, 70)
    f.wash(CX, FOOT - 92, 70, 96, (196, 236, 250), alpha=90, layers=3, blur=4)
    f.wash(CX - 28, FOOT - 130, 26, 40, (255, 255, 255), alpha=90, layers=2, blur=3)
    sh.masked(f, bg.poly_mask((W, H), shell))
    sh.stroke(shell + [shell[0]], 3.0)
    for a, b in (((CX - 62, FOOT - 132), (CX - 8, FOOT - 96)), ((CX - 8, FOOT - 96), (CX + 62, FOOT - 140)),
                 ((CX - 8, FOOT - 96), (CX + 6, FOOT + 2)), ((CX - 30, FOOT - 182), (CX - 8, FOOT - 96))):   # 깎인 면
        sh.stroke([a, b], 1.6, ICE_LINE, 120, amp=0.3)
    for x, y0, y1 in ((CX - 52, FOOT - 120, FOOT - 70), (CX - 44, FOOT - 150, FOOT - 132), (CX + 50, FOOT - 112, FOOT - 82)):
        sh.stroke([(x, y0), (x + 4, y1)], 3.2, (255, 255, 255), 230, amp=0.2)   # 윤기
    for i, (x, k) in enumerate(((CX - 46, 1.0), (CX - 20, 0.7), (CX + 30, 0.85), (CX + 52, 0.6))):   # 발밑 얼음 결정
        pts = [(x - 7 * k, FOOT + 4), (x, FOOT - 22 * k), (x + 7 * k, FOOT + 4)]
        cut.filled(sh, pts, ICE, 220, (255, 255, 255), 7510 + i, width=2.0)
    for x, y, r in ((CX + 40, FOOT - 166, 6), (CX - 58, FOOT - 40, 5), (CX + 66, FOOT - 96, 4)):
        bg.sparkle_stroke(sh, x, y, r, (255, 255, 255), 240, 2.0)
    save(sh.result(), 'ice.png')


def frost():
    """얼리는 순간 터지는 얼음 가시 (가운데에서 바깥으로)."""
    w = h = 200
    sh = Sheet(w, h, seed=7520)
    sh.line = ICE_LINE
    for i in range(8):
        a = i / 8 * 2 * math.pi + 0.2
        r0, r1, wd = 18, 92 - (i % 2) * 26, 13 - (i % 2) * 4
        cx, cy = w / 2, h / 2
        tip = (cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        base = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        side = a + math.pi / 2
        mid = (cx + math.cos(a) * (r0 + r1) * 0.42, cy + math.sin(a) * (r0 + r1) * 0.42)
        pts = [base, (mid[0] + math.cos(side) * wd / 2, mid[1] + math.sin(side) * wd / 2), tip,
               (mid[0] - math.cos(side) * wd / 2, mid[1] - math.sin(side) * wd / 2)]
        cut.filled(sh, pts, ICE, 235, (255, 255, 255), 7521 + i, width=2.2)
    sh.wash(w / 2, h / 2, 26, 26, (230, 248, 255), alpha=200, layers=2, blur=3)
    for i in range(6):
        a = i / 6 * 2 * math.pi
        bg.sparkle_stroke(sh, w / 2 + math.cos(a) * 60, h / 2 + math.sin(a) * 60, 6, (255, 255, 255), 230, 2.0)
    save(sh.result(), 'frost.png')


def shard():
    """얼음이 깨질 때 흩어지는 조각."""
    sh = Sheet(40, 40, seed=7540)
    sh.line = ICE_LINE
    cut.filled(sh, [(8, 30), (16, 6), (32, 14), (26, 34)], ICE, 240, (255, 255, 255), 7541, width=2.0)
    save(sh.result(), 'shard.png')


# ---------------------------------------------------------------- 독: 몸에서 보글보글 올라오는 보라 거품
POISON_FRAMES = 6


def poison(frame):
    sh = Sheet(W, H, seed=7600 + frame)
    sh.line = PLUM
    sh.wash(CX, FOOT - 2, 56, 9, POISON, alpha=150, layers=3, blur=2)   # 발밑 독 웅덩이
    rng = __import__('random').Random(7650)
    for i in range(7):
        x0 = CX + rng.uniform(-50, 50)
        r0 = rng.uniform(5, 10)
        ph = (frame / POISON_FRAMES + i / 7) % 1.0
        y = FOOT - 10 - ph * 150
        r = r0 * (0.6 + ph * 0.7)
        x = x0 + 6 * math.sin(ph * 6 + i)
        if ph > 0.86:   # 꼭대기에서 톡 터진다
            bg.sparkle_stroke(sh, x, y, r * 0.9, POISON, 220, 2.0)
            continue
        bubble(sh, x, y, r, POISON, 7610 + i * 11 + frame)
    save(sh.result(), f'poison_{frame}.png')


def poison_burst():
    """독이 걸리는 순간 확 튀는 보라 거품 (가운데에서 바깥으로)."""
    w = h = 200
    sh = Sheet(w, h, seed=7680)
    sh.line = PLUM
    sh.wash(w / 2, h / 2, 34, 30, POISON, alpha=170, layers=3, blur=3)
    rng = __import__('random').Random(7681)
    for i in range(10):
        a = i / 10 * 2 * math.pi + rng.uniform(-0.2, 0.2)
        d = rng.uniform(42, 80)
        bubble(sh, w / 2 + math.cos(a) * d, h / 2 + math.sin(a) * d, rng.uniform(6, 13), POISON, 7690 + i)
    save(sh.result(), 'poison_burst.png')


# ---------------------------------------------------------------- 물 (약화·느려짐): 머리 위 비구름 + 떨어지는 물방울 + 물웅덩이
SOAK_FRAMES = 4


def soak(frame):
    sh = Sheet(W, H, seed=7700 + frame)
    sh.line = PLUM
    sh.wash(CX, FOOT - 1, 54, 8, WATER, alpha=130, layers=3, blur=2)   # 물웅덩이
    for i in range(3):   # 웅덩이에 퍼지는 물결
        u = ((frame / SOAK_FRAMES) + i / 3) % 1.0
        sh.ellipse(CX - 20 + i * 20, FOOT - 1, 6 + u * 16, 2 + u * 4, 1.4, WATER, int(200 * (1 - u)), amp=0.2)
    for i, (dx, ph) in enumerate(((-34, 0.0), (-6, 0.45), (24, 0.2), (44, 0.7))):   # 떨어지는 물방울
        u = (frame / SOAK_FRAMES + ph) % 1.0
        drop(sh, CX + dx, 40 + u * (FOOT - 56), 5.5, WATER, 7720 + i * 7 + frame, ang=-math.pi / 2, width=1.6)
    # 머리 위 작은 비구름 (몽글몽글): 동그라미 넷을 합친 모양을 칠하고, 바깥 윤곽만 펜으로
    bumps = ((-30, 26, 13), (-11, 20, 17), (12, 21, 16), (31, 27, 12))
    base_y = 33
    m = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(m)
    for dx, cy, r in bumps:
        md.ellipse((CX + dx - r, cy - r, CX + dx + r, cy + r), fill=255)
    md.rectangle((CX - 42, 24, CX + 42, base_y), fill=255)
    f = Sheet(W, H, seed=7740)
    f.fill_poly([(0, 0), (W, 0), (W, base_y), (0, base_y)], (150, 176, 214), 230)
    f.wash(CX - 8, 16, 26, 10, (230, 238, 252), alpha=170, layers=2, blur=3)
    sh.masked(f, m)
    outline = []
    for dx, cy, r in bumps:   # 동그라미마다 다른 동그라미 밖으로 나온 호만 잇는다
        for j in range(25):
            a = math.pi + j / 24 * math.pi
            x, y = CX + dx + r * math.cos(a), cy + r * math.sin(a)
            inside = any((x - CX - ox) ** 2 + (y - oy) ** 2 < (orr - 0.5) ** 2 for ox, oy, orr in bumps if (ox, oy, orr) != (dx, cy, r))
            if not inside and y <= base_y:
                outline.append((x, y))
    sh.stroke([(CX - 42, base_y)] + outline + [(CX + 42, base_y)], 2.6, amp=0.4)
    sh.stroke([(CX - 42, base_y), (CX + 42, base_y)], 2.4, amp=0.4)
    save(sh.result(), f'soak_{frame}.png')


def splash(frame):
    """물이 맞는 순간: 물보라 왕관 + 사방으로 튀는 물방울."""
    w, h = 200, 160
    sh = Sheet(w, h, seed=7760 + frame)
    sh.line = PLUM
    u = (frame + 1) / 4
    cx, cy = w / 2, h - 30
    sh.wash(cx, cy, 30 + 50 * u, 10 + 8 * u, WATER, alpha=int(190 * (1.2 - u)), layers=3, blur=2)
    for i in range(7):   # 왕관 모양 물기둥 → 방울
        a = math.pi * (1.1 + i / 6 * 0.8)
        d = 20 + 70 * u
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d * 1.1 - 10 * u
        drop(sh, x, y, 7 - 3 * u, WATER, 7770 + i, ang=a, width=1.8)
    save(sh.result(), f'splash_{frame}.png')


# ---------------------------------------------------------------- 번개: 하늘에서 꽂히는 번개, 옆 적에게 이어지는 전기
BOLT_FRAMES = 3


def bolt(frame):
    w, h = 120, 380
    sh = Sheet(w, h, seed=7800 + frame)
    rng = __import__('random').Random(7810 + frame)
    main = zigzag(w / 2 + rng.uniform(-10, 10), 0, w / 2, h - 14, 7, 22, rng)
    for k in (2, 4):   # 곁가지 (줄기 뒤에)
        bx, by = main[k * 6]
        tail = zigzag(bx, by, bx + rng.choice((-1, 1)) * 34, by + 60, 3, 8, rng)
        bolt_shape(sh, tail, 9, 3, 7830 + frame * 3 + k)
    bolt_shape(sh, main, 12, 24, 7820 + frame)
    sh.wash(w / 2, h - 14, 40, 14, (255, 248, 200), alpha=220, layers=2, blur=3)   # 꽂힌 자리 빛
    sh.add_glow((255, 236, 120), blur=7, strength=1.4)
    save(sh.result(), f'bolt_{frame}.png')


def arc(frame):
    """옆 칸 적에게 이어지는 전기 줄기 (가로로 놓여 있고, 화면에서 두 점 사이로 돌리고 늘려 그린다)."""
    w, h = 260, 70
    sh = Sheet(w, h, seed=7850 + frame)
    rng = __import__('random').Random(7860 + frame)
    line = zigzag(8, h / 2, w - 8, h / 2, 8, 16, rng)
    bolt_shape(sh, line, 14, 14, 7870 + frame)
    sh.add_glow((255, 236, 120), blur=6, strength=1.3)
    save(sh.result(), f'arc_{frame}.png')


# ---------------------------------------------------------------- 풀 회복: 발밑에서 새싹이 돋고 잎이 빙글 올라온다
GROW_FRAMES = 6


def grow(frame):
    sh = Sheet(W, H, seed=7900 + frame)
    sh.line = PLUM
    u = (frame + 1) / GROW_FRAMES
    sh.wash(CX, FOOT - 70, 60, 80, (190, 236, 170), alpha=int(70 * math.sin(u * math.pi) + 20), layers=3, blur=6)
    for i, x in enumerate((CX - 44, CX + 2, CX + 46)):   # 새싹
        k = min(1.0, u * 1.8)
        top = FOOT - 30 * k - (i % 2) * 8 * k
        sh.stroke([(x, FOOT + 2), (x + 2, top)], 3.0, VEIN, 230, amp=0.3)
        if k > 0.3:
            leaf(sh, x + 1, top + 4, -1, 11 * k, 7910 + i)
            leaf(sh, x + 3, top + 6, 1, 10 * k, 7915 + i)
    for i in range(4):   # 빙글 올라가는 잎
        ph = u + i / 4
        a = ph * 5 + i * 1.6
        y = FOOT - 24 - (ph % 1.0) * 150
        x = CX + math.cos(a) * 50
        if ph % 1.0 < 0.95:
            leaf(sh, x, y, 1 if math.sin(a) > 0 else -1, 15, 7920 + i)
    for i in range(5):
        a = i * 1.3 + u * 3
        bg.sparkle_stroke(sh, CX + math.cos(a) * 44, FOOT - 40 - ((u * 120 + i * 30) % 140), 5, PASTEL['mint'], 230, 2.0)
    save(sh.result(), f'grow_{frame}.png')


# ---------------------------------------------------------------- 빛 (눈부심): 번쩍 퍼지는 빛살
LIGHT_GOLD = (247, 214, 120)


def flash():
    w = h = 200
    sh = Sheet(w, h, seed=7900)
    sh.line = PLUM
    cx, cy = w / 2, h / 2
    sh.wash(cx, cy, 70, 70, (255, 246, 214), alpha=150, layers=3, blur=10)   # 퍼지는 빛무리
    for i in range(12):   # 빛살: 긴 것·짧은 것 번갈아
        a = i / 12 * 2 * math.pi + 0.13
        r0, r1, wd = 22, 92 - (i % 2) * 30, 12 - (i % 2) * 4
        side = a + math.pi / 2
        mid = (cx + math.cos(a) * (r0 + 8), cy + math.sin(a) * (r0 + 8))
        pts = [(mid[0] + math.cos(side) * wd / 2, mid[1] + math.sin(side) * wd / 2),
               (cx + math.cos(a) * r1, cy + math.sin(a) * r1),
               (mid[0] - math.cos(side) * wd / 2, mid[1] - math.sin(side) * wd / 2)]
        cut.filled(sh, pts, LIGHT_GOLD, 225, (255, 255, 255), 7901 + i, width=2.0)
    sh.wash(cx, cy, 28, 28, (255, 252, 236), alpha=235, layers=3, blur=3)   # 가운데 하얗게
    for i in range(8):
        a = i / 8 * 2 * math.pi + 0.4
        d = 64 if i % 2 else 48
        bg.sparkle_stroke(sh, cx + math.cos(a) * d, cy + math.sin(a) * d, 7 - (i % 2) * 2, (255, 255, 255), 235, 2.0)
    save(sh.result(), 'flash.png')


def main():
    bind()
    for i in range(FRAMES):
        burn(i)
    ice()
    frost()
    shard()
    for i in range(POISON_FRAMES):
        poison(i)
    poison_burst()
    for i in range(SOAK_FRAMES):
        soak(i)
    for i in range(4):
        splash(i)
    for i in range(BOLT_FRAMES):
        bolt(i)
        arc(i)
    for i in range(GROW_FRAMES):
        grow(i)


if __name__ == '__main__':
    main()
