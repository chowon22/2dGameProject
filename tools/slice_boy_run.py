"""준비 화면 주인공 달리기 스프라이트: 그려 받은 시트(tools/src/boy_run_sheet.png)를 프레임으로 자른다.

- 시트는 투명 배경, 2줄 x 4칸 = 8프레임 (왼쪽 위부터 오른쪽으로, 윗줄 다음 아랫줄이 달리기 한 바퀴)
- 칸마다 같은 상자로 잘라 원래 그림의 위치(몸 들썩임)를 그대로 살린다.
  줄마다 가장 낮은 발바닥을 땅(기준선)으로 맞춘다
- 화면 크기로 줄여(SCALE) 저장한다. prepare_mode 는 1:1 로 그린다

실행: python tools/slice_boy_run.py  →  image/prepare/boy_run_0..7.png
(크기가 바뀌면 출력되는 FEET 로 prepare_mode.BOY_FEET 를 맞출 것)
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, 'src', 'boy_run_sheet.png')
OUT = os.path.join(HERE, '..', 'image', 'prepare')
COLS, ROWS = 4, 2
SCALE = 0.42
FRAMES = COLS * ROWS


def cells(img):
    w, h = img.size
    for r in range(ROWS):
        for c in range(COLS):
            yield (round(c * w / COLS), round(r * h / ROWS), round((c + 1) * w / COLS), round((r + 1) * h / ROWS))


def main():
    sheet = Image.open(SHEET).convert('RGBA')
    solid = np.asarray(sheet)[..., 3] > 20
    boxes = []
    for x0, y0, x1, y1 in cells(sheet):
        m = solid[y0:y1, x0:x1]
        ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
        boxes.append((x0, y0, xs[0], xs[-1], ys[0], ys[-1]))
    # 줄마다 기준선 = 그 줄에서 가장 낮은 발바닥
    base = {}
    for i, (x0, y0, l, r, t, b) in enumerate(boxes):
        row = i // COLS
        base[row] = max(base.get(row, 0), b)
    left = min(l for _, _, l, _, _, _ in boxes) - 4
    right = max(r for _, _, _, r, _, _ in boxes) + 4
    up = max(base[i // COLS] - t for i, (_, _, _, _, t, _) in enumerate(boxes)) + 4
    down = 3
    size = (round((right - left) * SCALE), round((up + down) * SCALE))
    for i, (x0, y0, *_rest) in enumerate(boxes):
        b = y0 + base[i // COLS]
        frame = sheet.crop((x0 + left, b - up, x0 + right, b + down)).resize(size, Image.LANCZOS)
        frame.save(os.path.join(OUT, f'boy_run_{i}.png'))
    feet = round(up * SCALE)
    print(f'saved boy_run_0..{FRAMES - 1}.png  {size[0]}x{size[1]}  BOY_FEET = {feet} - {size[1] // 2}')


if __name__ == '__main__':
    main()
