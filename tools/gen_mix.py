"""잉크 섞기 화면 이미지 (image/mix/*.png) 와 섞은 잉크병 (image/prepare/ink_<노랑·청록·자홍>.png).

다른 화면 이미지를 다시 만들지 않도록 이 화면에 새로 필요한 것만 만든다.
- prepare/ink_yellow·cyan·magenta·white.png: 잉크병 (gen_prepare.ink_icon 과 같은 그림)
- mix/recipe.png, recipe_on.png: 섞을 잉크 고르는 쪽지 (고르면 노랗게)
- mix/bowl.png: 잉크를 젓는 그릇 (안쪽은 비어 있어 아래에 그린 물감이 보인다)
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
INK_ICONS = {'yellow': (240, 200, 84), 'cyan': (96, 196, 206), 'magenta': (210, 110, 186),
             'white': (252, 246, 228)}   # 하양: 거의 흰 잉크 (white_icon 이 금빛 테·반짝이를 더한다)
BOWL_RX, BOWL_RY = 150, 80        # 그릇 입구 (mix_mode.BOWL_RX·RY 와 맞춘다). 위에서 내려다봐 입구가 둥글다
BOWL_BELLY = 44                   # 입구 앞 테 아래로 보이는 몸통 높이 (위에서 보니 짧다)
BOWL_W = 360
BOWL_TOP = BOWL_RY + 8 + 10       # 그릇 이미지 안 입구 가운데 y (PIL)
BOWL_H = BOWL_TOP + BOWL_RY + 8 + BOWL_BELLY + 14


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
    """위에서 내려다본 그릇: 둥근 입구 테두리 + 앞쪽 아래로 살짝 보이는 둥근 몸통. 입구 안쪽은 투명."""
    import math
    sh = Sheet(BOWL_W, BOWL_H, seed=1410)
    sh.line = PLUM
    cx, cy = BOWL_W / 2, BOWL_TOP
    ox, oy = BOWL_RX + 14, BOWL_RY + 8          # 테 바깥
    rim = ellipse_points(cx, cy, ox, oy, n=72)
    # 몸통 윤곽: 테 양 끝에서 아래로 불룩하게 (가운데로 갈수록 더 내려가고 조금 좁아진다)
    out = [(cx + ox * math.cos(a) * (1 - 0.12 * math.sin(a)), cy + oy * math.sin(a) + BOWL_BELLY * math.sin(a) ** 0.9)
           for a in (math.pi * i / 40 for i in range(41))]
    lower_rim = ellipse_points(cx, cy, ox, oy, n=40, start=0, sweep=math.pi)
    body = out + lower_rim[::-1]
    # 몸통 색: 테 바로 아래는 밝고 아래 곡선 쪽으로 갈수록 살짝 그늘 (얼룩 없이 매끈한 도자기)
    import numpy as np
    from PIL import Image
    ss = sh.ss
    yy = np.arange(BOWL_H * ss, dtype=np.float32)[:, None] / ss
    k = np.clip((yy - (cy + oy * 0.3)) / (oy * 0.7 + BOWL_BELLY), 0, 1) ** 1.4
    top, low = np.array((252, 249, 244), np.float32), np.array((228, 222, 232), np.float32)
    grad = top + (low - top) * k[..., None]
    rgb = np.broadcast_to(grad, (BOWL_H * ss, BOWL_W * ss, 3)).astype(np.uint8)
    shade = Sheet(BOWL_W, BOWL_H)
    shade.img = Image.fromarray(np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)]), 'RGBA')
    sh.masked(shade, pastel.poly_mask((BOWL_W, BOWL_H), body))
    sh.wash(cx - 92, cy + oy + 14, 26, 6, (255, 255, 255), alpha=150, layers=2, blur=3)   # 왼쪽 반짝
    sh.stroke(out, 4.0, amp=0.6)
    # 입구 테 (두께 있는 고리)
    sh.stroke(rim, 4.0, amp=0.5)
    sh.stroke(ellipse_points(cx, cy, BOWL_RX + 2, BOWL_RY, n=72), 2.6, amp=0.4)
    return sh.result()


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


def white_icon():
    """하양 잉크병: 흰 병 속 흰 잉크라 잉크 면을 금빛 선으로 긋고, 잉크 위에 금빛 반짝이 둘."""
    import gen_title_bg as bg
    img = gen_prepare.ink_icon(INK_ICONS['white']).convert('RGBA')
    sh = Sheet(56, 64, seed=1399)
    gold = (232, 186, 70)
    sh.stroke([(13, 30), (22, 31.5), (34, 29), (43, 30)], 2.2, color=gold, amp=0.2)   # 잉크 면
    bg.sparkle_stroke(sh, 31, 44, 6, gold, 240, 2.0)
    bg.sparkle_stroke(sh, 38, 37, 3.5, gold, 220, 1.6)
    img.alpha_composite(sh.result().convert('RGBA'))
    return img


def main(only=None):
    for name, col in INK_ICONS.items():
        save(white_icon() if name == 'white' else gen_prepare.ink_icon(col), f'ink_{name}.png', gen_prepare.OUT)
    if only == 'ink':   # 잉크병만
        return
    save(recipe(False), 'recipe.png')
    save(recipe(True), 'recipe_on.png')
    save(bowl(), 'bowl.png')
    save(ring(), 'ring.png')
    for i, (name, label, tint, size, fs) in enumerate(BUTTONS):
        for hover in (False, True):
            save(pastel.button(label, PASTEL[tint], 1450 + i, hover, size=size, font_size=fs),
                 f'button_{name}{"_hover" if hover else ""}.png')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)   # 'ink' 를 주면 잉크병만
