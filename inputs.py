"""Keyboard and game-controller input for menus, fights and the character editor.

Windows controllers do not all expose the same SDL/DirectInput layout. This
module reads SDL's mapped controller API when available, raw joystick buttons,
all POV hats, and several common stick-axis layouts. Menus also have a face-button
fallback: A confirms, X advances focus, Y moves focus backwards, and B returns.
"""
import json
from common import *

try:
    from pygame._sdl2 import controller as sdlc
except Exception:  # pragma: no cover - optional compatibility layer
    sdlc = None

CONTROLS_FILE = os.path.join(DATA_DIR, "controls.json")
ACTIONS = ("left", "right", "up", "down", "block", "move1", "move2", "move3", "swap")
DEFAULTS = [
    dict(left="a", right="d", up="w", down="s", block="r", move1="f", move2="g", move3="h", swap="t"),
    dict(left="left", right="right", up="up", down="down", block="right shift",
         move1=",", move2=".", move3="/", swap="right ctrl"),
]
NAV_KEYS = {"up": (pg.K_UP, pg.K_w), "down": (pg.K_DOWN, pg.K_s),
            "left": (pg.K_LEFT, pg.K_a), "right": (pg.K_RIGHT, pg.K_d)}
STICK = 0.38
REPEAT_DELAY, REPEAT_RATE = 16, 5  # frames at 60 fps

# SDL USB game-controller layout. Some raw DirectInput pads use a different
# layout; those devices are handled by hats/axes and the A/X/Y focus fallback.
RAW_BUTTONS = {
    "A": 0, "B": 1, "X": 2, "Y": 3,
    "LEFTSHOULDER": 4, "RIGHTSHOULDER": 5,
    "BACK": 6, "START": 7,
    "LEFTSTICK": 8, "RIGHTSTICK": 9,
    "DPAD_UP": 11, "DPAD_DOWN": 12, "DPAD_LEFT": 13, "DPAD_RIGHT": 14,
}
SDL_BUTTON_NAMES = {
    0: "A", 1: "B", 2: "X", 3: "Y", 4: "BACK", 5: "GUIDE",
    6: "START", 7: "LEFTSTICK", 8: "RIGHTSTICK", 9: "LEFTSHOULDER",
    10: "RIGHTSHOULDER", 11: "DPAD_UP", 12: "DPAD_DOWN",
    13: "DPAD_LEFT", 14: "DPAD_RIGHT",
}


def load_binds():
    def conv(data):
        if not isinstance(data, list) or len(data) < 2:
            data = DEFAULTS
        result = []
        for i in range(2):
            row = data[i] if isinstance(data[i], dict) else {}
            merged = {**DEFAULTS[i], **row}
            result.append({k: pg.key.key_code(str(v)) for k, v in merged.items()})
        return result
    try:
        with open(CONTROLS_FILE, encoding="utf-8") as fh:
            return conv(json.load(fh))
    except FileNotFoundError:
        try:
            os.makedirs(os.path.dirname(CONTROLS_FILE), exist_ok=True)
            with open(CONTROLS_FILE, "w", encoding="utf-8") as fh:
                json.dump(DEFAULTS, fh, indent=2)
        except OSError:
            pass
    except (ValueError, OSError, IndexError, TypeError, KeyError):
        pass
    return conv(DEFAULTS)


