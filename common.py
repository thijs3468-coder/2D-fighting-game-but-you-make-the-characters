import os, sys, json, shutil, tempfile, uuid, stat
import pygame as pg
from i18n import T, all_forms, set_lang
from storage import (
    user_data_directory, migrate_packaged_data,
    game_data_directory, migrate_user_data_to_game_data,
)

# ROOT is the game folder (source folder or folder beside the standalone EXE).
# Fighters live beside the bundled sample fighters in data/characters. If the
# game is launched from a Windows-protected directory, use the same data/ layout
# under the user's LocalAppData folder instead of failing with Access denied.
if getattr(sys, "frozen", False):
    ROOT = os.path.dirname(sys.executable)
else:
    ROOT = os.path.dirname(os.path.abspath(__file__))
LEGACY_USER_DATA_DIR = user_data_directory(resource_root=ROOT)
PACKAGED_DATA_DIR = os.path.join(ROOT, "data")
DATA_DIR = game_data_directory(ROOT, LEGACY_USER_DATA_DIR)
CHARS = os.path.join(DATA_DIR, "characters")
BGS = os.path.join(DATA_DIR, "backgrounds")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
CONTROLS_FILE = os.path.join(DATA_DIR, "controls.json")
os.makedirs(CHARS, exist_ok=True)
os.makedirs(BGS, exist_ok=True)
# If the game folder is protected, copy bundled starter data to the writable
# fallback data/ folder. Then migrate old LocalAppData saves over the defaults.
if os.path.abspath(DATA_DIR) != os.path.abspath(PACKAGED_DATA_DIR):
    PACKAGED_MIGRATION_ERRORS = migrate_packaged_data(PACKAGED_DATA_DIR, DATA_DIR)
else:
    PACKAGED_MIGRATION_ERRORS = []
LEGACY_MIGRATION_ERRORS = migrate_user_data_to_game_data(LEGACY_USER_DATA_DIR, DATA_DIR)
DATA_MIGRATION_ERRORS = PACKAGED_MIGRATION_ERRORS + LEGACY_MIGRATION_ERRORS

# Shared palette: the editor and the full-screen colour picker use identical colours.
PALETTE = ["#000000", "#ffffff", "#7f7f7f", "#c3c3c3", "#880015", "#ed1c24", "#ff7f27", "#fff200",
           "#22b14c", "#b5e61d", "#00a2e8", "#3f48cc", "#a349a4", "#ffaec9", "#b97a57", "#efe4b0"]
W, H = 1280, 720


def set_display_mode(fullscreen=False):
    """Switch safely between a fixed-size window and fullscreen.

    Do not combine SCALED and RESIZABLE: that combination has caused display
    recreation crashes on some Windows SDL/video-driver combinations. The game
    keeps a 1280x720 logical canvas; SCALED handles desktop-size fullscreen.
    A plain-display fallback is retained for older/incompatible video drivers.
    """
    flags = pg.SCALED | (pg.FULLSCREEN if fullscreen else 0)
    try:
        screen = pg.display.set_mode((W, H), flags)
    except pg.error:
        # Some graphics drivers do not support SDL's logical-size scaling.
        fallback = pg.FULLSCREEN if fullscreen else 0
        screen = pg.display.set_mode((W, H), fallback)
    try:
        pg.display.set_caption("Pixel Fighter Studio")
    except pg.error:
        pass
    return screen


def is_fullscreen():
    """Return the active display state without relying on possibly stale settings."""
    surface = pg.display.get_surface()
    return bool(surface and (surface.get_flags() & pg.FULLSCREEN))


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
                  if not d.startswith(".") and not d.endswith((".tmp", ".bak"))
                  and os.path.isfile(os.path.join(CHARS, d, "char.json")))


def _remove_tree_with_write_permissions(path):
    """Remove a saved folder even when copied files carry read-only flags."""
    if not os.path.exists(path):
        return

    def handle_error(function, target, exc_info):
        try:
            os.chmod(target, stat.S_IWRITE | stat.S_IREAD)
            function(target)
        except OSError:
            raise exc_info[1]

    shutil.rmtree(path, onerror=handle_error)


