import unittest
from unittest.mock import patch

import common


class DummySurface:
    def __init__(self, flags):
        self.flags = flags

    def get_flags(self):
        return self.flags


class DisplayModeTests(unittest.TestCase):
    def test_fullscreen_and_windowed_modes_do_not_use_resizable_scaled_pair(self):
        for fullscreen in (True, False):
            with self.subTest(fullscreen=fullscreen):
                flags = common.pg.SCALED | (common.pg.FULLSCREEN if fullscreen else 0)
                surface = DummySurface(flags)
                with patch.object(common.pg.display, "set_mode", return_value=surface) as set_mode:
                    result = common.set_display_mode(fullscreen)
                self.assertIs(result, surface)
                used_flags = set_mode.call_args.args[1]
                self.assertTrue(used_flags & common.pg.SCALED)
                self.assertEqual(bool(used_flags & common.pg.FULLSCREEN), fullscreen)
                self.assertFalse(used_flags & getattr(common.pg, "RESIZABLE", 0))

    def test_plain_display_fallback_is_used_when_scaled_mode_fails(self):
        surface = DummySurface(0)
        with patch.object(
            common.pg.display,
            "set_mode",
            side_effect=[common.pg.error("scaled mode unavailable"), surface],
        ) as set_mode:
            result = common.set_display_mode(False)
        self.assertIs(result, surface)
        self.assertEqual(set_mode.call_count, 2)
        self.assertEqual(set_mode.call_args.args[1], 0)


if __name__ == "__main__":
    unittest.main()
