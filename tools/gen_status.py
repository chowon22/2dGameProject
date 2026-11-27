"""전투 상태 이상 그림 (image/status/*.png). 글씨 대신 유닛 몸에 겹쳐 그린다 (battle_mode.draw_status).
에피 0 보스(tools/gen_boss.py)와 같은 그림체: 보랏빛 펜 선, 수채 번짐. 덩굴은 보스 덩굴 팔, 불꽃은 보스 불꽃 팔과 같은 모양.

도화지 W x H 는 유닛 한 명 크기를 뜻한다: 아래 가운데가 발, 위가 머리. 전투 화면은 유닛 크기에 맞춰 늘려 그린다.
- bind_back.png / bind_front.png: 묶임. 땅에서 올라온 굵은 덩굴이 허리를 한 바퀴 감았다. 큰 잎이 달리고 끝이 말렸다
  (뒤로 돌아가는 반쪽은 유닛 뒤에, 앞으로 오는 반쪽은 유닛 앞에)
- burn_0..3.png: 화상. 발밑에서 몸을 휘감고 올라오는 큰 불꽃 셋 (돌려 가며 그려 일렁인다)

실행:  python tools/gen_status.py
"""
import math
import os
import sys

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


def main():
    bind()
    for i in range(FRAMES):
        burn(i)


if __name__ == '__main__':
    main()
