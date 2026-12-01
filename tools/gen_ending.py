"""엔딩 컷씬 이미지 (image/ending/*.png). 도입 컷씬(tools/gen_cutscene.py)과 같은 파스텔 수채 그림체.

- workshop.png: 남자의 화실 (전투 배경 w7 층을 전투 화면과 같은 자리로 겹친 한 장)
- daughter.png: 남자의 딸. 생김새를 그리지 않는 흐릿한 회색 그림자 (윤곽만, 얼굴 없음)
- daughter_warm.png: 같은 그림자에 색과 온기가 돌아온 모습 (여전히 흐릿하게, 생김새는 그리지 않는다)
- white_drop.png: 흰색 잉크 한 방울

실행:  python tools/gen_ending.py
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
from sketch import Sheet, bezier, ellipse_points, PLUM  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BATTLE = os.path.join(ROOT, 'image', 'battle')
OUT = os.path.join(ROOT, 'image', 'ending')
W, H = 1280, 720


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print('saved ending/' + name, img.size)


def workshop():
    """battle_mode.draw_background 와 같은 자리: far·mid 는 80px 위로, 땅 띠는 1280x270 으로 늘려 아래에."""
    def layer(name):
        return Image.open(os.path.join(BATTLE, f'w7_{name}.png')).convert('RGBA')
    out = layer('sky').resize((W, H))
    for name in ('far', 'mid'):
        out.alpha_composite(layer(name), (0, -80))
    ground = layer('ground').resize((W, 270))
    out.alpha_composite(ground, (0, H - 270))
    return out.convert('RGB')


# 딸 그림자 윤곽 (PIL 좌표, 170x260 도화지, 발바닥 y 250)
DW, DH = 170, 260


def daughter_mask():
    """단발머리 아이가 두 손을 모으고 선 실루엣. 흐리게 번질 것이라 큰 덩어리만."""
    m = Image.new('L', (DW * 2, DH * 2), 0)
    d = ImageDraw.Draw(m)
    s = 2
    cx = DW / 2

    def poly(pts):
        d.polygon([(x * s, y * s) for x, y in pts], fill=255)

    def oval(x, y, rx, ry):
        d.ellipse([(x - rx) * s, (y - ry) * s, (x + rx) * s, (y + ry) * s], fill=255)
    oval(cx, 62, 30, 32)                               # 머리
    poly([(cx - 36, 52), (cx + 36, 52), (cx + 40, 104), (cx - 40, 104)])   # 단발
    poly([(cx - 12, 92), (cx + 12, 92), (cx + 14, 108), (cx - 14, 108)])   # 목
    poly([(cx - 26, 106), (cx + 26, 106), (cx + 50, 200), (cx - 50, 200)])  # 원피스
    for x in (cx - 16, cx + 16):                       # 다리
        poly([(x - 8, 196), (x + 8, 196), (x + 7, 246), (x - 7, 246)])
        oval(x, 248, 11, 5)
    return m.resize((DW, DH), Image.LANCZOS)


def daughter(color, alpha, blur, fade_feet=True):
    """윤곽을 color 로 채워 blur 만큼 흐리게. fade_feet: 발끝이 바닥에 녹아드는 것처럼 아래로 옅어진다."""
    mask = daughter_mask().filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(mask, np.float32) / 255 * alpha
    if fade_feet:
        ys = np.linspace(0, 1, DH)[:, None]
        a *= np.clip((1.0 - ys) / 0.22, 0.25, 1.0) ** 0.6   # 아래 22% 에서 옅어진다
    out = np.zeros((DH, DW, 4), np.float32)
    out[..., :3] = color
    out[..., 3] = a
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')


def daughter_warm():
    """색이 돌아온 모습: 따뜻한 살구빛 그림자 + 가운데에서 번지는 빛. 생김새는 여전히 없다."""
    base = daughter((236, 196, 200), 235, 3.5, fade_feet=False)
    glow = daughter((255, 244, 224), 200, 10, fade_feet=False)
    out = Image.new('RGBA', (DW, DH), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(base)
    # 원피스와 머리에 옅은 색이 스민다 (수채 번짐 한두 번)
    sh = Sheet(DW, DH, seed=9102)
    sh.wash(DW / 2, 160, 40, 40, (176, 200, 240), alpha=120, layers=2, blur=6)
    sh.wash(DW / 2, 64, 30, 26, (196, 172, 150), alpha=110, layers=2, blur=6)
    tint = sh.result()
    m = daughter_mask().filter(ImageFilter.GaussianBlur(3))
    tint.putalpha(Image.fromarray((np.asarray(tint.getchannel('A'), np.float32) *
                                   np.asarray(m, np.float32) / 255).astype(np.uint8)))
    out.alpha_composite(tint)
    return out


def white_drop():
    """흰 잉크 한 방울: 아래가 둥글고 위가 뾰족한 물방울, 연보랏빛 펜 선."""
    w, h = 70, 92
    sh = Sheet(w, h, seed=9201)
    sh.line = PLUM
    cx, cy, r = w / 2, h - 32, 24
    pts = bezier((cx, 8), (cx + 6, 30), (cx + r, cy - 16), (cx + r, cy), 20) + \
        ellipse_points(cx, cy, r, r, 40, 0, 3.14159)[1:] + \
        bezier((cx - r, cy), (cx - r, cy - 16), (cx - 6, 30), (cx, 8), 20)[1:]
    sh.fill_poly(pts, (255, 255, 255), 255)
    sh.wash(cx - 7, cy - 6, 7, 9, (236, 240, 255), alpha=200, layers=2, blur=2)
    sh.stroke(pts + [pts[0]], 3.0)
    sh.wash(cx - 9, cy - 10, 4, 6, (255, 255, 255), alpha=255, layers=1, blur=1)   # 반짝임
    return sh.result()


def main():
    save(workshop(), 'workshop.png')
    save(daughter((92, 84, 104), 190, 6), 'daughter.png')
    save(daughter_warm(), 'daughter_warm.png')
    save(white_drop(), 'white_drop.png')


if __name__ == '__main__':
    main()
