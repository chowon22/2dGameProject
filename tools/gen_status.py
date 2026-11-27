"""전투 상태 이상 그림 (image/status/*.png). 글씨 대신 유닛 몸에 겹쳐 그린다 (battle_mode.draw_status).
유닛 그림(가는 펜 선 + 흰 몸)에 맞춰 가는 손그림 선과 옅은 수채 번짐으로. 얼굴은 가리지 않는다 (몸 아래쪽만).

도화지 W x H 는 유닛 한 명 크기를 뜻한다: 아래 가운데가 발, 위가 머리. 전투 화면은 유닛 크기에 맞춰 늘려 그린다.
- bind_back.png / bind_front.png: 묶임. 땅에서 올라온 덩굴 두 줄기가 다리·허리를 엇갈려 감았다
  (뒤로 돌아가는 곳은 유닛 뒤에, 앞으로 오는 곳은 유닛 앞에)
- burn_0..3.png: 화상. 발밑에서 날름거리는 가는 불꽃, 몸 아래쪽을 데우는 주황 번짐, 올라가는 불티와 연기
  (돌려 가며 그려 일렁인다)

실행:  python tools/gen_status.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gen_cutscene as cut  # noqa: E402
from sketch import Sheet, bezier  # noqa: E402

OUT = os.path.join(cut.ROOT, 'image', 'status')
W, H = 160, 200
CX, FOOT = W / 2, H - 8
LINE = (52, 46, 58)            # 유닛 펜 선과 비슷한 먹색
VINE = (104, 170, 92)
VINE_DARK = (74, 128, 70)
LEAF = (140, 204, 116)
FLAME_OUT = (232, 104, 72)
FLAME_IN = (252, 196, 104)
FRAMES = 4


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print('saved status/' + name, img.size)


# ---------------------------------------------------------------- 묶임
def strand(phase, turns, top, rx, seed):
    """발밑에서 올라가며 몸을 감는 덩굴 한 줄기 가운데 선: [(x, y, 앞인지)]. 반지름·높이가 조금씩 들쭉날쭉."""
    rng = random.Random(seed)
    wob = [rng.uniform(-1, 1) for _ in range(6)]
    pts = []
    n = 120
    for i in range(n + 1):
        u = i / n
        a = phase + u * turns * 2 * math.pi
        r = rx * (0.92 + 0.08 * wob[int(u * 5)]) * (1 - 0.18 * math.sin(u * math.pi))   # 허리께가 조인다
        y = FOOT - 4 - (FOOT - top) * u + 7 * math.sin(a)
        pts.append((CX + r * math.cos(a), y, math.sin(a) > 0))
    return pts


def runs(pts, front):
    out, cur = [], []
    for x, y, f in pts:
        if f == front:
            cur.append((x, y))
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [r for r in out if len(r) > 3]


def vine_line(sh, run, back=False):
    """가는 덩굴: 먹선 테두리 + 초록 속 (뒤로 돌아가는 곳은 어둡고 가늘게)."""
    w = 4.2 if back else 5.2
    sh.stroke(run, w + 2.2, LINE, 150 if back else 220, amp=0.6)
    sh.stroke(run, w, VINE_DARK if back else VINE, 255, amp=0.5)


def leaf(sh, x, y, side, size, seed):
    tip = (x + side * size, y - size * 0.7)
    pts = bezier((x, y), (x + side * size * 0.3, y - size * 0.7), (tip[0] - side * size * 0.4, tip[1] - 2), tip, 8) + \
        bezier(tip, (tip[0] + side * 1, tip[1] + size * 0.6), (x + side * size * 0.7, y + 2), (x, y), 8)[1:]
    cut.filled(sh, pts, LEAF, 240, (214, 240, 190), seed, width=2.2)


def bind():
    strands = [strand(0.4, 1.6, FOOT - 96, W * 0.30, 11), strand(3.4, 1.4, FOOT - 84, W * 0.27, 12)]
    back = Sheet(W, H, seed=7101)
    front = Sheet(W, H, seed=7102)
    for k, pts in enumerate(strands):
        for r in runs(pts, False):
            vine_line(back, r, back=True)
        for i, r in enumerate(runs(pts, True)):
            vine_line(front, r)
            if len(r) > 12:   # 앞 구간에 작은 잎 하나, 가시 하나
                x, y = r[len(r) // 3]
                leaf(front, x, y, -1 if (i + k) % 2 else 1, 13, 7200 + k * 10 + i)
                x, y = r[2 * len(r) // 3]
                front.stroke([(x, y + 2), (x + 2, y + 6)], 2.2, LINE, 220, amp=0.1)
        # 끝: 위로 말린 덩굴손
        x, y = pts[-1][:2]
        curl = [(x + math.cos(a) * (7 - a * 0.9), y - 6 + math.sin(a) * (7 - a * 0.9)) for a in [i * 0.35 for i in range(18)]]
        (front if pts[-1][2] else back).stroke([(x, y)] + curl, 2.4, VINE_DARK, 230, amp=0.3)
    for dx in (-22, 4, 24):   # 발밑: 땅에서 솟은 뿌리
        front.stroke(bezier((CX + dx - 6, FOOT + 4), (CX + dx - 2, FOOT - 2), (CX + dx + 2, FOOT - 4), (CX + dx + 4, FOOT - 10), 10),
                     2.6, VINE_DARK, 230, amp=0.4)
    save(back.result(), 'bind_back.png')
    save(front.result(), 'bind_front.png')


# ---------------------------------------------------------------- 화상
def tongue(sh, cx, base, w, h, lean, seed):
    """가는 불꽃 하나: 밑동이 둥글고 끝이 휘어 뾰족하다. 옅은 주황 번짐 + 가는 먹선, 노란 속."""
    top = (cx + lean, base - h)
    outer = bezier((cx - w / 2, base - 2), (cx - w * 0.75, base - h * 0.35), (top[0] - w * 0.3, top[1] + h * 0.45), top, 16) + \
        bezier(top, (top[0] + w * 0.15, top[1] + h * 0.5), (cx + w * 0.75, base - h * 0.3), (cx + w / 2, base - 2), 16)[1:] + \
        bezier((cx + w / 2, base - 2), (cx + w * 0.3, base + 3), (cx - w * 0.3, base + 3), (cx - w / 2, base - 2), 8)[1:]
    cut.filled(sh, outer, FLAME_OUT, 200, FLAME_IN, seed, width=0)
    sh.stroke(outer[:31], 2.4, LINE, 200, amp=0.3)   # 펜 선은 옆·끝만 (밑동은 번진 채로)
    iw, ih = w * 0.45, h * 0.5
    itop = (cx + lean * 0.6, base - ih)
    inner = bezier((cx - iw / 2, base - 3), (cx - iw * 0.7, base - ih * 0.4), (itop[0] - iw * 0.2, itop[1] + ih * 0.4), itop, 12) + \
        bezier(itop, (itop[0] + iw * 0.2, itop[1] + ih * 0.4), (cx + iw * 0.7, base - ih * 0.4), (cx + iw / 2, base - 3), 12)[1:]
    cut.filled(sh, inner, FLAME_IN, 230, (255, 240, 200), seed + 1, width=0)


# 발밑 불꽃 자리: (x, 너비, 키) — 몸 아래쪽만 (얼굴은 가리지 않는다)
TONGUES = [(CX - 30, 16, 40), (CX - 12, 20, 58), (CX + 8, 18, 50), (CX + 27, 15, 36)]


def burn(frame):
    sh = Sheet(W, H, seed=7300 + frame)
    u = frame / FRAMES * 2 * math.pi
    sh.wash(CX, FOOT - 30, 46, 34, (255, 160, 96), alpha=70, layers=3, blur=6)   # 몸 아래쪽이 달아오른다
    for i, (x, w, h) in enumerate(TONGUES):
        k = 1 + 0.22 * math.sin(u + i * 1.7)
        lean = 6 * math.sin(u + i * 2.3)
        tongue(sh, x + 2 * math.sin(u + i), FOOT + 2, w, h * k, lean, 7400 + i * 7 + frame)
    for i in range(4):   # 올라가는 불티 (프레임마다 위로)
        rise = ((frame + i * 1.5) % FRAMES) / FRAMES
        sx = CX - 26 + i * 17 + 5 * math.sin(u + i * 2)
        sy = FOOT - 58 - rise * 56
        r = 2.4 * (1 - rise * 0.5)
        sh.wash(sx, sy, r, r, (255, 150, 70), alpha=int(240 * (1 - rise * 0.6)), layers=1, blur=0.6)
    for i in range(2):   # 엷은 연기 한 가닥
        sy = FOOT - 96 - i * 16
        sx = CX + 14 + 6 * math.sin(u + i * 1.4)
        sh.stroke([(sx + 5 * math.sin(a * 0.9 + u), sy - a * 1.6) for a in range(10)], 2.2, (150, 140, 160), 90 - i * 30,
                  amp=0.3)
    save(sh.result(), f'burn_{frame}.png')


def main():
    bind()
    for i in range(FRAMES):
        burn(i)


if __name__ == '__main__':
    main()
