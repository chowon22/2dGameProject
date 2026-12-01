"""save_data 테스트.  실행: python -m unittest discover tests"""
import json
import os
import pickle
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import save_data  # noqa: E402


class SaveDataTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        save_data.current = None

    def tearDown(self):
        self.tmp.cleanup()
        save_data.current = None

    def test_empty_slot(self):
        self.assertFalse(save_data.exists(1, self.dir))
        self.assertIsNone(save_data.load(1, self.dir))
        self.assertIsNone(save_data.summary(1, self.dir))

    def test_new_game_writes_and_selects(self):
        data = save_data.new_game(2, self.dir, now=100.0)
        self.assertTrue(save_data.exists(2, self.dir))
        self.assertIs(save_data.current, data)
        self.assertEqual(data['ink']['black'], save_data.START_INK)
        self.assertEqual(save_data.load(2, self.dir)['created_at'], 100.0)

    def test_play_time_accumulates(self):
        save_data.new_game(1, self.dir, now=0.0)
        save_data.save_current(self.dir, now=90.0)
        save_data.save_current(self.dir, now=150.0)
        loaded = save_data.load(1, self.dir)
        self.assertAlmostEqual(loaded['play_time'], 150.0)
        self.assertEqual(loaded['saved_at'], 150.0)

    def test_continue_game(self):
        save_data.new_game(3, self.dir, now=0.0)
        save_data.current['stage'] = 2
        save_data.save_current(self.dir, now=10.0)
        save_data.current = None
        data = save_data.continue_game(3, self.dir, now=20.0)
        self.assertEqual(data['stage'], 2)
        save_data.save_current(self.dir, now=50.0)
        self.assertAlmostEqual(save_data.load(3, self.dir)['play_time'], 40.0)

    def test_continue_missing_raises(self):
        with self.assertRaises(FileNotFoundError):
            save_data.continue_game(1, self.dir)

    def test_delete(self):
        save_data.new_game(1, self.dir)
        save_data.delete(1, self.dir)
        self.assertFalse(save_data.exists(1, self.dir))
        self.assertIsNone(save_data.current)
        save_data.delete(1, self.dir)  # 없는 걸 지워도 괜찮다

    def test_broken_file_is_empty(self):
        with open(os.path.join(self.dir, 'slot_1.json'), 'w', encoding='utf-8') as f:
            f.write('{not json')
        self.assertIsNone(save_data.load(1, self.dir))

    def test_missing_keys_filled(self):
        with open(os.path.join(self.dir, 'slot_1.json'), 'w', encoding='utf-8') as f:
            json.dump({'stage': 4, 'unknown': 1}, f)
        data = save_data.load(1, self.dir)
        self.assertEqual(data['stage'], 4)
        self.assertIn('ink', data)
        self.assertNotIn('unknown', data)

    def test_old_save_gets_mixed_inks(self):
        with open(os.path.join(self.dir, 'slot_1.json'), 'w', encoding='utf-8') as f:
            json.dump({'ink': {'black': 5, 'red': 3, 'green': 0, 'blue': 1}}, f)
        ink = save_data.load(1, self.dir)['ink']
        self.assertEqual(ink['red'], 3)
        self.assertEqual((ink['yellow'], ink['cyan'], ink['magenta'], ink['white']), (0, 0, 0, 0))

    def test_mix_ink(self):
        data = save_data.blank(1)
        data['ink'].update(red=10, green=4)
        self.assertEqual(save_data.max_mix(data, 'yellow'), 4)
        self.assertFalse(save_data.mix_ink(data, 'yellow', 5))      # 초록이 모자라다
        self.assertTrue(save_data.mix_ink(data, 'yellow', 3))       # 1 + 1 -> 1
        self.assertEqual((data['ink']['red'], data['ink']['green'], data['ink']['yellow']), (7, 1, 3))
        self.assertEqual(save_data.max_mix(data, 'magenta'), 0)     # 파랑이 없다
        self.assertFalse(save_data.mix_ink(data, 'magenta', 0))
        self.assertTrue(save_data.mix_ink(data, 'yellow', 1, made=2))   # 미니게임을 잘하면 더 많이
        self.assertEqual((data['ink']['red'], data['ink']['green'], data['ink']['yellow']), (6, 0, 5))

    def test_mix_white(self):
        """하양 = 빨강 + 초록 + 파랑, 절반만 나오고 에피 5 가 열려야 섞인다."""
        data = save_data.blank(1)
        data['ink'].update(red=10, green=10, blue=6)
        self.assertFalse(save_data.mix_open(data, 'white'))
        self.assertEqual(save_data.max_mix(data, 'white'), 0)
        self.assertFalse(save_data.mix_ink(data, 'white', 2))
        self.assertTrue(save_data.mix_open(data, 'yellow'))
        data['cleared'].append('4-7')                               # 에피 4 를 깨면 에피 5 가 열린다
        self.assertTrue(save_data.mix_open(data, 'white'))
        self.assertEqual(save_data.max_mix(data, 'white'), 6)       # 파랑이 가장 적다
        self.assertTrue(save_data.mix_ink(data, 'white', 4))        # 1 + 1 + 1 -> 0.5
        self.assertEqual([data['ink'][c] for c in ('red', 'green', 'blue', 'white')], [6, 6, 2, 2])
        self.assertEqual(save_data.mix_yield('white', 1), 1)        # 섞었으면 적어도 1
        self.assertEqual(save_data.mix_yield('white', 10, 1.3), 6)  # 등급 배율도 곱한다
        self.assertEqual(save_data.mix_yield('yellow', 10), 10)
        locked = save_data.blank(2)
        locked['unlock_all'] = True
        self.assertTrue(save_data.mix_open(locked, 'white'))

    def test_intro_seen(self):
        """새 게임은 도입 이야기를 아직 안 봤고, 본 것으로 적으면 다시 불러와도 남는다."""
        data = save_data.new_game(1, self.dir, now=0.0)
        self.assertFalse(data['intro_seen'])
        data['intro_seen'] = True
        save_data.save_current(self.dir, now=1.0)
        self.assertTrue(save_data.load(1, self.dir)['intro_seen'])

    def test_old_save_has_not_seen_intro(self):
        """intro_seen 이 없던 예전 세이브는 아직 안 본 것으로 (이어하면 한 번 보여 준다)."""
        with open(os.path.join(self.dir, 'slot_2.json'), 'w', encoding='utf-8') as f:
            json.dump({'stage': 0}, f)
        self.assertFalse(save_data.load(2, self.dir)['intro_seen'])

    def test_saves_with_pickle(self):
        data = save_data.new_game(1, self.dir, now=0.0)
        data['ink']['red'] = 7
        save_data.save_current(self.dir, now=1.0)
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'slot_1.pkl')))
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'slot_1.json')))
        with open(os.path.join(self.dir, 'slot_1.pkl'), 'rb') as f:
            self.assertEqual(pickle.load(f)['ink']['red'], 7)
        self.assertEqual(save_data.load(1, self.dir)['ink']['red'], 7)

    def test_old_json_moves_to_pickle(self):
        """예전 JSON 세이브: 그대로 불러오고, 저장하면 .pkl 로 옮기고 .json 은 지운다."""
        with open(os.path.join(self.dir, 'slot_3.json'), 'w', encoding='utf-8') as f:
            json.dump({'stage': 2, 'unlock_all': True, 'cleared': ['0-1']}, f)
        self.assertTrue(save_data.exists(3, self.dir))
        data = save_data.continue_game(3, self.dir, now=0.0)
        self.assertEqual((data['stage'], data['unlock_all'], data['cleared']), (2, True, ['0-1']))
        save_data.save_current(self.dir, now=1.0)
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'slot_3.json')))
        again = save_data.load(3, self.dir)
        self.assertEqual((again['stage'], again['unlock_all'], again['cleared']), (2, True, ['0-1']))

    def test_broken_pickle_is_empty(self):
        with open(os.path.join(self.dir, 'slot_2.pkl'), 'wb') as f:
            f.write(bytes([128, 5]) + b'not a pickle')
        self.assertIsNone(save_data.load(2, self.dir))
        save_data.delete(2, self.dir)
        self.assertFalse(save_data.exists(2, self.dir))

    def test_bad_slot(self):
        with self.assertRaises(ValueError):
            save_data.load(0, self.dir)
        with self.assertRaises(ValueError):
            save_data.load(save_data.SLOTS + 1, self.dir)

    def test_save_without_current(self):
        self.assertFalse(save_data.save_current(self.dir))

    def test_format(self):
        self.assertEqual(save_data.format_play_time(59), '0분')
        self.assertEqual(save_data.format_play_time(125 * 60), '2시간 5분')

    def test_progress_name(self):
        data = {'cleared': []}
        self.assertEqual(save_data.progress_name(data), '여정을 떠나기 전')
        data['cleared'] = ['0-1', '0-7', '1-7', '2-3']
        self.assertEqual(save_data.progress_name(data), '에피 2 | 덩굴 늪')
        data['cleared'].append('7-7')
        self.assertEqual(save_data.progress_name(data), '여정 끝')


if __name__ == '__main__':
    unittest.main()
