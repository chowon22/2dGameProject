"""전투 상태 이상 그림 (image/status/*.png). 글씨 대신 유닛 몸에 겹쳐 그린다 (battle_mode.draw_status).
보스(tools/gen_boss.py)와 같은 그림체: 보랏빛 펜 선, 수채 번짐.

도화지 W x H 는 유닛 한 명 크기를 뜻한다: 아래 가운데가 발, 위가 머리. 전투 화면은 유닛 크기에 맞춰 늘려 그린다.
- bind_back.png / bind_front.png: 묶임. 몸을 칭칭 감은 덩굴 (뒤 반쪽은 유닛 뒤에, 앞 반쪽은 유닛 앞에)
- burn_0..3.png: 화상. 발밑과 몸에서 날름거리는 불꽃 (돌려 가며 그려 일렁인다)

실행:  python tools/gen_status.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gen_cutscene as cut  # noqa: E402
from sketch import Sheet, bezier, PASTEL, PLUM, WATERCOLOR  # noqa: E402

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
def coil():
    """발목에서 가슴까지 몸을 세 바퀴 감아 올라가는 덩굴 가운데 선: [(x, y, 앞인지)]."""
    pts = []
    turns, n = 2.6, 160
    for i in range(n + 1):
        a = i / n * turns * 2 * math.pi + 0.6
        y = FOOT - 22 - (H * 0.62) * i / n
        rx = W * 0.40 - 6 * math.sin(i / n * math.pi)        # 허리께가 살짝 조인다
        pts.append((CX + rx * math.cos(a), y + 13 * math.sin(a), math.sin(a) > -0.05))
    return pts


def runs(pts, front):
    """앞(또는 뒤)에 있는 이어진 구간들."""
    out, cur = [], []
    for x, y, f in pts:
        if f == front:
            cur.append((x, y))
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [r for r in out if len(r) > 2]


def vine_stroke(sh, run, dark=False):
    sh.stroke(run, 11, PLUM, 235, amp=0.5)
    sh.stroke(run, 7, (80, 150, 74) if dark else GREEN, 255, amp=0.4)
    if not dark:
        sh.stroke([(x - 1, y - 2) for x, y in run], 2, PASTEL['mint'], 200, amp=0.3, taper=True)


def leaf(sh, x, y, side, seed):
    tip = (x + side * 16, y - 12)
    pts = bezier((x, y), (x + side * 4, y - 12), (tip[0] - side * 8, tip[1] - 4), tip, 10) + \
        bezier(tip, (tip[0] + side * 2, tip[1] + 10), (x + side * 12, y + 4), (x, y), 10)[1:]
    cut.filled(sh, pts, LEAF, 240, PASTEL['mint'], seed, width=2.0)
    sh.stroke([(x, y), ((x + tip[0]) / 2, (y + tip[1]) / 2 + 1)], 1.2, VEIN, 200, amp=0.2)


def bind():
    pts = coil()
    back = Sheet(W, H, seed=7101)
    for r in runs(pts, False):
        vine_stroke(back, r, dark=True)
    front = Sheet(W, H, seed=7102)
    for i, r in enumerate(runs(pts, True)):
        vine_stroke(front, r)
        for j, k in enumerate((0.3, 0.7)):   # 앞 구간마다 잎 두 장, 가시 하나
            x, y = r[int(k * (len(r) - 1))]
            leaf(front, x, y, -1 if j == 0 else 1, 7200 + i * 10 + j)
        x, y = r[len(r) // 2]
        front.stroke([(x, y + 3), (x + 3, y + 9)], 2.2, PLUM, 230, amp=0.1)
    # 매듭에서 늘어진 덩굴손
    x, y = pts[-1][:2]
    curl = [(x + 4 + math.cos(a) * (9 - a), y - 4 + math.sin(a) * (9 - a)) for a in [i * 0.3 for i in range(22)]]
    front.stroke([(x, y)] + curl, 2.6, VEIN, 230, amp=0.3)
    save(back.result(), 'bind_back.png')
    save(front.result(), 'bind_front.png')


# ---------------------------------------------------------------- 화상
def tongue(sh, cx, base, w, h, lean, seed):
    """날름거리는 불꽃 하나: 빨강 바깥, 노랑 속."""
    top = (cx + lean, base - h)
    outer = bezier((cx - w / 2, base), (cx - w * 0.7, base - h * 0.45), (top[0] - w * 0.25, top[1] + h * 0.35), top, 18) + \
        bezier(top, (top[0] + w * 0.2, top[1] + h * 0.4), (cx + w * 0.7, base - h * 0.4), (cx + w / 2, base), 18)[1:]
    cut.filled(sh, outer, RED, 225, PASTEL['peach'], seed, width=2.2)
    iw, ih = w * 0.5, h * 0.55
    itop = (cx + lean * 0.5, base - ih)
    inner = bezier((cx - iw / 2, base - 2), (cx - iw * 0.6, base - ih * 0.5), (itop[0] - iw * 0.2, itop[1] + ih * 0.3), itop, 14) + \
        bezier(itop, (itop[0] + iw * 0.2, itop[1] + ih * 0.3), (cx + iw * 0.6, base - ih * 0.5), (cx + iw / 2, base - 2), 14)[1:]
    cut.filled(sh, inner, (250, 196, 96), 240, (255, 244, 200), seed + 1, width=0)


# 불꽃 자리: (x, 밑동 y, 너비, 키) — 발밑에 큰 불, 몸 여기저기 작은 불
TONGUES = [(CX - 36, FOOT, 30, 48), (CX + 2, FOOT + 2, 36, 64), (CX + 38, FOOT, 28, 44),
           (CX - 30, FOOT - 78, 22, 40), (CX + 32, FOOT - 104, 20, 36), (CX - 4, FOOT - 132, 18, 30)]


def burn(frame):
    sh = Sheet(W, H, seed=7300 + frame)
    u = frame / FRAMES * 2 * math.pi
    for i, (x, base, w, h) in enumerate(TONGUES):
        k = 1 + 0.16 * math.sin(u + i * 1.9)                     # 프레임마다 키가 들쭉날쭉
        lean = 7 * math.sin(u * 1 + i * 2.4)
        tongue(sh, x, base, w * (1 + 0.06 * math.cos(u + i)), h * k, lean, 7400 + i * 7 + frame)
    for i in range(3):   # 튀어 오르는 불티
        a = u + i * 2.1
        sx, sy = CX - 30 + i * 30 + 6 * math.sin(a), FOOT - 110 - 30 * ((frame + i) % FRAMES) / FRAMES - i * 14
        sh.wash(sx, sy, 3, 3, (255, 170, 80), alpha=230, layers=1, blur=1)
    save(sh.result(), f'burn_{frame}.png')


def main():
    bind()
    for i in range(FRAMES):
        burn(i)


if __name__ == '__main__':
    main()
