"""Keyboard + game controller input.

Controllers go through SDL's game-controller layer, so Xbox, PlayStation, Switch Pro and most
other pads share one layout (A/B/X/Y = bottom/right/left/top face button).
Everything is wrapped defensively: a misbehaving pad must never crash the game."""
import json
from common import *

try:
    from pygame._sdl2 import controller as sdlc
except Exception:  # pragma: no cover - very old pygame
    sdlc = None

CONTROLS_FILE = os.path.join(ROOT, "data", "controls.json")
ACTIONS = ("left", "right", "up", "down", "block", "move1", "move2", "move3", "swap")
DEFAULTS = [dict(left="a", right="d", up="w", down="s", block="r", move1="f", move2="g", move3="h", swap="t"),
            dict(left="left", right="right", up="up", down="down", block="right shift",
                 move1=",", move2=".", move3="/", swap="right ctrl")]
NAV_KEYS = {"up": (pg.K_UP, pg.K_w), "down": (pg.K_DOWN, pg.K_s),
            "left": (pg.K_LEFT, pg.K_a), "right": (pg.K_RIGHT, pg.K_d)}
STICK = 0.55
REPEAT_DELAY, REPEAT_RATE = 24, 6  # frames at 60 fps


def load_binds():
    def conv(data):
        return [{k: pg.key.key_code(v) for k, v in {**DEFAULTS[i], **p}.items()} for i, p in enumerate(data)]
    try:
        with open(CONTROLS_FILE) as fh:
            return conv(json.load(fh))
    except FileNotFoundError:
        try:
            with open(CONTROLS_FILE, "w") as fh:
                json.dump(DEFAULTS, fh, indent=2)
        except OSError:
            pass
    except (ValueError, OSError, IndexError, TypeError):
        pass
    return conv(DEFAULTS)


class Pad:
    """One physical controller."""

    def __init__(self, device_index):
        self.c = sdlc.Controller(device_index)
        self.name = self.c.name
        try:
            self.iid = self.c.as_joystick().get_instance_id()
        except Exception:
            self.iid = device_index

    def close(self):
        try:
            self.c.quit()
        except Exception:
            pass

    def _b(self, name):
        try:
            return bool(self.c.get_button(getattr(pg, "CONTROLLER_BUTTON_" + name)))
        except Exception:
            return False

    def _a(self, name):
        try:
            return self.c.get_axis(getattr(pg, "CONTROLLER_AXIS_" + name)) / 32768.0
        except Exception:
            return 0.0

    def nav_dirs(self):
        lx, ly = self._a("LEFTX"), self._a("LEFTY")
        d = set()
        if self._b("DPAD_UP") or ly < -STICK: d.add("up")
        if self._b("DPAD_DOWN") or ly > STICK: d.add("down")
        if self._b("DPAD_LEFT") or lx < -STICK: d.add("left")
        if self._b("DPAD_RIGHT") or lx > STICK: d.add("right")
        return d

    def actions(self):
        lx, ly = self._a("LEFTX"), self._a("LEFTY")
        a = set()
        if self._b("DPAD_LEFT") or lx < -0.45: a.add("left")
        if self._b("DPAD_RIGHT") or lx > 0.45: a.add("right")
        if self._b("DPAD_UP") or ly < -0.6 or self._b("A"): a.add("up")  # A = jump
        if self._b("DPAD_DOWN") or ly > 0.6: a.add("down")
        if self._b("LEFTSHOULDER") or self._a("TRIGGERLEFT") > 0.4: a.add("block")
        if self._b("RIGHTSHOULDER") or self._a("TRIGGERRIGHT") > 0.4: a.add("swap")
        if self._b("X"): a.add("move1")
        if self._b("Y"): a.add("move2")
        if self._b("B"): a.add("move3")
        return a


class Controls:
    def __init__(self):
        self.binds = load_binds()
        self.pads = []
        self.keydowns = set()
        self.prev = [set(), set()]
        self.hold = {}
        if sdlc:
            try:
                sdlc.init()
                self.rescan()
            except Exception:
                pass

    # -- device handling
    def rescan(self):
        try:
            for i in range(sdlc.get_count()):
                if sdlc.is_controller(i):
                    self._add(i)
        except Exception:
            pass

    def _add(self, index):
        try:
            p = Pad(index)
        except Exception:
            return
        if any(q.iid == p.iid for q in self.pads):
            return
        self.pads.append(p)

    def _remove(self, iid):
        for p in self.pads[:]:
            if p.iid == iid:
                p.close()
                self.pads.remove(p)

    def names(self):
        return [p.name for p in self.pads]

    # -- per frame: call once with this frame's events; returns menu navigation actions
    def feed(self, events):
        self.keydowns = set()
        out = []
        for e in events:
            if e.type == pg.KEYDOWN:
                self.keydowns.add(e.key)
                if e.key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_SPACE):
                    out.append("ok")
                elif e.key in (pg.K_ESCAPE, pg.K_BACKSPACE):
                    out.append("back")
            elif sdlc and e.type == pg.CONTROLLERBUTTONDOWN:
                if e.button == pg.CONTROLLER_BUTTON_A:
                    out.append("ok")
                elif e.button == pg.CONTROLLER_BUTTON_B:
                    out.append("back")
                elif e.button == pg.CONTROLLER_BUTTON_START:
                    out.append("start")
            elif sdlc and e.type == pg.CONTROLLERDEVICEADDED:
                self._add(e.device_index)
            elif sdlc and e.type == pg.CONTROLLERDEVICEREMOVED:
                self._remove(e.instance_id)
        return out + self._repeat()

    def _repeat(self):
        held = set()
        keys = pg.key.get_pressed()
        for d, ks in NAV_KEYS.items():
            if any(keys[k] for k in ks):
                held.add(d)
        for p in self.pads:
            held |= p.nav_dirs()
        out = []
        for d in ("up", "down", "left", "right"):
            if d in held:
                n = self.hold.get(d, 0) + 1
                self.hold[d] = n
                if n == 1 or (n > REPEAT_DELAY and (n - REPEAT_DELAY) % REPEAT_RATE == 0):
                    out.append(d)
            else:
                self.hold[d] = 0
        return out

    # -- fighting input: returns (held, pressed) action sets for player i (0 or 1)
    def player(self, i, single=False):
        keys = pg.key.get_pressed()
        binds = [self.binds[i]] + ([self.binds[1]] if single and i == 0 else [])
        held, hit = set(), set()
        for b in binds:
            for a, k in b.items():
                if keys[k]:
                    held.add(a)
                if k in self.keydowns:
                    hit.add(a)
        if single and i == 0:
            pads = self.pads
        else:
            pads = self.pads[i:i + 1]
        for p in pads:
            held |= p.actions()
        pressed = (held - self.prev[i]) | hit
        self.prev[i] = held
        return held, pressed

    def any_start(self, events):
        return any(e.type == pg.CONTROLLERBUTTONDOWN and e.button == pg.CONTROLLER_BUTTON_START for e in events)
