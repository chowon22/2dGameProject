import tempfile
import unittest
from unittest import mock

import dev_commands
import save_data
import settings


class DevCommandsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        save_data.current = save_data.blank(1)
        self.saver = mock.patch.object(save_data, 'save_current', return_value=True)
        self.saver.start()

    def tearDown(self):
        self.saver.stop()
        save_data.current = None
        settings._values.update(settings.DEFAULTS)
        settings.force_night(None)

    def test_unknown_and_empty(self):
        self.assertEqual(dev_commands.run('   '), [])
        self.assertIn('모르는 명령', dev_commands.run('fly')[0])

    def test_ink(self):
        dev_commands.run('ink red 500')
        self.assertEqual(save_data.current['ink']['red'], 500)
        dev_commands.run('ink all 10')
        self.assertEqual(save_data.current['ink']['red'], 510)
        self.assertEqual(save_data.current['ink']['white'], 10)
        dev_commands.run('ink red -9999')
        self.assertEqual(save_data.current['ink']['red'], 0)
        self.assertIn('없는 색', dev_commands.run('ink pink 5')[0])
        self.assertIn('숫자 아님', dev_commands.run('ink red lots')[0])

    def test_needs_save(self):
        save_data.current = None
        self.assertIn('세이브 없음', dev_commands.run('ink all 5')[0])

    def test_unlock_toggle(self):
        dev_commands.run('unlock')
        self.assertTrue(save_data.current['unlock_all'])
        dev_commands.run('unlock off')
        self.assertFalse(save_data.current['unlock_all'])

    def test_clear_and_reset(self):
        dev_commands.run('clear 1')
        done = save_data.current['cleared']
        self.assertIn('0-1', done)
        self.assertIn('1-7', done)
        self.assertNotIn('2-1', done)
        dev_commands.run('clear 2-3')
        self.assertIn('2-3', done)
        self.assertNotIn('2-4', done)
        self.assertEqual(save_data.current['ink']['red'], 0)   # 첫 클리어 보너스 없음
        self.assertIn('없는 스테이지', dev_commands.run('clear 9-9')[0])
        dev_commands.run('reset')
        self.assertEqual(save_data.current['cleared'], [])

    def test_heal(self):
        save_data.current['party_hp'] = [0.0, 0.5] + save_data.current['party_hp'][2:]
        dev_commands.run('heal')
        self.assertTrue(all(h == 1.0 for h in save_data.current['party_hp']))

    def test_theme_and_night(self):
        reloads = []
        with mock.patch.dict(dev_commands.hooks, reload_title=lambda: reloads.append(1)), \
                mock.patch.object(settings, 'save'):
            self.assertIn('없는 그림체', dev_commands.run('theme nope')[0])
            dev_commands.run('theme restore')
            self.assertEqual(settings.get('title_theme'), 'restore')
            dev_commands.run('night on')
            self.assertEqual(settings.title_theme(), 'restore_night')
            dev_commands.run('night off')
            self.assertEqual(settings.title_theme(), 'restore')
        self.assertEqual(len(reloads), 3)

    def test_night_force_survives_load(self):
        settings.force_night(True)
        settings.load(self.dir + '/none.json')
        settings._values['title_theme'] = 'restore'
        self.assertEqual(settings.title_theme(), 'restore_night')


if __name__ == '__main__':
    unittest.main()
