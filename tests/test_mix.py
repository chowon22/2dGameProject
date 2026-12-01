"""잉크 섞기 그릇 속 물감 (mix_liquid). pico2d 창 없이 numpy 그림만 본다."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import mix_liquid  # noqa: E402

RED, GREEN, YELLOW = (222, 84, 96), (70, 170, 108), (234, 186, 58)


def liquid_pixels(img):
    """벽 색이 아닌(물감) 픽셀 수: 초록이 벽보다 확 낮거나 빨강이 확 낮은 곳."""
    rgb = img[..., :3].astype(int)
    return int(((rgb[..., 1] < 200) | (rgb[..., 0] < 200)).sum())


class MixLiquidTest(unittest.TestCase):
    def render(self, k=0.0, twist=0.0, level=0.6):
        return mix_liquid.render(75, 23, RED, GREEN, YELLOW, k, twist, level)

    def test_size_and_outside_is_clear(self):
        img = self.render()
        self.assertEqual(img.shape, (50, 154, 4))
        self.assertEqual(img[0, 0, 3], 0)        # 입구 밖(구석)은 투명
        self.assertEqual(img[25, 77, 3], 255)    # 가운데는 꽉 찬다

    def test_empty_bowl_has_no_paint(self):
        self.assertEqual(liquid_pixels(mix_liquid.render(75, 23, RED, GREEN, YELLOW, 0, 0, None)), 0)

    def test_more_ink_fills_higher(self):
        sizes = [liquid_pixels(self.render(level=mix_liquid.level_of(n))) for n in (5, 40, 150)]
        self.assertTrue(0 < sizes[0] < sizes[1] < sizes[2], sizes)
        self.assertIsNone(mix_liquid.level_of(0))
        self.assertEqual(mix_liquid.level_of(10 ** 6), 1.0)

    def test_two_inks_side_by_side_then_mixed(self):
        img = self.render(level=1.0)
        row = img[30, 20:134, :3].astype(int)
        left, right = row[:20].mean(0), row[-20:].mean(0)
        self.assertGreater(abs(left[0] - right[0]), 60)                  # 처음엔 한쪽 빨강, 한쪽 초록
        done = self.render(k=1.0, twist=40.0, level=1.0)[30, 20:134, :3].astype(int)
        self.assertLess(np.abs(done - np.array(YELLOW)).mean(), 40)      # 다 섞이면 노랑

    def test_three_inks_for_white(self):
        """하양: 세 잉크가 나란히 셋 다 보이고, 다 섞이면 하양이 된다."""
        blue, white = (72, 124, 214), (244, 228, 172)
        img = mix_liquid.render(75, 23, RED, GREEN, white, 0.0, 0.0, 1.0, c=blue)[..., :3].reshape(-1, 3).astype(int)
        for col in (RED, GREEN, blue):
            self.assertLess(np.abs(img - np.array(col)).sum(1).min(), 60)      # 세 색이 다 보인다
        done = mix_liquid.render(75, 23, RED, GREEN, white, 1.0, 40.0, 1.0, c=blue)[30, 20:134, :3].astype(int)
        self.assertLess(np.abs(done - np.array(white)).mean(), 40)

    def test_stirring_changes_pattern(self):
        self.assertFalse(np.array_equal(self.render(twist=0.0), self.render(twist=6.0)))


if __name__ == '__main__':
    unittest.main()
