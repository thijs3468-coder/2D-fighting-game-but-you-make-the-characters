import os, sys, json, shutil
import pygame as pg
try:
    import tkinter as tk
    from tkinter import filedialog, simpledialog, messagebox, colorchooser
except ImportError:  # dialogs unavailable (e.g. headless tests); the game itself still runs
    tk = filedialog = simpledialog = messagebox = colorchooser = None
from i18n import T, all_forms, set_lang

# When frozen into an .exe, keep the data folder next to the .exe (not in the temp unpack dir).
if getattr(sys, "frozen", False):
    ROOT = os.path.dirname(sys.executable)
else:
    ROOT = os.path.dirname(os.path.abspath(__file__))
CHARS = os.path.join(ROOT, "data", "characters")
BGS = os.path.join(ROOT, "data", "backgrounds")
SETTINGS_FILE = os.path.join(ROOT, "data", "settings.json")
os.makedirs(CHARS, exist_ok=True)
os.makedirs(BGS, exist_ok=True)
W, H = 1280, 720
MOVES = ["move1", "move2", "move3"]
ANIMS = ["idle", "walk", "jump", "crouch", "block", "hurt", "ko", "win"] + MOVES + ["proj1", "proj2", "proj3"]


def label(key):
    return T("anim." + key)


def anim_label(c, key):
    """Attack name: custom names stay, untouched default names follow the language."""
    name = c["anims"][key].get("name")
    if not name or name in all_forms("anim." + key):
        return label(key)
    return name


# ---------------------------------------------------------------- settings
def load_settings():
    s = {"lang": "en", "fullscreen": False, "difficulty": "normal"}
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as fh:
            s.update(json.load(fh))
    except (OSError, ValueError):
        pass
    set_lang(s["lang"])
    return s


def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
            json.dump(s, fh, indent=2)
    except OSError:
        pass


def ask(fn, *a, **k):
    if tk is None:
        return None
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        return fn(*a, parent=root, **k)
    finally:
        root.destroy()
        pg.event.clear()


