import unittest
from unittest.mock import patch

import inputs
from common import UI


class FakeRect:
    def __init__(self, center):
        self.center = center
        self.x = center[0] - 10
        self.y = center[1] - 10


class FakePad:
    iid = 42
    name = "Test controller"

    def __init__(self):
        self.buttons = {"A": False, "B": False, "X": False, "Y": False, "START": False}
        self.directions = set()

    def button(self, name):
        return self.buttons.get(name, False)

    def nav_dirs(self, stick=True):
        return set(self.directions)

    def actions(self):
        return set()


class ControllerNavigationTests(unittest.TestCase):
    def make_controls(self, pad):
        ctl = inputs.Controls.__new__(inputs.Controls)
        ctl.binds = [{}, {}]
        ctl.pads = [pad]
        ctl.keydowns = set()
        ctl.prev = [set(), set()]
        ctl.hold = {}
        ctl._pad_button_prev = {pad.iid: {}}
        ctl.last_input = "keyboard"
        ctl._rescan_counter = 0
        return ctl

    def test_left_stick_or_dpad_state_drives_menu_navigation(self):
        pad = FakePad()
        pad.directions = {"down"}
        ctl = self.make_controls(pad)
        with patch.object(inputs.pg.key, "get_pressed", return_value=[]):
            actions = ctl.feed([])
        self.assertIn("down", actions)
        self.assertEqual(ctl.last_input, "controller")

    def test_a_button_is_polled_and_only_fires_on_press_edge(self):
        pad = FakePad()
        ctl = self.make_controls(pad)
        with patch.object(inputs.pg.key, "get_pressed", return_value=[]):
            pad.buttons["A"] = True
            self.assertIn("ok", ctl.feed([]))
            self.assertNotIn("ok", ctl.feed([]))
            pad.buttons["A"] = False
            ctl.feed([])
            pad.buttons["A"] = True
            self.assertIn("ok", ctl.feed([]))


    def test_x_and_y_face_buttons_move_focus_without_a_dpad_or_stick(self):
        pad = FakePad()
        ctl = self.make_controls(pad)
        with patch.object(inputs.pg.key, "get_pressed", return_value=[]):
            pad.buttons["X"] = True
            self.assertIn("next", ctl.feed([]))
            self.assertNotIn("next", ctl.feed([]))
            pad.buttons["X"] = False
            ctl.feed([])
            pad.buttons["Y"] = True
            self.assertIn("previous", ctl.feed([]))

    def test_raw_joystick_fallback_reads_stick_and_face_buttons(self):
        class RawJoystick:
            def init(self): pass
            def quit(self): pass
            def get_name(self): return "Raw HID pad"
            def get_instance_id(self): return 99
            def __init__(self): self.axes = [0.0, 0.0, 0.0, 0.0]
            def get_numaxes(self): return 4
            def get_axis(self, index): return self.axes[index]
            def get_numhats(self): return 0
            def get_numbuttons(self): return 4
            def get_button(self, index): return index == 0

        raw = RawJoystick()
        with patch.object(inputs, "sdlc", None), patch.object(
            inputs.pg.joystick, "Joystick", return_value=raw
        ):
            pad = inputs.Pad(0)
        raw.axes[1] = 0.85
        self.assertIn("down", pad.nav_dirs(stick=True))
        self.assertTrue(pad.button("A"))

    def test_nonstandard_directinput_axis_pair_is_used_for_navigation(self):
        class AlternateAxesJoystick:
            def init(self): pass
            def quit(self): pass
            def get_name(self): return "Alternate axis pad"
            def get_instance_id(self): return 100
            def __init__(self): self.axes = [0.0, 0.0, -1.0, -1.0, -1.0, -1.0, 0.0, 0.0]
            def get_numaxes(self): return 8
            def get_axis(self, index): return self.axes[index]
            def get_numhats(self): return 0
            def get_numbuttons(self): return 4
            def get_button(self, index): return False

        raw = AlternateAxesJoystick()
        with patch.object(inputs, "sdlc", None), patch.object(
            inputs.pg.joystick, "Joystick", return_value=raw
        ):
            pad = inputs.Pad(0)
        raw.axes[7] = -0.9
        self.assertIn("up", pad.nav_dirs(stick=True))

    def test_resting_unipolar_axes_do_not_fake_a_direction(self):
        class TriggerRestJoystick:
            def init(self): pass
            def quit(self): pass
            def get_name(self): return "Trigger rest pad"
            def get_instance_id(self): return 101
            def get_numaxes(self): return 4
            def get_axis(self, index): return {0: 0.0, 1: 0.0, 2: -1.0, 3: -1.0}[index]
            def get_numhats(self): return 0
            def get_numbuttons(self): return 4
            def get_button(self, index): return False

        raw = TriggerRestJoystick()
        with patch.object(inputs, "sdlc", None), patch.object(
            inputs.pg.joystick, "Joystick", return_value=raw
        ):
            pad = inputs.Pad(0)
        self.assertEqual(pad.nav_dirs(stick=True), set())

    def test_ui_can_always_cycle_focus_when_spatial_neighbor_is_missing(self):
        ui = UI.__new__(UI)
        ui.widgets = [
            {"rect": FakeRect((100, 100)), "fn": None, "left": None, "right": None},
            {"rect": FakeRect((100, 100)), "fn": None, "left": None, "right": None},
            {"rect": FakeRect((100, 100)), "fn": None, "left": None, "right": None},
        ]
        ui.focus = 0
        ui.focus_visible = False
        self.assertTrue(ui.nav("right"))
        self.assertEqual(ui.focus, 1)
        self.assertTrue(ui.focus_visible)
        self.assertTrue(ui.nav("next"))
        self.assertEqual(ui.focus, 2)
        self.assertTrue(ui.nav("previous"))
        self.assertEqual(ui.focus, 1)


if __name__ == "__main__":
    unittest.main()
