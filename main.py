import random
import stat
import tempfile
import zipfile
from pathlib import PurePosixPath
from common import *
from i18n import LANGS, LANG_NAMES, get_lang
from inputs import Controls
from editor import Editor
from gamepad_dialogs import GamepadDialogs
from fight import run_match

IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp")
MODES = ["cpu", "training", "1v1", "2v2", "3v3"]
LEVELS = ["easy", "normal", "hard"]
OPPONENTS = ["human", "easy", "normal", "hard"]
PARENT = {"modes": "menu", "select": "modes", "library": "menu", "settings": "menu", "controls": "settings", "tutorial": "menu"}
TUTORIAL_PAGES = [
    ("tut.p1.title", [f"tut.p1.{n}" for n in range(1, 8)]),
    ("tut.p2.title", [f"tut.p2.{n}" for n in range(1, 8)]),
    ("tut.p3.title", [f"tut.p3.{n}" for n in range(1, 8)]),
    ("tut.p4.title", [f"tut.p4.{n}" for n in range(1, 8)]),
    ("tut.p5.title", [f"tut.p5.{n}" for n in range(1, 8)]),
    ("tut.p6.title", [f"tut.p6.{n}" for n in range(1, 8)]),
    ("tut.p7.title", [f"tut.p7.{n}" for n in range(1, 8)]),
]