def save_char(c):
    """Save a fighter in user-writable storage, replacing its complete old folder.

    The new fighter is built in a unique sibling temporary folder. The previous
    folder is renamed to a unique backup only once the new files are complete.
    This avoids writing beside a protected EXE and avoids stale frame files.
    """
    name = safe(c["name"])
    final = os.path.join(CHARS, name)
    tmp = None
    backup = None

    try:
        os.makedirs(CHARS, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix=f".{name}.tmp-", dir=CHARS)
        meta = {k: v for k, v in c.items() if k != "anims"}
        meta["name"] = name
        meta["anims"] = {}
        for key, anim in c["anims"].items():
            frames = anim.get("frames", [])
            if not frames:
                raise ValueError(f"Animation '{key}' must contain at least one frame.")
            for i, frame in enumerate(frames):
                pg.image.save(frame, os.path.join(tmp, f"{key}_{i}.png"))
            meta["anims"][key] = {**anim, "frames": len(frames)}

        with open(os.path.join(tmp, "char.json"), "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=1)

        if os.path.exists(final):
            if not os.path.isdir(final):
                raise OSError(f"The fighter save path exists but is not a folder: {final}")
            backup = os.path.join(CHARS, f".{name}.backup-{uuid.uuid4().hex}")
            os.replace(final, backup)

        try:
            os.replace(tmp, final)
            tmp = None
        except Exception:
            # Restore the previous save if installing the new folder fails.
            if backup and os.path.isdir(backup) and not os.path.exists(final):
                os.replace(backup, final)
                backup = None
            raise

        # The new save is already committed. A failed cleanup must not report a
        # failed save or remove the newly written fighter. Old backups are hidden
        # from the character library and can be cleaned on a later save.
        if backup and os.path.isdir(backup):
            try:
                _remove_tree_with_write_permissions(backup)
            except OSError:
                pass
            backup = None

    except PermissionError as exc:
        save_location = CHARS
        raise PermissionError(
            f"Windows denied access while saving '{name}'.\n\n"
            f"The fighter library is: {save_location}\n\n"
            f"Close any File Explorer window or program that may be locking this fighter, "
            f"then try again. Windows details: {exc}"
        ) from exc
    finally:
        if tmp and os.path.isdir(tmp):
            try:
                _remove_tree_with_write_permissions(tmp)
            except OSError:
                pass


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
        self.font = pg.font.SysFont("segoeui", 16, bold=True)
        self.mid = pg.font.SysFont("segoeui", 23, bold=True)
        self.big = pg.font.SysFont("segoeui", 42, bold=True)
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
        hovered = self._hover(r)
        col = (149, 73, 66) if active else (61, 86, 122) if (hovered or focused) else (39, 48, 69)
        pg.draw.rect(self.screen, col, r, border_radius=9)
        pg.draw.rect(self.screen, (105, 127, 164) if (hovered or focused) else (66, 79, 108),
                     r, 2, border_radius=9)
        self.text(label, r.center, center=True, mid=mid)
        if focused:
            pg.draw.rect(self.screen, (255, 215, 112), r.inflate(7, 7), 2, border_radius=12)

    def selector(self, rect, label, left, right, mid=True, ok=None):
        """A row with < value >. Left/right (stick, D-pad, arrows) changes the value;
        A / Enter does `ok` (default: same as right)."""
        r = pg.Rect(rect)
        self.add(r, ok or right, left, right)
        focused = self.focus_visible and self.focus == len(self.widgets) - 1
        pg.draw.rect(self.screen, (48, 67, 96) if (self._hover(r) or focused) else (34, 42, 62),
                     r, border_radius=9)
        pg.draw.rect(self.screen, (105, 127, 164) if (self._hover(r) or focused) else (66, 79, 108),
                     r, 2, border_radius=9)
        self.text(label, r.center, center=True, mid=mid)
        self.text("<", (r.x + 18, r.centery), (255, 220, 60), center=True, mid=True)
        self.text(">", (r.right - 18, r.centery), (255, 220, 60), center=True, mid=True)
        if focused:
            pg.draw.rect(self.screen, (255, 215, 112), r.inflate(7, 7), 2, border_radius=12)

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
        if action == "next":
            self.focus = (self.focus + 1) % len(self.widgets)
            return True
        if action == "previous":
            self.focus = (self.focus - 1) % len(self.widgets)
            return True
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
        if pick is None:
            # Keep every control reachable, including vertical-only menus when
            # the user nudges left/right or irregular layouts with no neighbor.
            step = 1 if action in ("down", "right") else -1
            pick = (self.focus + step) % len(self.widgets)
        if pick is not None and pick != self.focus:
            self.focus = pick
            return True
        return False
