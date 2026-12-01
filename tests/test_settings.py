import time
import unittest

import settings


def at(hour):
    return time.mktime((2026, 12, 1, hour, 30, 0, 0, 0, -1))


class TitleThemeTest(unittest.TestCase):
    def tearDown(self):
        settings._values.update(settings.DEFAULTS)
        settings._night = False

    def test_is_night(self):
        self.assertTrue(settings.is_night(at(23)))
        self.assertTrue(settings.is_night(at(5)))
        self.assertFalse(settings.is_night(at(6)))
        self.assertFalse(settings.is_night(at(18)))
        self.assertTrue(settings.is_night(at(19)))

    def test_restore_follows_clock(self):
        settings._values['title_theme'] = 'restore'
        settings._night = False
        self.assertEqual(settings.title_theme(), 'restore')
        settings._night = True
        self.assertEqual(settings.title_theme(), 'restore_night')

    def test_other_themes_fixed(self):
        settings._night = True
        for theme in ('doodle', 'pastel', 'restore_night'):
            settings._values['title_theme'] = theme
            self.assertEqual(settings.title_theme(), theme)
        settings._night = False
        settings._values['title_theme'] = 'restore_night'
        self.assertEqual(settings.title_theme(), 'restore_night')


if __name__ == '__main__':
    unittest.main()