class App:
    def __init__(self):
        pg.init()
        self.settings = load_settings()
        self.screen = set_display_mode(self.settings.get("fullscreen", False))
        pg.display.set_caption("Pixel Fighter Studio")
        self.ui = UI(self.screen)
        self.ctl = Controls()
        self.dialogs = GamepadDialogs(self.screen, self.ctl)
        self.page, self.mode, self.size, self.opp = "menu", "1v1", 1, "human"
        self.tutorial_page = 0
        self.team = [[0, 0, 0], [0, 0, 0]]
        self.bg, self.floor, self.lib_page = 0, 620, 0
        self.bgs, self.bg_cache, self.thumbs = [], {}, {}
        self.refresh_bgs()
        self.running = True

    # ------------------------------------------------------------ helpers
    def fullscreen(self, on):
        try:
            new_screen = set_display_mode(bool(on))
        except pg.error:
            return False
        self.screen = new_screen
        self.ui.screen = new_screen
        if hasattr(self, "dialogs"):
            self.dialogs.set_screen(new_screen)
        self.settings["fullscreen"] = bool(on)
        return True

    def toggle_fullscreen(self, *_):
        target = not is_fullscreen()
        if self.fullscreen(target):
            save_settings(self.settings)

    def go(self, page):
        self.page = page
        self.ui.focus = 0

    def back(self):
        if self.page in PARENT:
            self.go(PARENT[self.page])

    def open_tutorial(self):
        self.tutorial_page = 0
        self.go("tutorial")

    def refresh_bgs(self):
        self.bgs = sorted(f for f in os.listdir(BGS) if f.lower().endswith(IMG_EXT))

    def thumb(self, name):
        if name not in self.thumbs:
            try:
                img = pg.image.load(os.path.join(CHARS, name, "idle_0.png")).convert_alpha()
                box = img.get_bounding_rect()
                img = img.subsurface(box) if box.w else img
                s = min(44 / img.get_width(), 44 / img.get_height())
                self.thumbs[name] = pg.transform.scale(img, (max(1, int(img.get_width() * s)),
                                                              max(1, int(img.get_height() * s))))
            except (OSError, pg.error, ValueError):
                self.thumbs[name] = None
        return self.thumbs[name]

    def edit(self, folder=None):
        try:
            if folder:
                c = load_char(folder)
            else:
                name = self.dialogs.text_input(T("dlg.new_title"), T("dlg.name"), "My Fighter", 32, "name")
                if not name or not safe(name):
                    return
                size = self.dialogs.text_input(T("ed.anim_size_t"), T("dlg.canvas_prompt"), "32x48", 12)
                if not size:
                    return
                try:
                    w, h = map(int, size.lower().replace(" ", "").split("x"))
                    if not (1 <= w <= 256 and 1 <= h <= 256):
                        raise ValueError("Canvas dimensions must be between 1 and 256 pixels.")
                except (ValueError, TypeError):
                    self.dialogs.message(T("dlg.canvas_size_invalid"), T("dlg.canvas_help"))
                    return
                name = safe(name)
                if name in list_chars() and not self.dialogs.confirm(
                        T("dlg.replace_title"), T("dlg.replace_prompt", n=name)):
                    return
                c = new_char(name, w, h)
                save_char(c)
            self.thumbs.pop(c["name"], None)
            self.ui.focus_visible = False
            Editor(self.ui, c, self.ctl, self.dialogs).run()
            self.screen = self.ui.screen
            self.dialogs.set_screen(self.screen)
            self.settings = load_settings()
            self.thumbs.pop(c["name"], None)
            self.ui.focus_visible = True
        except (ValueError, KeyError, OSError, pg.error, MemoryError) as e:
            self.dialogs.message(T("dlg.error"), T("dlg.open_fail", e=e))

    def copy(self, folder):
        n = 2
        while f"{folder} {n}" in list_chars():
            n += 1
        c = load_char(folder)
        c["name"] = f"{folder} {n}"
        save_char(c)

    def delete(self, folder):
        if self.dialogs.confirm(T("dlg.del_t"), T("dlg.del", n=folder)):
            shutil.rmtree(os.path.join(CHARS, folder), ignore_errors=True)
            self.thumbs.pop(folder, None)

    def add_bg(self):
        path = self.dialogs.file(T("menu.import_bg"), IMG_EXT)
        if path:
            name, ext = os.path.splitext(os.path.basename(path))
            target, n = os.path.join(BGS, name + ext), 2
            while os.path.exists(target):
                target, n = os.path.join(BGS, f"{name}_{n}{ext}"), n + 1
            try:
                shutil.copy(path, target)
                self.refresh_bgs()
                self.bg_cache.clear()
            except OSError as e:
                self.dialogs.message(T("dlg.error"), str(e))

    def export_char(self, folder):
        """Export one complete fighter, including metadata and every animation frame."""
        path = self.dialogs.file(T("lib.export"), (".pfschar",), save=True,
                                 default_name=f"{safe(folder)}.pfschar")
        if not path:
            return
        source = os.path.join(CHARS, folder)
        try:
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=8) as archive:
                for base, _, files in os.walk(source):
                    for filename in files:
                        full = os.path.join(base, filename)
                        rel = os.path.relpath(full, source).replace(os.sep, "/")
                        archive.write(full, rel)
            self.dialogs.message(T("dlg.exported_t"), T("dlg.exported", n=folder))
        except (OSError, zipfile.BadZipFile) as e:
            self.dialogs.message(T("dlg.error"), T("dlg.export_fail", e=e))

    def import_char(self):
        """Safely import a complete .pfschar archive into the character library."""
        path = self.dialogs.file(T("menu.import_char"), (".pfschar", ".zip"))
        if not path:
            return
        created = None
        try:
            with zipfile.ZipFile(path, "r") as archive, tempfile.TemporaryDirectory(prefix="pfs_import_") as temp_dir:
                infos = archive.infolist()
                if not infos or len(infos) > 10000:
                    raise ValueError("The character archive is empty or contains too many files.")
                total_size = sum(info.file_size for info in infos)
                if total_size > 200 * 1024 * 1024:
                    raise ValueError("The character archive is larger than 200 MB.")
                char_files = []
                for info in infos:
                    name = info.filename
                    parts = PurePosixPath(name)
                    raw_parts = name.split("/")
                    if ("\\" in name or "\x00" in name or parts.is_absolute()
                            or any(part in ("..", ".") for part in raw_parts)):
                        raise ValueError("The character archive contains an unsafe file path.")
                    if any(":" in part for part in parts.parts):
                        raise ValueError("The character archive contains an unsafe file path.")
                    mode = (info.external_attr >> 16) & 0o170000
                    if mode == stat.S_IFLNK:
                        raise ValueError("Symbolic links are not allowed in character archives.")
                    if not info.is_dir() and parts.name == "char.json":
                        char_files.append(name)
                if len(char_files) != 1:
                    raise ValueError("The archive must contain exactly one char.json file.")
                meta_path = char_files[0]
                prefix = meta_path[:-len("char.json")]
                archive.extractall(temp_dir)
                source_dir = os.path.join(temp_dir, *PurePosixPath(prefix).parts) if prefix else temp_dir
                with open(os.path.join(source_dir, "char.json"), encoding="utf-8") as fh:
                    meta = json.load(fh)
                if not isinstance(meta, dict) or not isinstance(meta.get("name"), str) or not meta["name"].strip():
                    raise ValueError("The character metadata is missing a valid name.")
                anims = meta.get("anims")
                if not isinstance(anims, dict) or not set(ANIMS).issubset(anims):
                    raise ValueError("The character is missing one or more required animations.")
                for key in ANIMS:
                    anim = anims[key]
                    if not isinstance(anim, dict):
                        raise ValueError(f"Invalid animation data: {key}")
                    count = anim.get("frames")
                    if not isinstance(count, int) or count < 1 or count > 500:
                        raise ValueError(f"Invalid frame count in animation: {key}")
                    if not isinstance(anim.get("hit"), list) or len(anim["hit"]) != count:
                        raise ValueError(f"Invalid hitbox data in animation: {key}")
                    if not isinstance(anim.get("spawn"), list) or len(anim["spawn"]) != count:
                        raise ValueError(f"Invalid projectile data in animation: {key}")
                    for frame_index in range(count):
                        frame_path = os.path.join(source_dir, f"{key}_{frame_index}.png")
                        if not os.path.isfile(frame_path):
                            raise ValueError(f"Missing frame image: {key}_{frame_index}.png")
                        # Load once now so broken image files are rejected during import, not later in a match.
                        pg.image.load(frame_path).convert_alpha()
                base_name = safe(meta["name"])
                chosen_name, suffix = base_name, 2
                while chosen_name in list_chars():
                    chosen_name = f"{base_name} {suffix}"
                    suffix += 1
                meta["name"] = chosen_name
                with open(os.path.join(source_dir, "char.json"), "w", encoding="utf-8") as fh:
                    json.dump(meta, fh, indent=1)
                created = os.path.join(CHARS, chosen_name)
                shutil.copytree(source_dir, created)
                # Final consistency check through the same loader used by the game.
                load_char(chosen_name)
            self.thumbs.pop(chosen_name, None)
            self.dialogs.message(T("dlg.imported_t"), T("dlg.imported", n=chosen_name))
        except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, pg.error) as e:
            if created and os.path.isdir(created):
                shutil.rmtree(created, ignore_errors=True)
            self.dialogs.message(T("dlg.error"), T("dlg.import_fail", e=e))

    def background(self):
        """(surface or None, label). Scaled backgrounds are cached."""
        if not self.bgs:
            return None, T("bg.none")
        name = self.bgs[self.bg % len(self.bgs)]
        if name not in self.bg_cache:
            try:
                img = pg.image.load(os.path.join(BGS, name)).convert()
                s = max(W / img.get_width(), H / img.get_height())  # fill without stretching
                img = pg.transform.smoothscale(img, (int(img.get_width() * s) + 1, int(img.get_height() * s) + 1))
                out = pg.Surface((W, H))
                out.blit(img, img.get_rect(center=(W // 2, H // 2)))
                self.bg_cache[name] = out
            except pg.error:
                self.bg_cache[name] = None
        surf = self.bg_cache[name]
        return surf, name if surf else T("bg.broken", v=name)

    def change(self, attr, d):
        setattr(self, attr, getattr(self, attr) + d)

    def pick(self, i, k, d):
        self.team[i][k] += d

    def cycle(self, attr, options, d):
        setattr(self, attr, options[(options.index(getattr(self, attr)) + d) % len(options)])

    def set_lang(self, d):
        langs = LANGS
        self.settings["lang"] = langs[(langs.index(get_lang()) + d) % len(langs)]
        set_lang(self.settings["lang"])
        save_settings(self.settings)

    def level(self, d):
        self.settings["difficulty"] = LEVELS[(LEVELS.index(self.settings["difficulty"]) + d) % 3]
        save_settings(self.settings)

    def open_select(self, mode):
        self.mode = mode
        self.size = {"2v2": 2, "3v3": 3}.get(mode, 1)
        self.opp = {"cpu": self.settings["difficulty"], "training": "dummy"}.get(mode, "human")
        self.go("select")

    def randomize(self):
        n = len(list_chars())
        if n:
            for i in (0, 1):
                self.team[i] = [random.randrange(n) for _ in range(3)]

    def start(self):
        names = list_chars()
        try:
            chars = [[load_char(names[s % len(names)]) for s in self.team[i][:self.size]] for i in (0, 1)]
        except (ValueError, KeyError, OSError, pg.error) as e:
            self.dialogs.message(T("dlg.error"), T("dlg.damaged", e=e))
            return
        training = self.mode == "training"
        cpu = self.opp if self.opp in LEVELS else None
        labels = (T("m.team1"), T("m.teamcpu") if cpu else T("m.team2"))
        self.ui.focus_visible = True
        if run_match(self.ui, self.ctl, chars, self.floor, self.background()[0], training, cpu, labels) == "quit":
            self.running = False
        self.screen = self.ui.screen
        self.dialogs.set_screen(self.screen)
        self.settings = load_settings()
        self.ui.focus = 0

    # ------------------------------------------------------------ drawing
    def hint(self):
        ui = self.ui
        s = T("hint.pad") if self.ctl.pads else T("hint.kb")
        ui.text(s, (W // 2, 700), (150, 150, 180), center=True)

    def draw(self):
        ui = self.ui
        ui.begin()
        self.screen.fill((18, 21, 35))
        pg.draw.rect(self.screen, (23, 28, 45), (24, 24, W - 48, H - 48), border_radius=18)
        pg.draw.rect(self.screen, (48, 62, 91), (24, 24, W - 48, H - 48), 2, border_radius=18)
        names = list_chars()
        if self.page == "menu":
            ui.text(T("title"), (W // 2, 110), (255, 200, 60), True, True)
            items = [("menu.fight", lambda: self.go("modes")), ("menu.new", self.edit),
                     ("menu.library", lambda: self.go("library")), ("menu.import_bg", self.add_bg),
                     ("menu.import_char", self.import_char), ("menu.tutorial", self.open_tutorial),
                     ("menu.settings", lambda: self.go("settings")),
                     ("menu.quit", lambda: setattr(self, "running", False))]
            for n, (key, fn) in enumerate(items):
                ui.button((430, 164 + n * 51, 420, 44), T(key), fn, mid=True)
            pads = ", ".join(self.ctl.names())
            ui.text(f"{T('controller')}: {pads}" if pads else T("no_controller"), (W // 2, 620),
                    (130, 220, 150) if pads else (150, 150, 180), center=True)
            self.hint()
            return
        if self.page == "modes":
            ui.text(T("modes.title"), (W // 2, 90), (255, 200, 60), True, True)
            lvl = self.settings["difficulty"]
            ui.selector((430, 170, 420, 54), f"{T('mode.cpu')}: {T('diff.' + lvl)}",
                        lambda: self.level(-1), lambda: self.level(1), ok=lambda: self.open_select("cpu"))
            for n, m in enumerate(MODES[1:]):
                ui.button((430, 236 + n * 66, 420, 54), T("mode." + m), lambda m=m: self.open_select(m), mid=True)
            ui.button((20, 660, 160, 44), T("back"), self.back)
            f = min(ui.focus, len(ui.widgets) - 1)
            if f < len(MODES):
                ui.text(T(f"mode.{MODES[f]}.desc"), (W // 2, 580), (255, 230, 120), center=True, mid=True)
            self.hint()
            return
        if self.page == "settings":
            ui.text(T("set.title"), (W // 2, 90), (255, 200, 60), True, True)
            ui.selector((400, 190, 480, 54), T("set.language", v=LANG_NAMES[get_lang()]),
                        lambda: self.set_lang(-1), lambda: self.set_lang(1))
            ui.selector((400, 256, 480, 54), T("set.fullscreen", v=T("on" if self.settings.get("fullscreen") else "off")),
                        self.toggle_fullscreen, self.toggle_fullscreen)
            ui.button((400, 322, 480, 54), T("set.controls"), lambda: self.go("controls"), mid=True)
            ui.button((20, 660, 160, 44), T("back"), self.back)
            self.hint()
            return
        if self.page == "controls":
            ui.text(T("ctl.title"), (W // 2, 70), (255, 200, 60), True, True)
            ui.text(T("ctl.pad_head"), (90, 140), (255, 220, 60), mid=True)
            for n in range(1, 5):
                ui.text(T(f"ctl.pad{n}"), (90, 180 + (n - 1) * 30))
            ui.text(T("ctl.kb_head"), (90, 330), (255, 220, 60), mid=True)
            for n in range(1, 4):
                ui.text(T(f"ctl.kb{n}"), (90, 370 + (n - 1) * 30))
            ui.text(T("ctl.note"), (90, 500), (150, 210, 235))
            ui.text(T("ctl.note2"), (90, 526), (150, 150, 180))
            ui.button((20, 660, 160, 44), T("back"), self.back)
            return
        if self.page == "tutorial":
            page_count = len(TUTORIAL_PAGES)
            self.tutorial_page %= page_count
            title_key, line_keys = TUTORIAL_PAGES[self.tutorial_page]
            ui.text(T("tut.title"), (W // 2, 58), (255, 200, 60), True, True)
            ui.text(T(title_key), (W // 2, 122), (130, 220, 255), center=True, mid=True)
            for n, key in enumerate(line_keys):
                ui.text(T(key), (105, 184 + n * 48), (235, 235, 245))
            ui.text(T("tut.page", n=self.tutorial_page + 1, total=page_count),
                    (W // 2, 570), (150, 150, 180), center=True)
            ui.button((20, 660, 160, 44), T("back"), self.back)
            ui.button((420, 610, 200, 48), T("tut.previous"),
                      lambda: self.change("tutorial_page", -1), mid=True)
            ui.button((660, 610, 200, 48), T("tut.next"),
                      lambda: self.change("tutorial_page", 1), mid=True)
            self.hint()
            return
        if not names:
            ui.text(T("sel.none"), (W // 2, 300), center=True, mid=True)
            ui.button((20, 660, 160, 44), T("back"), self.back)
            return
        if self.page == "library":
            pages = max(1, (len(names) + 9) // 10)
            self.lib_page %= pages
            first = self.lib_page * 10
            for n, name in enumerate(names[first:first + 10]):
                y = 50 + n * 58
                ui.text(name, (240, y + 12), mid=True)
                ui.button((520, y, 125, 46), T("lib.edit"), lambda f=name: self.edit(f))
                ui.button((655, y, 125, 46), T("lib.copy"), lambda f=name: self.copy(f))
                ui.button((790, y, 125, 46), T("lib.export"), lambda f=name: self.export_char(f))
                ui.button((925, y, 125, 46), T("lib.delete"), lambda f=name: self.delete(f))
            if pages > 1:
                ui.button((540, 660, 200, 44), T("lib.next"), lambda: self.change("lib_page", 1))
            ui.button((20, 660, 160, 44), T("back"), self.back)  # last, so focus starts on the list
            return
        # fighter selection
        ui.text(T("sel.title"), (W // 2, 36), (255, 200, 60), center=True, mid=True)
        y = 70
        for i in (0, 1):
            who = T("sel.p1") if i == 0 else (
                T("sel.dummy") if self.mode == "training" else
                T("sel.cpu") if self.opp in LEVELS else T("sel.p2"))
            for k in range(self.size):
                name = names[self.team[i][k] % len(names)]
                tag = who if self.size == 1 else f"{who} - {T('sel.fighter', n=k + 1)}"
                ui.selector((340, y, 600, 42), f"{tag}: {name}",
                            lambda i=i, k=k: self.pick(i, k, -1), lambda i=i, k=k: self.pick(i, k, 1))
                th = self.thumb(name)
                if th:
                    self.screen.blit(th, th.get_rect(midleft=(960, y + 21)))
                y += 48
            y += 6
        if self.mode != "training":
            opp = T("sel.human") if self.opp == "human" else T("sel.cpu_level", v=T("diff." + self.opp))
            ui.selector((340, y, 600, 42), T("sel.opponent", v=opp),
                        lambda: self.cycle("opp", OPPONENTS, -1), lambda: self.cycle("opp", OPPONENTS, 1))
            y += 48
        ui.selector((340, y, 600, 42), T("sel.background", v=self.background()[1]),
                    lambda: self.change("bg", -1), lambda: self.change("bg", 1))
        y += 48
        ui.selector((340, y, 600, 42), T("sel.floor", v=self.floor),
                    lambda: self.change("floor", 10), lambda: self.change("floor", -10))
        y += 54
        ui.button((340, y, 290, 46), T("sel.random"), self.randomize)
        ui.button((650, y, 290, 46), T("sel.go"), self.start, True, mid=True)
        ui.button((20, 660, 160, 44), T("back"), self.back)

    # ------------------------------------------------------------ main loop
    def run(self):
        clock = pg.time.Clock()
        while self.running:
            self.draw()
            self.ui.focus = max(0, min(self.ui.focus, len(self.ui.widgets) - 1))
            pg.display.flip()
            events = pg.event.get()
            navs = self.ctl.feed(events)
            for e in events:
                if e.type == pg.QUIT:
                    self.running = False
                elif e.type == pg.KEYDOWN and e.key == pg.K_F11:
                    self.toggle_fullscreen()
                elif e.type == pg.MOUSEMOTION:
                    self.ui.focus_visible = False
                    self.ui.hover(e.pos)
                elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                    self.ui.click(e.pos)
            for n in navs:
                if n == "back":
                    self.back()
                else:
                    self.ui.nav(n)
            clock.tick(60)
        pg.quit()


if __name__ == "__main__":
    App().run()
