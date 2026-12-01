"""에피 0 보스 그림 (image/boss/*.png). 에피 0 잡몹 운반자(tools/gen_cutscene.py carrier)와 같은 그림체:
보랏빛 펜 선, 하얀 물방울 몸, 배 속에 출렁이는 색, 등의 작은 날개. 모두 왼쪽(아군 쪽)을 본다.

보스는 부위마다 따로 흐려지고 사라지므로 (PRD 6.3) 부위마다 한 장씩, 보스마다 같은 크기 도화지에
제자리에 그린다. 전투 화면은 같은 가운데에 겹쳐 그리고, 부위는 pivot 을 축으로 돌려 휘두른다.
축(pivot)·체력바 자리(point)·누르는 곳(hit)·탑 칸 가운데(center)는 data/monsters.toml 에 같은 도화지 좌표(PIL)로 적는다.

0-4 중간보스 '운반자 탑' (TW x TH): 빨강·초록·파랑 운반자가 차곡차곡 쌓인 탑. 아래 칸이 쓰러지면 위 칸들이 내려앉는다
- tower_red.png  : 맨 아래 (위 칸을 두 손으로 떠받치며 낑낑)
- tower_green.png: 가운데
- tower_blue.png : 맨 위
- tower_*_wings.png: 탑을 띄우는 날개. 늘 맨 아래 칸이 단다 (칸마다 그 칸 자리·크기에 맞춘 한 장)

0-7 최종보스 '운반자 대장' (W x H). 그리는 순서(뒤 → 앞): 날개, 덩굴 팔, 불꽃 팔, 몸통.
팔은 몸 뒤에서 뻗어 나온다 (어깨는 몸에 가려진다). 머리엔 빨강·초록·파랑 세 방울 왕관
- chief_wings.png: 물방울 날개 (물)
- chief_vine.png : 아래 덩굴 팔 (풀)
- chief_flame.png: 위 불꽃 팔 (불)
- chief_core.png : 몸통과 배 속 핵 (불)

실행:  python tools/gen_boss.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gen_cutscene as cut  # noqa: E402
import gen_title_bg as bg  # noqa: E402
from sketch import Sheet, bezier, PASTEL, PLUM, WATERCOLOR  # noqa: E402

OUT = os.path.join(cut.ROOT, 'image', 'boss')
W, H = 460, 400
WHITE = (255, 255, 255)
BODY = (250, 246, 252)        # 운반자 몸 바탕
RED, GREEN, BLUE = WATERCOLOR['red'], WATERCOLOR['green'], WATERCOLOR['blue']
CX, CY, R = 270, 215, 118     # 몸 가운데, 반지름


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print('saved boss/' + name, img.size)


def tube(center, w0, w1):
    """가운데 선을 따라 굵기가 w0 → w1 로 바뀌는 관 모양 윤곽 (팔)."""
    left, right = [], []
    n = len(center)
    for i, (x, y) in enumerate(center):
        a, b = center[max(0, i - 1)], center[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        r = (w0 + (w1 - w0) * i / (n - 1)) / 2
        left.append((x + nx * r, y + ny * r))
        right.append((x - nx * r, y - ny * r))
    return left + right[::-1]


def flame(sh, cx, base, k, seed):
    """gen_cutscene.fire 와 같은 불꽃 (장작 없이), k 배 크기."""
    outer = bezier((cx, base), (cx - 70 * k, base - 6 * k), (cx - 46 * k, base - 90 * k), (cx - 8 * k, base - 150 * k), 30) + \
        bezier((cx - 8 * k, base - 150 * k), (cx + 6 * k, base - 110 * k), (cx + 30 * k, base - 120 * k), (cx + 26 * k, base - 96 * k), 14)[1:] + \
        bezier((cx + 26 * k, base - 96 * k), (cx + 64 * k, base - 60 * k), (cx + 62 * k, base - 4 * k), (cx, base), 24)[1:]
    cut.filled(sh, outer, RED, 240, PASTEL['peach'], seed, width=3.4)
    inner = bezier((cx, base - 8 * k), (cx - 34 * k, base - 10 * k), (cx - 22 * k, base - 60 * k), (cx - 2 * k, base - 88 * k), 20) + \
        bezier((cx - 2 * k, base - 88 * k), (cx + 24 * k, base - 56 * k), (cx + 30 * k, base - 12 * k), (cx, base - 8 * k), 20)[1:]
    cut.filled(sh, inner, (250, 196, 96), 245, (255, 244, 200), seed + 1, width=2.4)
    sh.wash(cx, base - 30 * k, 12 * k, 16 * k, (255, 250, 228), alpha=220, layers=2, blur=2)


def body_points():
    """운반자 몸과 같은 둥근 물방울 (아래가 살짝 처지고 물결진다)."""
    return [(CX + math.cos(a) * R * (1 + 0.04 * math.sin(3 * a)),
             CY + math.sin(a) * R * (1 if math.sin(a) < 0 else 1.06) + (10 * math.sin(a * 5) if math.sin(a) > 0.5 else 0))
            for a in [2 * math.pi * i / 90 for i in range(90)]]


# ================================================================ 부위
def wings():
    """물방울 날개: 운반자 날개를 크게 (몸 뒤 위로 두 장), 끝에 파랑이 고여 똑똑 떨어진다."""
    sh = Sheet(W, H, seed=901)
    sh.line = PLUM
    pale = (230, 238, 252)
    for i, (root, c1, c2, tip, c3, c4) in enumerate((
            ((CX + 20, CY - 90), (CX + 40, CY - 170), (CX + 120, CY - 214), (CX + 168, CY - 180),
             (CX + 190, CY - 150), (CX + 150, CY - 96)),    # 뒤 날개 (높이)
            ((CX + 50, CY - 60), (CX + 110, CY - 120), (CX + 170, CY - 120), (CX + 182, CY - 82),
             (CX + 190, CY - 46), (CX + 130, CY - 30)))):   # 앞 날개
        wing = bezier(root, c1, c2, tip, 30) + bezier(tip, c3, c4, (root[0] + 10, root[1] + 24), 20)[1:]
        f = Sheet(W, H, seed=902 + i)
        f.fill_poly(wing, pale, 230)
        f.wash(tip[0] - 14, tip[1] + 12, 40, 30, BLUE, alpha=190, layers=3, blur=3)   # 끝에 고인 물
        f.wash(tip[0] - 50, tip[1] + 24, 30, 18, (166, 204, 242), alpha=160, layers=2, blur=3)
        f.wash(root[0] + 34, root[1] - 18, 22, 12, WHITE, alpha=200, layers=2, blur=2)
        sh.masked(f, bg.poly_mask((W, H), wing))
        veins(sh, wing, root, bezier(root, c1, c2, tip, 30), 902 + i)
        sh.stroke(wing + [wing[0]], 3.2)
    # 떨어지는 물방울
    for i, (x, y, r) in enumerate(((CX + 176, CY - 26, 8), (CX + 158, CY + 10, 6), (CX + 182, CY + 36, 4.5))):
        drop = [(x + math.sin(a) * r * min(1.0, (1 - math.cos(a)) * 0.9), y - math.cos(a) * r * 1.5)
                for a in [2 * math.pi * k / 32 for k in range(32)]]
        cut.filled(sh, drop, BLUE, 230, (190, 214, 246), 910 + i, width=2.2)
    return sh.result()


def ink_drop(sh, x, y, r, color, seed, width=2.6):
    """끝이 뾰족한 잉크 방울 (뾰족한 끝이 위)."""
    pts = [(x + math.sin(a) * r * min(1.0, (1 - math.cos(a)) * 0.9), y - math.cos(a) * r * 1.5)
           for a in [2 * math.pi * k / 32 for k in range(32)]]
    cut.filled(sh, pts, color, 240, WHITE, seed, width=width)


def crown(sh):
    """대장 왕관: 머리 위에 빨강·초록·파랑 잉크 방울 셋 (에피 0 운반자들이 나르는 세 색)."""
    for i, (dx, col, r) in enumerate(((-30, GREEN, 13), (2, RED, 17), (34, BLUE, 13))):
        ink_drop(sh, CX + dx, CY - R - 12 - (10 if dx == 2 else 0), r, col, 922 + i, 3.0)


def core():
    """몸통: 운반자처럼 하얀 물방울 몸, 배 속엔 빨강이 가득 출렁이고 그 안에 핵이 빛난다. 머리엔 세 색 왕관."""
    sh = Sheet(W, H, seed=921)
    sh.line = PLUM
    crown(sh)   # 몸 뒤로 살짝 묻힘
    body = body_points()
    f = Sheet(W, H, seed=923)
    f.fill_poly(body, BODY, 252)   # 뒤의 날개·팔이 비치지 않게
    f.wash(CX, CY + 52, 104, 62, RED, alpha=255, layers=3, blur=3)          # 배 속에 담긴 빨강
    f.wash(CX + 24, CY + 36, 44, 24, RED, alpha=210, layers=2, blur=2)
    f.wash(CX - 4, CY + 58, 26, 24, (250, 196, 96), alpha=230, layers=3, blur=3)   # 핵의 빛
    f.wash(CX - 50, CY - 62, 30, 20, WHITE, alpha=220, layers=2, blur=2)    # 윤기
    sh.masked(f, bg.poly_mask((W, H), body))
    surface = [(x, CY + 6 + 7 * math.sin((x - CX) / 13)) for x in range(CX - 104, CX + 108, 4)]
    sh.stroke(surface, 2.6, tuple(int(c * 0.75) for c in RED), 230, amp=0.4)   # 출렁이는 수면
    # 핵: 다이아몬드 모양 결정
    kx, ky = CX - 4, CY + 58
    gem = [(kx, ky - 26), (kx + 18, ky), (kx, ky + 24), (kx - 18, ky)]
    cut.filled(sh, gem, (255, 226, 150), 245, WHITE, 924, width=2.8)
    sh.stroke([(kx, ky - 22), (kx, ky + 20)], 1.4, (230, 150, 90), 200, amp=0.2)
    bg.sparkle_stroke(sh, kx + 26, ky - 22, 7, (255, 236, 170), 240, 2.0)
    sh.stroke(body + [body[0]], 4.4)
    # 얼굴: 왼쪽(아군 쪽)을 보고, 눈썹을 살짝 찌푸렸다
    for ex in (CX - 62, CX - 18):
        sh.wash(ex, CY - 30, 8, 10, (44, 34, 58), alpha=255, layers=1, blur=0.6)
        sh.wash(ex - 2.5, CY - 34, 2.6, 2.6, WHITE, alpha=255, layers=1, blur=0.2)
    sh.stroke([(CX - 74, CY - 50), (CX - 52, CY - 44)], 3.0, amp=0.3)
    sh.stroke([(CX - 6, CY - 50), (CX - 28, CY - 44)], 3.0, amp=0.3)
    sh.stroke(bezier((CX - 50, CY - 8), (CX - 44, CY - 14), (CX - 34, CY - 14), (CX - 28, CY - 8), 10), 2.8)   # 앙다문 입
    for ex in (CX - 80, CX + 2):
        sh.wash(ex, CY - 14, 9, 5, (248, 170, 180), alpha=170, layers=1, blur=1.5)
    return sh.result()


def vine():
    """아래 덩굴 팔: 몸 왼쪽 아래(몸 뒤)에서 구불구불 뻗어 나온 초록 덩굴. 둥근 잎이 나고 끝이 말렸다."""
    sh = Sheet(W, H, seed=941)
    sh.line = PLUM
    center = bezier((CX - 60, CY + 70), (CX - 150, CY + 140), (CX - 170, CY + 40), (CX - 236, CY + 110), 48)
    arm = tube(center, 34, 18)
    f = Sheet(W, H, seed=942)
    f.fill_poly(arm, GREEN, 225)
    f.wash(CX - 150, CY + 96, 70, 30, (120, 196, 104), alpha=200, layers=3, blur=3)
    f.wash(CX - 120, CY + 106, 30, 8, PASTEL['mint'], alpha=180, layers=2, blur=2)
    sh.masked(f, bg.poly_mask((W, H), arm))
    n = len(arm) // 2
    sh.stroke(arm[2:n], 3.4)                    # 몸 쪽 끝은 몸 뒤에 묻히므로 양옆 선만
    sh.stroke(arm[n:-2], 3.4)
    for i in range(2, 8):   # 덩굴 마디
        x, y = center[i * 5 + 4]
        sh.stroke([(x - 5, y - 11), (x + 4, y + 11)], 1.8, (54, 112, 58), 200, amp=0.3)
    # 끝: 돌돌 말린 덩굴손
    ex, ey = center[-1]
    curl = [(ex - 12 + math.cos(a + 0.4) * (18 - a * 2.2), ey + 6 + math.sin(a + 0.4) * (18 - a * 2.2))
            for a in [i * 0.25 for i in range(28)]]
    sh.stroke([(ex, ey)] + curl, 10, GREEN, 255, amp=0.4)
    sh.stroke([(ex, ey)] + curl, 2.6, PLUM, 230, amp=0.5)
    # 둥근 잎
    for i, (t, side) in enumerate(((0.3, -1), (0.52, 1), (0.78, -1))):
        k = int(t * 48)
        x, y = center[k]
        tip = (x - 22, y + side * 40)
        leaf = bezier((x, y), (x - 26, y + side * 10), (tip[0] - 14, tip[1] - side * 6), tip, 14) +             bezier(tip, (tip[0] + 26, tip[1] + side * 2), (x + 18, y + side * 22), (x, y), 14)[1:]
        cut.filled(sh, leaf, (126, 200, 106), 240, PASTEL['mint'], 950 + i, width=2.8)
        sh.stroke(bezier((x, y), (x - 8, y + side * 14), (tip[0] + 6, tip[1] - side * 8), tip, 10)[:8],
                  1.6, (54, 112, 58), 200, amp=0.2)
    return sh.result()


def flame_arm():
    """위 불꽃 팔: 몸 왼쪽 위(몸 뒤)에서 뻗은 통통한 하얀 팔, 동그란 손 위에서 불꽃이 활활."""
    sh = Sheet(W, H, seed=961)
    sh.line = PLUM
    center = bezier((CX - 70, CY - 30), (CX - 140, CY - 30), (CX - 168, CY - 50), (CX - 192, CY - 72), 30)
    arm = tube(center, 46, 34)
    f = Sheet(W, H, seed=962)
    f.fill_poly(arm, BODY, 245)
    f.wash(CX - 180, CY - 72, 30, 22, RED, alpha=150, layers=2, blur=3)     # 손끝으로 번진 빨강
    f.wash(CX - 140, CY - 46, 24, 8, WHITE, alpha=220, layers=2, blur=2)    # 윤기
    sh.masked(f, bg.poly_mask((W, H), arm))
    n = len(arm) // 2
    sh.stroke(arm[2:n], 3.8)                    # 몸 쪽 끝은 몸 뒤에 묻히므로 양옆 선만
    sh.stroke(arm[n:-2], 3.8)
    hx, hy = center[-1]
    hand = [(hx + math.cos(a) * 25, hy + math.sin(a) * 23) for a in [2 * math.pi * k / 40 for k in range(40)]]
    cut.filled(sh, hand, BODY, 250, (248, 196, 186), 964, width=3.8)         # 동그란 손
    flame(sh, hx - 2, hy - 14, 0.7, 963)
    for x, y in ((hx - 50, hy - 80), (hx + 36, hy - 104), (hx - 16, hy - 140)):
        bg.sparkle_stroke(sh, x, y, 7, (255, 214, 120), 230, 2.2)
    return sh.result()


# ================================================================ 0-4 운반자 탑
TW, TH = 300, 400
TOWER = (   # (이름, 색, 가운데 y, 반지름) 아래부터. 칸 가운데는 monsters.toml part.center 와 같다
    ('red', RED, 318, 66),
    ('green', GREEN, 205, 54),
    ('blue', BLUE, 108, 46),
)
TX = 150


def blob(cx, cy, r, squash=1.0):
    """운반자 몸 (아래가 살짝 처지고 물결진다). squash < 1 이면 위아래로 눌린다."""
    return [(cx + math.cos(a) * r * (1 + 0.04 * math.sin(3 * a)),
             cy + math.sin(a) * r * squash * (1 if math.sin(a) < 0 else 1.06) + (5 * math.sin(a * 5) if math.sin(a) > 0.5 else 0))
            for a in [2 * math.pi * i / 72 for i in range(72)]]


def tower_piece(i):
    name, color, cy, r = TOWER[i]
    sh = Sheet(TW, TH, seed=1001 + i * 10)
    sh.line = PLUM
    cx = TX
    top = i == len(TOWER) - 1
    body = blob(cx, cy, r, 0.9 if not top else 1.0)
    f = Sheet(TW, TH, seed=1003 + i * 10)
    f.fill_poly(body, BODY, 250)
    f.wash(cx, cy + r * 0.42, r * 0.88, r * 0.5, color, alpha=255, layers=3, blur=3)   # 배 속에 담긴 색
    f.wash(cx + r * 0.2, cy + r * 0.24, r * 0.36, r * 0.2, color, alpha=200, layers=2, blur=2)
    f.wash(cx - r * 0.36, cy - r * 0.48, r * 0.28, r * 0.18, WHITE, alpha=220, layers=2, blur=2)    # 윤기
    sh.masked(f, bg.poly_mask((TW, TH), body))
    surface = [(x, cy + r * 0.08 + 3.5 * math.sin((x - cx) / 7)) for x in range(int(cx - r * 0.86), int(cx + r * 0.9), 4)]
    sh.stroke(surface, 2.2, tuple(int(c * 0.75) for c in color), 230, amp=0.4)   # 출렁이는 수면
    sh.stroke(body + [body[0]], 3.8)
    # 얼굴 (왼쪽을 본다)
    ey = cy - r * 0.32
    if i == 0:   # 맨 아래: 위를 떠받치느라 질끈 감은 눈 > <, 꾹 다문 입
        for ex, d in ((cx - 30, 1), (cx + 4, -1)):
            sh.stroke([(ex - 7 * d, ey - 6), (ex + 3 * d, ey), (ex - 7 * d, ey + 6)], 2.8, amp=0.2)
        sh.stroke([(cx - 20, ey + 20), (cx - 6, ey + 20)], 2.6, amp=0.3)
        for x, y in ((cx + 30, ey - 12), (cx + 38, ey - 2)):   # 땀방울
            ink_drop(sh, x, y, 4, (166, 204, 242), 1009 + int(x), 1.6)
    else:
        for ex in (cx - 26, cx + 2):
            sh.wash(ex, ey, 5, 6, (44, 34, 58), alpha=255, layers=1, blur=0.6)
            sh.wash(ex - 1.5, ey - 2.5, 1.6, 1.6, WHITE, alpha=255, layers=1, blur=0.2)
        if top:   # 맨 위: 신이 나서 웃는 입
            sh.stroke(bezier((cx - 18, ey + 12), (cx - 14, ey + 20), (cx - 6, ey + 20), (cx - 2, ey + 12), 8), 2.4)
        else:     # 가운데: 새침한 입
            sh.stroke(bezier((cx - 17, ey + 15), (cx - 13, ey + 11), (cx - 7, ey + 11), (cx - 3, ey + 15), 8), 2.4)
    for ex in (cx - 38, cx + 14):
        sh.wash(ex, ey + 10, 6, 3.5, (248, 170, 180), alpha=170, layers=1, blur=1.5)
    if not top:   # 위 칸을 떠받치는 짧은 두 손 (위 칸 아래쪽 양옆에)
        up = TOWER[i + 1]
        for d in (-1, 1):
            hx, hy = cx + d * (up[3] * 0.82), up[2] + up[3] * 0.62
            arm = [(cx + d * r * 0.72, cy - r * 0.42), (cx + d * r * 0.84, cy - r * 0.7), (hx + d * 2, hy + 8)]
            sh.stroke(arm, 11, BODY, 255, amp=0.3)
            sh.stroke(arm, 2.4, PLUM, 220, amp=0.4)
            hand = [(hx + math.cos(a) * 9, hy + math.sin(a) * 8) for a in [2 * math.pi * k / 24 for k in range(24)]]
            cut.filled(sh, hand, BODY, 250, None, 1005 + d, width=2.6)
    return sh.result()


# ================================================================ 고르는 부위 빛 테두리
GLOW = (255, 206, 84)


def glow(img):
    """부위 둘레에 번지는 노란 빛 테두리 (부위 고르기에서 마우스를 올린 부위 위에 겹쳐 그린다)."""
    from PIL import Image, ImageChops, ImageFilter
    mask = img.split()[3].point(lambda a: 255 if a > 60 else 0)
    ring = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(13)), mask.filter(ImageFilter.MinFilter(3)))
    ring = ring.filter(ImageFilter.GaussianBlur(2.2))
    out = Image.new('RGBA', img.size, GLOW + (0,))
    out.putalpha(ring.point(lambda a: min(255, int(a * 1.3))))
    return out


def save_part(img, name):
    save(img, name + '.png')
    save(glow(img), name + '_glow.png')


def tower_wings(i):
    """탑을 띄우는 날개: 늘 맨 아래 칸이 단다 (아래 칸이 쓰러지면 내려앉은 칸이 이어 단다).
    칸 i 의 도화지 자리·크기에 맞춰 양옆으로 펼친 운반자 날개 (위 칸·떠받치는 손을 가리지 않게 옆으로 낮게)."""
    name, color, cy, r = TOWER[i]
    sh = Sheet(TW, TH, seed=1101 + i)
    sh.line = PLUM
    cx = TX
    for d in (-1, 1):
        wing = bezier((cx + d * r * 0.7, cy - r * 0.2), (cx + d * r * 1.55, cy - r * 0.95),
                      (cx + d * r * 1.75, cy + r * 0.05), (cx + d * r * 0.8, cy + r * 0.15), 24)
        cut.filled(sh, wing, (240, 236, 250), 225, None, 1102 + i * 3 + d, width=2.8)
        root = (cx + d * r * 0.75, cy - r * 0.05)
        veins(sh, wing, root, wing[:25], 1105 + i * 3 + d, n=2, color=(170, 160, 200), width=1.4)
    return sh.result()


def veins(sh, wing, root, edge, seed, n=3, color=(140, 164, 212), width=1.6):
    """날개 결: 뿌리에서 바깥 가장자리(edge) 쪽으로 부채꼴로 뻗는 가는 선. 날개 안쪽(테두리에서 조금 들어온 곳)까지만."""
    from PIL import ImageFilter
    v = Sheet(sh.w, sh.h, seed=seed)
    for j in range(n):
        ex, ey = edge[int(len(edge) * (0.5 + 0.4 * (j + 1) / (n + 1)))]
        mx, my = (root[0] + ex) / 2, (root[1] + ey) / 2
        v.stroke(bezier(root, (mx, my - 6), (mx + (ex - mx) * 0.6, my + (ey - my) * 0.6 - 4), (ex, ey), 16),
                 width, color, 180, amp=0.4)
    inner = bg.poly_mask((sh.w, sh.h), wing).filter(ImageFilter.MinFilter(9))   # 테두리에 닿지 않게
    sh.masked(v, inner)


def main():
    for i, (name, *_rest) in enumerate(TOWER):
        save_part(tower_piece(i), f'tower_{name}')
        save(tower_wings(i), f'tower_{name}_wings.png')
    save_part(wings(), 'chief_wings')
    save_part(vine(), 'chief_vine')
    save_part(flame_arm(), 'chief_flame')
    save_part(core(), 'chief_core')

if __name__ == '__main__':
    main()
