"""잉크 섞기 화면 이미지 (image/mix/*.png) 와 섞은 잉크병 (image/prepare/ink_<노랑·청록·자홍>.png).

다른 화면 이미지를 다시 만들지 않도록 이 화면에 새로 필요한 것만 만든다.
- prepare/ink_yellow·cyan·magenta.png: 잉크병 (gen_prepare.ink_icon 과 같은 그림)
- mix/recipe.png, recipe_on.png: 섞을 잉크 고르는 쪽지 (고르면 노랗게)
- mix/bowl.png: 잉크를 젓는 그릇 (안쪽은 비어 있어 아래에 그린 물감이 보인다)
- mix/liquid.png: 그릇 안 물감 (흰색, 그릴 때 색을 곱한다), mix/dot.png: 소용돌이 물감 점 (흰색, 가장자리가 부드러운 동그라미)
- mix/ring.png: 저을 자리를 알려 주는 점선 원
- mix/button_*.png: 섞기, 양 고르기 버튼

실행:  python tools/gen_mix.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gen_draw  # noqa: E402
import gen_prepare  # noqa: E402
import gen_title_pastel as pastel  # noqa: E402
from sketch import Sheet, ellipse_points, PASTEL, PLUM  # noqa: E402

OUT = os.path.join(pastel.ROOT, 'image', 'mix')
INK_ICONS = {'yellow': (240, 200, 84), 'cyan': (96, 196, 206), 'magenta': (210, 110, 186)}
BOWL_RX, BOWL_RY = 150, 46        # 그릇 입구 (mix_mode.BOWL_RX·RY 와 맞춘다)
BOWL_W, BOWL_H = 360, 250
BOWL_TOP = 70                     # 그릇 이미지 안 입구 가운데 y (PIL)


def save(img, name, folder=OUT):
    os.makedirs(folder, exist_ok=True)
    img.save(os.path.join(folder, name))
    print('saved', os.path.relpath(os.path.join(folder, name), pastel.ROOT), img.size)


def recipe(on):
    tints = ((60, 40, 80, 50, PASTEL['lemon'] if on else PASTEL['lavender'], 150 if on else 60),
             (280, 100, 90, 50, PASTEL['peach'] if on else PASTEL['sky'], 110 if on else 50))
    return gen_draw.note(330, 132, 1400 + on, tints, fill=(255, 248, 226) if on else (255, 251, 246),
                         line=4.2 if on else 3.4)


def bowl():
    """위에서 비스듬히 본 그릇: 입구 타원 테두리 + 아래로 둥근 몸통. 입구 안쪽은 투명."""
    sh = Sheet(BOWL_W, BOWL_H, seed=1410)
    sh.line = PLUM
    cx, cy = BOWL_W / 2, BOWL_TOP
    rim = ellipse_points(cx, cy, BOWL_RX + 14, BOWL_RY + 8, n=64)
    # 몸통: 입구 아래 반원 → 바닥
    belly = ellipse_points(cx, cy, BOWL_RX + 14, BOWL_RY + 8, n=32, start=0, sweep=3.14159)[::-1]
    body = [(cx + BOWL_RX + 14, cy)] + [(cx + (BOWL_RX + 14) * 0.98, cy + 60), (cx + 96, cy + 140),
                                        (cx, cy + 158), (cx - 96, cy + 140), (cx - (BOWL_RX + 14) * 0.98, cy + 60),
                                        (cx - BOWL_RX - 14, cy)] + belly
    sh.fill_poly(body, (250, 244, 236))
    sh.wash(cx + 40, cy + 90, 70, 40, PASTEL['sky'], alpha=90, layers=2, blur=6)
    sh.wash(cx - 60, cy + 70, 50, 30, PASTEL['lavender'], alpha=80, layers=2, blur=6)
    sh.wash(cx - 80, cy + 50, 14, 30, (255, 255, 255), alpha=170, layers=2, blur=2)   # 반짝
    # 받침
    foot = ellipse_points(cx, cy + 156, 62, 12, n=32)
    sh.fill_poly(foot, (238, 228, 222))
    sh.stroke(foot, 3.0, amp=0.4)
    sh.stroke([(cx + BOWL_RX + 14, cy), (cx + (BOWL_RX + 14) * 0.98, cy + 60), (cx + 96, cy + 140), (cx, cy + 158),
               (cx - 96, cy + 140), (cx - (BOWL_RX + 14) * 0.98, cy + 60), (cx - BOWL_RX - 14, cy)], 4.0, amp=0.6)
    # 입구 테 (두께 있는 고리)
    sh.stroke(rim, 4.0, amp=0.5)
    sh.stroke(ellipse_points(cx, cy, BOWL_RX + 2, BOWL_RY, n=64), 2.6, amp=0.4)
    return sh.result()


def liquid():
    sh = Sheet(2 * BOWL_RX + 8, 2 * BOWL_RY + 8, seed=1420)
    sh.fill_poly(ellipse_points(BOWL_RX + 4, BOWL_RY + 4, BOWL_RX + 1, BOWL_RY + 1, n=64), (255, 255, 255))
    return sh.result()


def dot():
    """부드러운 흰 동그라미: 가운데는 진하고 가장자리로 갈수록 스르르 옅어진다."""
    import numpy as np
    from PIL import Image
    n = 48
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx + 0.5 - n / 2, yy + 0.5 - n / 2) / (n / 2)
    k = np.clip((1 - d) / 0.45, 0, 1)
    a = (k * k * (3 - 2 * k) * 255).astype(np.uint8)
    rgba = np.dstack([np.full((n, n), 255, np.uint8)] * 3 + [a])
    return Image.fromarray(rgba, 'RGBA')


def ring():
    """저을 자리: 그릇 입구 위 점선 원."""
    w, h = 2 * BOWL_RX + 40, 2 * BOWL_RY + 40
    sh = Sheet(w, h, seed=1440)
    pts = ellipse_points(w / 2, h / 2, BOWL_RX - 30, BOWL_RY - 10, n=96)
    for i in range(0, len(pts) - 4, 8):
        sh.stroke(pts[i:i + 5], 2.4, color=(255, 255, 255), alpha=200, amp=0.2, taper=False)
    return sh.result()


BUTTONS = (  # 파일 이름, 글씨, 색, 크기, 글씨 크기
    ('mix', '섞기', 'mint', (190, 80), 30),
    ('minus10', '-10', 'sky', (96, 70), 24),
    ('minus1', '-1', 'sky', (86, 70), 24),
    ('plus1', '+1', 'pink', (86, 70), 24),
    ('plus10', '+10', 'pink', (96, 70), 24),
    ('max', '최대', 'lemon', (110, 70), 24),
)


def main():
    for name, col in INK_ICONS.items():
        save(gen_prepare.ink_icon(col), f'ink_{name}.png', gen_prepare.OUT)
    save(recipe(False), 'recipe.png')
    save(recipe(True), 'recipe_on.png')
    save(bowl(), 'bowl.png')
    save(liquid(), 'liquid.png')
    save(dot(), 'dot.png')
    save(ring(), 'ring.png')
    for i, (name, label, tint, size, fs) in enumerate(BUTTONS):
        for hover in (False, True):
            save(pastel.button(label, PASTEL[tint], 1450 + i, hover, size=size, font_size=fs),
                 f'button_{name}{"_hover" if hover else ""}.png')


if __name__ == '__main__':
    main()
