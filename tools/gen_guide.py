"""원소 안내 화면 버튼 (image/guide/*.png). 다른 버튼과 같은 파스텔 손그림 쪽지 버튼.
- button_guide.png: 준비 화면에서 여는 버튼 '원소'
- tab_<elements|chart|status>.png, _on: 원소 / 상성표 / 상태 이상 칸 (고른 칸은 _on)

실행:  python tools/gen_guide.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gen_title_pastel as pastel  # noqa: E402
from sketch import PASTEL  # noqa: E402

OUT = os.path.join(pastel.ROOT, 'image', 'guide')
TABS = (('elements', '원소', 'lemon'), ('chart', '상성표', 'mint'), ('status', '상태 이상', 'pink'))


def save(img, name):
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name))
    print('saved guide/' + name, img.size)


def main():
    for hover in (False, True):
        save(pastel.button('원소', PASTEL['lemon'], 1700, hover, size=(150, 72), font_size=30),
             f'button_guide{"_hover" if hover else ""}.png')
    for i, (name, label, tint) in enumerate(TABS):
        for on in (False, True):
            save(pastel.button(label, PASTEL[tint], 1710 + i, on, size=(170, 70), font_size=26),
                 f'tab_{name}{"_on" if on else ""}.png')


if __name__ == '__main__':
    main()