def blank(w, h):
    s = pg.Surface((w, h), pg.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


def new_anim(key, w, h):
    a = {"dur": 6, "frames": [blank(w, h)], "hit": [None], "spawn": [False]}
    if key in MOVES:
        a.update(name=T("anim." + key), dmg=8, kb=8, stun=18, lunge=0, cooldown=20,
                 pspeed=9, pvy=0, plife=90)
    return a


def new_char(name, w, h):
    return {"name": name, "hp": 100, "speed": 5, "jump": 17, "height": 220,
            "anims": {k: new_anim(k, w, h) for k in ANIMS}}


def safe(name):
    return "".join(c for c in name if c.isalnum() or c in " -_").strip() or "unnamed"


def list_chars():
    return sorted(d for d in os.listdir(CHARS)
                  if not d.endswith((".tmp", ".bak")) and os.path.isfile(os.path.join(CHARS, d, "char.json")))


def save_char(c):
    final = os.path.join(CHARS, safe(c["name"]))
    tmp, bak = final + ".tmp", final + ".bak"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    meta = {k: v for k, v in c.items() if k != "anims"}
    meta["anims"] = {}
    for key, a in c["anims"].items():
        for i, f in enumerate(a["frames"]):
            pg.image.save(f, os.path.join(tmp, f"{key}_{i}.png"))
        meta["anims"][key] = {**a, "frames": len(a["frames"])}
    with open(os.path.join(tmp, "char.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    if os.path.exists(final):
        shutil.rmtree(bak, ignore_errors=True)
        os.rename(final, bak)  # previous version stays as a backup
    os.rename(tmp, final)


def load_char(folder):
    d = os.path.join(CHARS, folder)
    with open(os.path.join(d, "char.json"), encoding="utf-8") as fh:
        c = json.load(fh)
    for key, a in c["anims"].items():
        a["frames"] = [pg.image.load(os.path.join(d, f"{key}_{i}.png")).convert_alpha()
                       for i in range(a["frames"])]
    return c


# ---------------------------------------------------------------- UI
class UI:
    """Immediate-mode widgets. Every frame: begin(), add widgets, then handle input.
    Widgets are focusable so menus work with a controller or keyboard as well as the mouse."""

    def __init__(self, screen):
        self.screen = screen
        self.font = pg.font.SysFont("consolas", 15, bold=True)
        self.mid = pg.font.SysFont("consolas", 24, bold=True)
        self.big = pg.font.SysFont("consolas", 44, bold=True)
        self.widgets = []
        self.focus = 0
        self.focus_visible = True

    # -- drawing helpers
    def text(self, s, pos, color=(235, 235, 245), big=False, center=False, mid=False):
        font = self.big if big else self.mid if mid else self.font
        img = font.render(str(s), False, color)
        r = img.get_rect(**({"center": pos} if center else {"topleft": pos}))
        self.screen.blit(img, r)

    def begin(self):
        self.widgets = []

    def add(self, rect, fn=None, left=None, right=None):
        self.widgets.append(dict(rect=pg.Rect(rect), fn=fn, left=left, right=right))

    def _hover(self, r):
        return r.collidepoint(pg.mouse.get_pos())

    def button(self, rect, label, fn, active=False, mid=False):
        r = pg.Rect(rect)
        self.add(r, fn)
        focused = self.focus_visible and self.focus == len(self.widgets) - 1
        col = (190, 80, 60) if active else (80, 80, 120) if (self._hover(r) or focused) else (52, 52, 78)
        pg.draw.rect(self.screen, col, r)
        pg.draw.rect(self.screen, (150, 150, 200), r, 2)
        self.text(label, r.center, center=True, mid=mid)
        if focused:
            pg.draw.rect(self.screen, (255, 220, 60), r.inflate(8, 8), 3)

    def selector(self, rect, label, left, right, mid=True, ok=None):
        """A row with < value >. Left/right (stick, D-pad, arrows) changes the value;
        A / Enter does `ok` (default: same as right)."""
        r = pg.Rect(rect)
        self.add(r, ok or right, left, right)
        focused = self.focus_visible and self.focus == len(self.widgets) - 1
        pg.draw.rect(self.screen, (80, 80, 120) if (self._hover(r) or focused) else (52, 52, 78), r)
        pg.draw.rect(self.screen, (150, 150, 200), r, 2)
        self.text(label, r.center, center=True, mid=mid)
        self.text("<", (r.x + 18, r.centery), (255, 220, 60), center=True, mid=True)
        self.text(">", (r.right - 18, r.centery), (255, 220, 60), center=True, mid=True)
        if focused:
            pg.draw.rect(self.screen, (255, 220, 60), r.inflate(8, 8), 3)

    # -- input
    def click(self, pos):
        for w in reversed(self.widgets):
            if w["rect"].collidepoint(pos):
                self.focus = self.widgets.index(w)
                if w["left"] and pos[0] < w["rect"].x + w["rect"].w // 4:
                    w["left"]()
                elif w["right"] and pos[0] > w["rect"].right - w["rect"].w // 4:
                    w["right"]()
                elif w["fn"]:
                    w["fn"]()
                return True
        return False

    def hover(self, pos):
        for i, w in enumerate(self.widgets):
            if w["rect"].collidepoint(pos):
                self.focus = i
                return

    def nav(self, action):
        """Apply one navigation action: up/down/left/right/ok. Returns True if it did something."""
        if not self.widgets:
            return False
        self.focus_visible = True
        self.focus = min(self.focus, len(self.widgets) - 1)
        w = self.widgets[self.focus]
        if action in ("ok", "start"):
            if w["fn"]:
                w["fn"]()
            return True
        if action == "left" and w["left"]:
            w["left"]()
            return True
        if action == "right" and w["right"]:
            w["right"]()
            return True
        cx, cy = w["rect"].center
        best, best_score, far, far_score = None, 1e9, None, -1
        for i, o in enumerate(self.widgets):
            if i == self.focus:
                continue
            ox, oy = o["rect"].center
            dx, dy = ox - cx, oy - cy
            along, across = {"up": (-dy, abs(dx)), "down": (dy, abs(dx)),
                             "left": (-dx, abs(dy)), "right": (dx, abs(dy))}[action]
            if along > 4:
                score = along + across * 3
                if score < best_score:
                    best, best_score = i, score
            elif action in ("up", "down"):  # wrap around vertically
                wrap = -along * 1000 - across
                if wrap > far_score:
                    far, far_score = i, wrap
        pick = best if best is not None else far
        if pick is not None:
            self.focus = pick
        return pick is not None
