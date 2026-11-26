"""게임 중 설정 버튼 (image/common/button_settings.png, _hover). 준비 화면 '타이틀로' 버튼과 같은 파스텔 손그림 버튼.
준비 화면과 전투 화면이 같이 쓴다.

실행:  python tools/gen_settings_button.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import gen_title_pastel as pastel  # noqa: E402
from sketch import PASTEL  # noqa: E402

OUT = os.path.join(pastel.ROOT, 'image', 'common')


def main():
    for hover in (False, True):
        img = pastel.button('설정', PASTEL['sky'], 731, hover, size=(150, 72), font_size=30)
        name = f'button_settings{"_hover" if hover else ""}.png'
        img.save(os.path.join(OUT, name))
        print('saved common/' + name, img.size)


if __name__ == '__main__':
    main()