class Pad:
    """One physical controller with mapped SDL and raw joystick fallbacks."""

    def __init__(self, device_index):
        self.device_index = device_index
        self.j = pg.joystick.Joystick(device_index)
        self.j.init()
        self.c = None
        if sdlc:
            try:
                if sdlc.is_controller(device_index):
                    self.c = sdlc.Controller(device_index)
            except Exception:
                self.c = None
        try:
            self.name = self.c.name if self.c is not None else self.j.get_name()
        except Exception:
            self.name = self.j.get_name()
        self.axis_rest = []
        try:
            self.axis_rest = [float(self.j.get_axis(i)) for i in range(self.j.get_numaxes())]
        except Exception:
            self.axis_rest = []
        self.trigger_rest = {}
        for trigger_name, axis_index in (("TRIGGERLEFT", 4), ("TRIGGERRIGHT", 5)):
            try:
                if axis_index < self.j.get_numaxes():
                    self.trigger_rest[trigger_name] = float(self.j.get_axis(axis_index))
            except Exception:
                pass
        try:
            self.iid = self.j.get_instance_id()
        except Exception:
            self.iid = device_index

    def close(self):
        for device in (self.c, self.j):
            try:
                if device is not None:
                    device.quit()
            except Exception:
                pass

    def _raw_button(self, name):
        try:
            if name.startswith("DPAD_"):
                # A POV/D-pad can be exposed through any hat, not necessarily 0.
                for hat_index in range(self.j.get_numhats()):
                    x, y = self.j.get_hat(hat_index)
                    if {"DPAD_UP": y > 0, "DPAD_DOWN": y < 0,
                        "DPAD_LEFT": x < 0, "DPAD_RIGHT": x > 0}.get(name, False):
                        return True
            index = RAW_BUTTONS.get(name)
            return index is not None and index < self.j.get_numbuttons() and bool(self.j.get_button(index))
        except Exception:
            return False

    def button(self, name):
        name = name.upper()
        if self.c is not None:
            try:
                constant = getattr(pg, "CONTROLLER_BUTTON_" + name)
                if self.c.get_button(constant):
                    return True
            except Exception:
                pass
        return self._raw_button(name)

    def _raw_axis_index(self, index):
        try:
            if index < 0 or index >= self.j.get_numaxes():
                return 0.0
            return max(-1.0, min(1.0, float(self.j.get_axis(index))))
        except Exception:
            return 0.0

    def _axis_delta(self, index):
        """Return an axis offset from its connection-time rest position.

        This prevents DirectInput trigger axes that rest at -1 from looking like
        a permanently-held direction when they occupy indices 2/3 on a cheap pad.
        """
        value = self._raw_axis_index(index)
        rest = self.axis_rest[index] if index < len(self.axis_rest) else 0.0
        return max(-1.0, min(1.0, value - rest))

    def _raw_axis(self, name):
        indexes = {"LEFTX": 0, "LEFTY": 1, "RIGHTX": 2, "RIGHTY": 3,
                   "TRIGGERLEFT": 4, "TRIGGERRIGHT": 5}
        index = indexes.get(name)
        try:
            if index is None or index >= self.j.get_numaxes():
                return 0.0
            value = float(self.j.get_axis(index))
            if name.startswith("TRIGGER"):
                rest = self.trigger_rest.get(name, -1.0)
                span = 1.0 - rest
                return 0.0 if span < 0.05 else max(0.0, min(1.0, (value - rest) / span))
            return max(-1.0, min(1.0, value))
        except Exception:
            return 0.0

    def axis(self, name):
        name = name.upper()
        if self.c is not None:
            try:
                constant = getattr(pg, "CONTROLLER_AXIS_" + name)
                value = float(self.c.get_axis(constant))
                if abs(value) > 1.5:  # SDL integer axis values
                    value /= 32768.0
                value = max(-1.0, min(1.0, value))
                if abs(value) > 0.04:
                    return value
            except Exception:
                pass
        return self._raw_axis(name)

    def _navigation_stick(self):
        """Find the active stick pair across common SDL/DirectInput layouts."""
        standard = (self._axis_delta(0), self._axis_delta(1))
        if max(abs(standard[0]), abs(standard[1])) > STICK:
            return standard
        count = self.j.get_numaxes()
        candidates = []
        # 0/1 is standard XInput; 2/3 is frequently the first usable pair on
        # DirectInput pads; 6/7 appears on a few generic USB controllers.
        for x_index, y_index in ((2, 3), (6, 7)):
            if x_index < count and y_index < count:
                pair = (self._axis_delta(x_index), self._axis_delta(y_index))
                strength = max(abs(pair[0]), abs(pair[1]))
                if strength > STICK:
                    candidates.append((strength, pair))
        return max(candidates, key=lambda item: item[0])[1] if candidates else standard

    def nav_dirs(self, stick=True):
        directions = set()
        for direction in ("UP", "DOWN", "LEFT", "RIGHT"):
            if self.button("DPAD_" + direction):
                directions.add(direction.lower())
        if stick:
            lx, ly = self._navigation_stick()
            if lx < -STICK: directions.add("left")
            if lx > STICK: directions.add("right")
            if ly < -STICK: directions.add("up")
            if ly > STICK: directions.add("down")
            # Either stick can move menus; several compact pads expose only one
            # mapped stick even though their second stick is usable.
            rx, ry = self._axis_delta(2), self._axis_delta(3)
            if rx < -STICK: directions.add("left")
            if rx > STICK: directions.add("right")
            if ry < -STICK: directions.add("up")
            if ry > STICK: directions.add("down")
        return directions

    def pointer_axes(self):
        return self._navigation_stick()

    def pan_axes(self):
        # The right-stick pair is commonly 2/3. Use its offset from its neutral
        # position so unipolar triggers at -1 do not pan the editor by themselves.
        if self.j.get_numaxes() >= 4:
            return self._axis_delta(2), self._axis_delta(3)
        return 0.0, 0.0

    def actions(self):
        lx, ly = self._navigation_stick()
        held = set()
        if self.button("DPAD_LEFT") or lx < -0.45: held.add("left")
        if self.button("DPAD_RIGHT") or lx > 0.45: held.add("right")
        if self.button("DPAD_UP") or ly < -0.6: held.add("up")
        if self.button("DPAD_DOWN") or ly > 0.6: held.add("down")
        if self.button("LEFTSHOULDER") or self.axis("TRIGGERLEFT") > 0.4: held.add("block")
        if self.button("RIGHTSHOULDER") or self.axis("TRIGGERRIGHT") > 0.4: held.add("swap")
        if self.button("X"): held.add("move1")
        if self.button("Y"): held.add("move2")
        if self.button("B"): held.add("move3")
        return held


class Controls:
    def __init__(self):
        self.binds = load_binds()
        self.pads = []
        self.keydowns = set()
        self.prev = [set(), set()]
        self.hold = {}
        self._pad_button_prev = {}
        self.last_input = "keyboard"
        self._rescan_counter = 0
        try:
            pg.joystick.init()
        except Exception:
            pass
        if sdlc:
            try:
                sdlc.init()
            except Exception:
                pass
        self.rescan()

    def rescan(self):
        """Recover missed device events without repeatedly reopening live pads."""
        try:
            count = pg.joystick.get_count()
        except Exception:
            return
        for pad in self.pads[:]:
            try:
                if hasattr(pad.j, "get_attached") and not pad.j.get_attached():
                    self._remove(pad.iid)
            except Exception:
                self._remove(pad.iid)
        if count > len(self.pads) and count:
            # On first launch enumerate all pads. Later, add any currently
            # unrepresented indexes; this also recovers more than one missed
            # hot-plug notification in a row.
            known_indexes = {getattr(pad, "device_index", -1) for pad in self.pads}
            for index in range(count):
                if index not in known_indexes and len(self.pads) < count:
                    self._add(index)
                    known_indexes = {getattr(pad, "device_index", -1) for pad in self.pads}

    def _add(self, index):
        try:
            if any(getattr(existing, "device_index", None) == index for existing in self.pads):
                return
            pad = Pad(index)
        except Exception:
            return
        if any(existing.iid == pad.iid for existing in self.pads):
            # Duplicate device notifications are ignored; do not quit the second
            # wrapper because some SDL backends share the physical handle.
            return
        self.pads.append(pad)
        self._pad_button_prev[pad.iid] = {}

    def _remove(self, iid):
        removed_index = None
        for pad in self.pads[:]:
            if pad.iid == iid:
                removed_index = getattr(pad, "device_index", None)
                pad.close()
                self.pads.remove(pad)
                self._pad_button_prev.pop(iid, None)
        if removed_index is not None:
            for pad in self.pads:
                if getattr(pad, "device_index", 0) > removed_index:
                    pad.device_index -= 1

    def names(self):
        return [pad.name for pad in self.pads]

    @property
    def first_pad(self):
        return self.pads[0] if self.pads else None

    def _pad_edges(self, out):
        """A confirms; X/Y move focus; B returns; Start pauses."""
        for pad in self.pads:
            old = self._pad_button_prev.setdefault(pad.iid, {})
            for name, action in (("A", "ok"), ("B", "back"), ("START", "start"),
                                 ("X", "next"), ("Y", "previous")):
                down = pad.button(name)
                if down and not old.get(name, False):
                    out.append(action)
                    self.last_input = "controller"
                old[name] = down

    def feed(self, events, stick_nav=True):
        """Poll controller and keyboard state once per frame.

        Menu navigation is state-polled, not event-only, so Windows drivers that
        omit JOYAXISMOTION/CONTROLLERBUTTON events still work.
        """
        self.keydowns = set()
        out = []
        joy_add = getattr(pg, "JOYDEVICEADDED", None)
        joy_remove = getattr(pg, "JOYDEVICEREMOVED", None)
        for event in events:
            if event.type == pg.KEYDOWN:
                self.keydowns.add(event.key)
                if event.key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE):
                    out.append("ok")
                    self.last_input = "keyboard"
                elif event.key == pg.K_ESCAPE:
                    out.append("back")
                    self.last_input = "keyboard"
                elif event.key == pg.K_BACKSPACE:
                    # Backspace is an editing key, not a navigation/cancel key.
                    # Text dialogs handle it by deleting the final character.
                    self.last_input = "keyboard"
            elif event.type == pg.JOYBUTTONDOWN:
                self.last_input = "controller"
            elif joy_add is not None and event.type == joy_add:
                self._add(event.device_index)
            elif joy_remove is not None and event.type == joy_remove:
                self._remove(event.instance_id)

        self._rescan_counter += 1
        if self._rescan_counter >= 120:
            self._rescan_counter = 0
            self.rescan()
        self._pad_edges(out)
        if self.pads and any(pad.nav_dirs(stick=stick_nav) for pad in self.pads):
            self.last_input = "controller"
        nav = self._repeat(stick_nav)
        if nav and self.pads:
            self.last_input = "controller"
        return list(dict.fromkeys(out)) + nav

    def _repeat(self, stick_nav=True):
        held = set()
        try:
            keys = pg.key.get_pressed()
            for direction, keycodes in NAV_KEYS.items():
                if any(keys[k] for k in keycodes):
                    held.add(direction)
        except Exception:
            pass
        for pad in self.pads:
            held |= pad.nav_dirs(stick=stick_nav)
        out = []
        for direction in ("up", "down", "left", "right"):
            if direction in held:
                count = self.hold.get(direction, 0) + 1
                self.hold[direction] = count
                if count == 1 or (count > REPEAT_DELAY and (count - REPEAT_DELAY) % REPEAT_RATE == 0):
                    out.append(direction)
            else:
                self.hold[direction] = 0
        return out

    def player(self, i, single=False):
        keys = pg.key.get_pressed()
        binds = [self.binds[i]] + ([self.binds[1]] if single and i == 0 else [])
        held, hit = set(), set()
        for binding in binds:
            for action, keycode in binding.items():
                if keys[keycode]:
                    held.add(action)
                if keycode in self.keydowns:
                    hit.add(action)
        pads = self.pads if (single and i == 0) else self.pads[i:i + 1]
        for pad in pads:
            held |= pad.actions()
        pressed = (held - self.prev[i]) | hit
        self.prev[i] = held
        return held, pressed

    def any_start(self, events):
        return any(e.type == pg.JOYBUTTONDOWN and e.button == RAW_BUTTONS["START"] for e in events)
