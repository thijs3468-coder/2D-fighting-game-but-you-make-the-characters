from common import *

TOOLS = ["pencil", "eraser", "bucket", "picker", "line", "rect", "ellipse", "hitbox"]
PALETTE = ["#000000", "#ffffff", "#7f7f7f", "#c3c3c3", "#880015", "#ed1c24", "#ff7f27", "#fff200",
           "#22b14c", "#b5e61d", "#00a2e8", "#3f48cc", "#a349a4", "#ffaec9", "#b97a57", "#efe4b0"]
AREA = pg.Rect(160, 50, 860, 540)


def match_mask(surf, color):
    """Masker van pixels met exact deze kleur, inclusief transparantie."""
    px = pg.surfarray.pixels2d(surf)
    same = px == surf.map_rgb(color)
    del px
    helper = pg.Surface(surf.get_size(), pg.SRCALPHA)
    alpha = pg.surfarray.pixels_alpha(helper)
    alpha[:] = same * 255
    del alpha
    return pg.mask.from_surface(helper)


def flood(surf, pos, color):
    old = surf.get_at(pos)
    if old != color:
        match_mask(surf, old).connected_component(pos).to_surface(surf, setcolor=color, unsetcolor=None)


class Editor:
    def __init__(self, ui, c, controls=None, dialogs=None):
        self.ui, self.c, self.controls, self.dialogs = ui, c, controls, dialogs
        self.tool, self.color, self.size = "pencil", pg.Color("#000000"), 1
        self.pad_cursor = [W // 2, H // 2]
        self.pad_previous = {}
        self.pad_mouse_mode = None
        # Start in UI navigation mode. Press L3 to switch the left stick to the
        # drawing cursor; this makes every editor button reachable immediately.
        self.pad_ui_mode = True
        self.filled = self.playing = self.onion = False
        self.grid = self.running = True
        self.undo, self.redo, self.clip = [], [], None
        self.drag = self.base = None
        self.message = T("ed.hint")
        self.select("idle")

    a = property(lambda s: s.c["anims"][s.key])
    f = property(lambda s: s.a["frames"][s.i])

    def select(self, key, i=0):
        self.key, self.i = key, i
        self.fit()

    def fit(self):
        w, h = self.f.get_size()
        self.z = min(AREA.w / w, AREA.h / h) * 0.9
        if self.z >= 1:
            self.z = int(self.z)
        self.ox, self.oy = AREA.centerx - w * self.z / 2, AREA.centery - h * self.z / 2

    def zoom(self, factor, anchor=None):
        old = self.z
        new = max(0.05, min(200, old * factor))
        if abs(new - old) < 1e-6:
            return
        ax, ay = anchor or (AREA.centerx, AREA.centery)
        self.ox = ax - (ax - self.ox) * new / old
        self.oy = ay - (ay - self.oy) * new / old
        self.z = new

    def snapshot(self):
        return self.key, self.i, self.f.copy(), self.a["hit"][self.i]

    def remember(self):
        self.undo = self.undo[-29:] + [self.snapshot()]
        self.redo = []

    def history(self, src, dst):
        if not src:
            return
        key, i, img, hit = src.pop()
        self.key, self.i = key, i
        dst.append(self.snapshot())
        self.a["frames"][i], self.a["hit"][i] = img, hit

    def frame_op(self, op):
        a, i = self.a, self.i
        lists = [a["frames"], a["hit"], a["spawn"]]
        self.undo, self.redo = [], []
        if op in ("new", "dup", "paste"):
            if op == "paste" and self.clip is None:
                return
            img = self.f.copy() if op == "dup" else self.clip.copy() if op == "paste" else blank(*self.f.get_size())
            for lst, v in zip(lists, [img, None, False]):
                lst.insert(i + 1, v)
            self.i += 1
        elif op == "del" and len(a["frames"]) > 1:
            confirm = self.dialogs.confirm(T("ed.del_frame_t"), T("ed.del_frame")) if self.dialogs else False
            if confirm:
                for lst in lists:
                    lst.pop(i)
                self.i = max(0, i - 1)
        elif op in (-1, 1) and 0 <= i + op < len(a["frames"]):
            for lst in lists:
                lst[i], lst[i + op] = lst[i + op], lst[i]
            self.i += op
        elif op == "copy":
            self.clip = self.f.copy()

    def number(self, target, key, label, lo, hi):
        if self.dialogs:
            value = self.dialogs.number(label, T("ed.num_label", l=label, lo=lo, hi=hi),
                                        target[key], lo, hi)
        else:
            value = None
        if value is not None:
            target[key] = value

    def rename(self):
        if not self.dialogs:
            return
        value = self.dialogs.text_input(T("ed.atk_name_t"), T("ed.atk_name"),
                                        self.a["name"], 20, "name")
        if value:
            self.a["name"] = value[:20]

    def pick_color(self):
        if not self.dialogs:
            return
        value = self.dialogs.text_input(T("pad.custom_color"), T("pad.custom_color_help"),
                                        f"{self.color.r:02x}{self.color.g:02x}{self.color.b:02x}", 6)
        if value:
            try:
                color = pg.Color("#" + value)
                self.color = color
            except ValueError:
                self.message = "Invalid HEX color. Use a value such as #ff8800."

    def replace_color(self):
        old = self.color
        self.pick_color()
        if old != self.color:
            self.remember()
            match_mask(self.f, old).to_surface(self.f, setcolor=self.color, unsetcolor=None)

    def mirror(self, x, y):
        self.remember()
        self.a["frames"][self.i] = pg.transform.flip(self.f, x, y)

    def resize(self):
        w, h = self.f.get_size()
        v = self.dialogs.text_input(T("ed.anim_size_t"), T("ed.anim_size"), f"{w}x{h}", 12) if self.dialogs else None
        if not v:
            return
        try:
            nw, nh = map(int, v.lower().split("x"))
            frames = []
            for old in self.a["frames"]:
                s = blank(nw, nh)
                s.blit(old, ((nw - w) // 2, nh - h))  # pixels blijven gelijk, onderkant uitgelijnd
                frames.append(s)
        except (ValueError, pg.error, MemoryError):
            self.message = T("ed.bad_size")
            return
        self.a["frames"] = frames
        self.a["hit"] = [None] * len(frames)
        self.undo, self.redo = [], []
        self.fit()

    def import_png(self):
        path = self.dialogs.file(T("ed.import"), (".png", ".jpg", ".jpeg", ".bmp")) if self.dialogs else None
        if not path:
            return
        try:
            img = pg.image.load(path).convert_alpha()
        except pg.error as e:
            self.message = T("ed.import_fail", e=e)
            return
        self.frame_op("new")
        self.a["frames"][self.i] = img
        self.fit()

    def export(self):
        path = self.dialogs.file(T("ed.export"), (".png",), save=True,
                                 default_name=f"{self.c['name']}_{self.key}.png") if self.dialogs else None
        if path:
            w = sum(f.get_width() for f in self.a["frames"])
            sheet = blank(w, max(f.get_height() for f in self.a["frames"]))
            x = 0
            for f in self.a["frames"]:
                sheet.blit(f, (x, 0))
                x += f.get_width()
            pg.image.save(sheet, path)

    def toggle_fullscreen(self):
        fullscreen = not is_fullscreen()
        try:
            self.ui.screen = set_display_mode(fullscreen)
            if self.dialogs:
                self.dialogs.set_screen(self.ui.screen)
            save_settings({**load_settings(), "fullscreen": fullscreen})
        except pg.error:
            self.message = T("dlg.error")

    def save(self):
        try:
            save_char(self.c)
            self.message = T("ed.saved", n=self.c["name"])
        except (OSError, ValueError, pg.error) as e:
            self.message = T("ed.save_fail", e=e)
            if self.dialogs:
                self.dialogs.message(T("dlg.error"), self.message)

    def close(self):
        if self.dialogs:
            answer = self.dialogs.confirm(T("ed.close_t"),
                                          T("ed.close_q") + "\n\nYES = save and exit. NO = exit without saving.",
                                          cancel_on_back=True)
            if answer is None:
                return
            if answer:
                self.save()
            self.running = False

    def pixel(self, pos):
        return int((pos[0] - self.ox) // self.z), int((pos[1] - self.oy) // self.z)

    def paint(self, start, end):
        t = self.tool
        col = (0, 0, 0, 0) if t == "eraser" else self.color
        if t in ("pencil", "eraser"):
            n = max(abs(end[0] - start[0]), abs(end[1] - start[1]), 1)
            for k in range(n + 1):
                x = round(start[0] + (end[0] - start[0]) * k / n)
                y = round(start[1] + (end[1] - start[1]) * k / n)
                self.f.fill(col, (x - self.size // 2, y - self.size // 2, self.size, self.size))
            return
        box = pg.Rect(min(start[0], end[0]), min(start[1], end[1]),
                      abs(end[0] - start[0]) + 1, abs(end[1] - start[1]) + 1)
        if t == "hitbox":
            self.a["hit"][self.i] = list(box)
            return
        img = self.base.copy()
        width = 0 if self.filled else self.size
        if t == "line":
            pg.draw.line(img, col, start, end, self.size)
        elif t == "rect":
            pg.draw.rect(img, col, box, width)
        else:
            pg.draw.ellipse(img, col, box, width)
        self.a["frames"][self.i] = img

    def event(self, e):
        if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            if self.ui.click(e.pos) or not AREA.collidepoint(e.pos):
                return
            p = self.pixel(e.pos)
            inside = self.f.get_rect().collidepoint(p)
            if self.tool == "picker":
                if inside:
                    self.color = self.f.get_at(p)
                return
            if self.tool == "hitbox" and self.key not in MOVES:
                self.message = T("ed.hit_only")
                return
            self.remember()
            if self.tool == "bucket":
                if inside:
                    flood(self.f, p, self.color)
                return
            self.drag, self.base = (p, p), self.f.copy()
            self.paint(p, p)
        elif e.type == pg.MOUSEBUTTONDOWN and e.button == 3 and self.tool == "hitbox":
            self.remember()
            self.a["hit"][self.i] = None
        elif e.type == pg.MOUSEMOTION and self.drag:
            p = self.pixel(e.pos)
            start = self.drag[1] if self.tool in ("pencil", "eraser") else self.drag[0]
            self.paint(start, p)
            self.drag = (self.drag[0], p)
        elif e.type == pg.MOUSEMOTION and e.buttons[1]:
            self.ox += e.rel[0]
            self.oy += e.rel[1]
        elif e.type == pg.MOUSEBUTTONUP and e.button == 1:
            self.drag = None
        elif e.type == pg.MOUSEWHEEL:
            mx, my = pg.mouse.get_pos()
            self.zoom(1.25 ** e.y, (mx, my))
        elif e.type == pg.KEYDOWN:
            if e.key == pg.K_F11:
                self.toggle_fullscreen()
            elif e.mod & pg.KMOD_CTRL and e.key == pg.K_z:
                self.history(self.undo, self.redo)
            elif e.mod & pg.KMOD_CTRL and e.key == pg.K_y:
                self.history(self.redo, self.undo)
            elif e.mod & pg.KMOD_CTRL and e.key == pg.K_s:
                self.save()
            elif e.unicode == "[":
                self.size = max(1, self.size - 1)
            elif e.unicode == "]":
                self.size += 1
            elif e.key == pg.K_ESCAPE:
                self.close()

    def view(self, img, alpha=255):
        z = self.z
        x0, y0 = max(0, int((AREA.x - self.ox) / z)), max(0, int((AREA.y - self.oy) / z))
        x1 = min(img.get_width(), int((AREA.right - self.ox) / z) + 1)
        y1 = min(img.get_height(), int((AREA.bottom - self.oy) / z) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        part = pg.transform.scale(img.subsurface((x0, y0, x1 - x0, y1 - y0)),
                                  (max(1, round((x1 - x0) * z)), max(1, round((y1 - y0) * z))))
        part.set_alpha(alpha)
        self.ui.screen.blit(part, (self.ox + x0 * z, self.oy + y0 * z))

    def toggle_pad_mode(self):
        """Switch between controller-friendly UI focus and drawing cursor mode."""
        self.pad_ui_mode = not self.pad_ui_mode
        self.ui.focus_visible = self.pad_ui_mode
        if self.pad_ui_mode:
            self.pad_mouse_mode = None
        else:
            self.pad_cursor = [AREA.centerx, AREA.centery]
            self.pad_mouse_mode = None

    def draw(self, tick):
        ui, sc, a = self.ui, self.ui.screen, self.a
        sc.fill((18, 21, 35))
        pg.draw.rect(sc, (27, 33, 51), (4, 4, 145, 710), border_radius=12)
        pg.draw.rect(sc, (27, 33, 51), (150, 4, 875, 710), border_radius=12)
        pg.draw.rect(sc, (27, 33, 51), (1025, 4, 250, 710), border_radius=12)
        sc.set_clip(AREA)
        w, h = self.f.get_size()
        bounds = pg.Rect(self.ox, self.oy, w * self.z, h * self.z)
        pg.draw.rect(sc, (105, 105, 115), bounds)
        show = (tick // a["dur"]) % len(a["frames"]) if self.playing else self.i
        if self.onion and not self.playing and self.i:
            self.view(a["frames"][self.i - 1], 70)
        self.view(a["frames"][show])
        if self.grid and self.z >= 6:
            for x in range(w + 1):
                pg.draw.line(sc, (70, 70, 80), (self.ox + x * self.z, bounds.y), (self.ox + x * self.z, bounds.bottom))
            for y in range(h + 1):
                pg.draw.line(sc, (70, 70, 80), (bounds.x, self.oy + y * self.z), (bounds.right, self.oy + y * self.z))
        if a["hit"][show]:
            x, y, hw, hh = a["hit"][show]
            pg.draw.rect(sc, (255, 40, 40), (self.ox + x * self.z, self.oy + y * self.z, hw * self.z, hh * self.z), 2)
        sc.set_clip(None)
        ui.begin()
        ui.button((10, 10, 140, 28), T("ed.draw_mode") if self.pad_ui_mode else T("ed.ui_mode"),
                  self.toggle_pad_mode, active=not self.pad_ui_mode)
        for n, col in enumerate(PALETTE):
            r = pg.Rect(160 + n * 30, 10, 28, 28)
            pg.draw.rect(sc, col, r)
            widget_index = len(ui.widgets)
            ui.add(r, lambda c=col: setattr(self, "color", pg.Color(c)))
            if ui.focus_visible and ui.focus == widget_index:
                pg.draw.rect(sc, (255, 215, 112), r.inflate(7, 7), 2, border_radius=5)
        pg.draw.rect(sc, self.color, (650, 10, 40, 28))
        ui.button((695, 10, 110, 28), T("ed.color"), self.pick_color)
        ui.button((810, 10, 140, 28), T("ed.replace"), self.replace_color)
        ui.text(T("ed.brush", w=w, h=h, s=self.size), (960, 16))
        fullscreen_on = is_fullscreen()
        ui.selector((1030, 10, 240, 28),
                    T("set.fullscreen", v=T("on" if fullscreen_on else "off")),
                    self.toggle_fullscreen, self.toggle_fullscreen, mid=False)
        for n, t in enumerate(TOOLS):
            ui.button((10, 50 + n * 30, 140, 27), T("tool." + t), lambda t=t: setattr(self, "tool", t), self.tool == t)
        extra = [(T("ed.filled"), lambda: setattr(self, "filled", not self.filled), self.filled),
                 (T("ed.grid"), lambda: setattr(self, "grid", not self.grid), self.grid),
                 (T("ed.onion"), lambda: setattr(self, "onion", not self.onion), self.onion),
                 (T("ed.mirror_h"), lambda: self.mirror(True, False), False),
                 (T("ed.mirror_v"), lambda: self.mirror(False, True), False),
                 (T("ed.canvas"), self.resize, False), (T("ed.import"), self.import_png, False),
                 (T("ed.export"), self.export, False)]
        for n, (label, fn, on) in enumerate(extra):
            ui.button((10, 295 + n * 28, 140, 25), label, fn, on)
        for n, (k, label) in enumerate([("hp", T("ed.hp")), ("speed", T("ed.speed")), ("jump", T("ed.jump")), ("height", T("ed.height"))]):
            ui.button((10, 525 + n * 26, 140, 24), f"{label}: {self.c[k]}",
                      lambda k=k, label=label: self.number(self.c, k, label, 1, 999))
        ui.button((10, 640, 140, 68), T("ed.save"), self.save, True)
        for n, k in enumerate(ANIMS):
            label = anim_label(self.c, k)
            ui.button((1030 + (n % 2) * 122, 50 + (n // 2) * 30, 118, 27), label[:13],
                      lambda k=k: self.select(k), self.key == k)
        if self.key in MOVES:
            ui.button((1030, 265, 240, 24), T("ed.rename"), self.rename)
            props = [("dmg", T("ed.dmg"), 0, 999), ("kb", T("ed.kb"), 0, 60), ("stun", T("ed.stun"), 0, 180),
                     ("lunge", T("ed.lunge"), -30, 30), ("cooldown", T("ed.cooldown"), 0, 600),
                     ("pspeed", T("ed.pspeed"), 0, 40), ("pvy", T("ed.pvy"), -30, 30),
                     ("plife", T("ed.plife"), 1, 600)]
            for n, (k, label, lo, hi) in enumerate(props):
                ui.button((1030, 293 + n * 28, 240, 24), f"{label}: {a[k]}",
                          lambda k=k, label=label, lo=lo, hi=hi: self.number(a, k, label, lo, hi))
            ui.button((1030, 525, 240, 28), T("ed.spawn"),
                      lambda: a["spawn"].__setitem__(self.i, not a["spawn"][self.i]), a["spawn"][self.i])
        ui.button((1030, 596, 112, 28), T("ed.undo"), lambda: self.history(self.undo, self.redo))
        ui.button((1150, 596, 120, 28), T("ed.redo"), lambda: self.history(self.redo, self.undo))
        ui.button((1030, 670, 240, 38), T("ed.close"), self.close)
        first = max(0, self.i - 5)
        for n, frame in enumerate(a["frames"][first:first + 11]):
            idx = first + n
            r = pg.Rect(160 + n * 78, 632, 72, 72)
            ui.button(r, "", lambda idx=idx: setattr(self, "i", idx), idx == self.i)
            s = min(64 / frame.get_width(), 64 / frame.get_height())
            thumb = pg.transform.scale(frame, (max(1, int(frame.get_width() * s)), max(1, int(frame.get_height() * s))))
            sc.blit(thumb, thumb.get_rect(center=r.center))
            ui.text(f"{idx + 1}{'*' if a['spawn'][idx] else ''}", (r.x + 4, r.y + 3))
        ops = [(T("ed.frame_new"), "new"), (T("ed.frame_dup"), "dup"), (T("ed.frame_del"), "del"), ("<", -1), (">", 1),
               (T("ed.copy"), "copy"), (T("ed.paste"), "paste")]
        for n, (label, op) in enumerate(ops):
            ui.button((160 + n * 95, 596, 90, 28), label, lambda op=op: self.frame_op(op))
        ui.button((825, 596, 70, 28), T("ed.play"), lambda: setattr(self, "playing", not self.playing), self.playing)
        ui.button((900, 596, 120, 28), T("ed.duration", v=a["dur"]), lambda: self.number(a, "dur", T("ed.ticks"), 1, 60))
        ui.text(self.message, (170, 57), (255, 230, 120))
        if self.controls and self.controls.first_pad:
            mode_hint = "UI MODE: stick/D-pad navigate | A select | X next | Y previous | choose DRAW MODE to draw" if self.pad_ui_mode else "DRAW MODE: stick/D-pad move cursor | A draw/select | X or L3 returns to UI | Y redo"
            ui.text(mode_hint + " | B back | LB/RB frames | R3 zoom | Start preview",
                    (170, 39), (145, 210, 235))
            cx, cy = map(int, self.pad_cursor)
            pg.draw.circle(sc, (255, 235, 90), (cx, cy), 9, 2)
            pg.draw.line(sc, (255, 235, 90), (cx - 13, cy), (cx + 13, cy), 1)
            pg.draw.line(sc, (255, 235, 90), (cx, cy - 13), (cx, cy + 13), 1)

    def _pad_edge(self, pad, name, down):
        """True only on the frame a controller button/trigger becomes pressed."""
        old = self.pad_previous.get(name, False)
        self.pad_previous[name] = bool(down)
        return bool(down) and not old

    def controller_frame(self, navs):
        """Controller operation without requiring a mouse or physical keyboard.

        UI mode is the default: left stick/D-pad navigate controls, A activates,
        X/Y move focus through every widget. Press L3 to switch to drawing mode,
        where the left stick is a virtual mouse and A draws/selects.
        """
        pad = self.controls.first_pad if self.controls else None
        if pad is None:
            if self.pad_mouse_mode == "canvas":
                pos = tuple(map(int, self.pad_cursor))
                self.event(pg.event.Event(pg.MOUSEBUTTONUP, {"pos": pos, "button": 1}))
            self.pad_previous.clear()
            self.pad_mouse_mode = None
            return

        # D-pad/stick movement and the A/X/Y focus controls work in UI mode.
        if self.pad_ui_mode:
            self.ui.focus_visible = True
            for action in navs:
                if action in ("up", "down", "left", "right", "next", "previous"):
                    self.ui.nav(action)
        else:
            # In drawing mode both sticks and the D-pad can move the virtual cursor.
            lx, ly = pad.pointer_axes()
            dx = int(round(lx * 13)) if abs(lx) > 0.13 else 0
            dy = int(round(ly * 13)) if abs(ly) > 0.13 else 0
            for action in navs:
                if action == "left": dx -= 12
                elif action == "right": dx += 12
                elif action == "up": dy -= 12
                elif action == "down": dy += 12
            if dx or dy:
                self.pad_cursor[0] = max(0, min(W - 1, self.pad_cursor[0] + dx))
                self.pad_cursor[1] = max(0, min(H - 1, self.pad_cursor[1] + dy))
                self.ui.focus_visible = False

        # Right stick pans the canvas in either mode.
        rx, ry = pad.pan_axes()
        if abs(rx) > 0.18 or abs(ry) > 0.18:
            self.ox -= int(round(rx * 9))
            self.oy -= int(round(ry * 9))

        # A selects a focused widget in UI mode, or draws/uses the virtual cursor.
        a_down = pad.button("A")
        if self._pad_edge(pad, "A", a_down):
            if self.pad_ui_mode:
                self.ui.nav("ok")
                self.pad_mouse_mode = "ui"
            else:
                pos = tuple(map(int, self.pad_cursor))
                over_widget = any(widget["rect"].collidepoint(pos) for widget in self.ui.widgets)
                on_canvas = AREA.collidepoint(pos)
                self.event(pg.event.Event(pg.MOUSEBUTTONDOWN, {"pos": pos, "button": 1}))
                self.pad_mouse_mode = "ui" if over_widget else "canvas" if on_canvas else None
        elif a_down and not self.pad_ui_mode and self.pad_mouse_mode == "canvas":
            pos = tuple(map(int, self.pad_cursor))
            self.event(pg.event.Event(pg.MOUSEMOTION, {"pos": pos, "rel": (0, 0), "buttons": (1, 0, 0)}))
        if not a_down and self.pad_mouse_mode == "canvas":
            pos = tuple(map(int, self.pad_cursor))
            self.event(pg.event.Event(pg.MOUSEBUTTONUP, {"pos": pos, "button": 1}))
            self.pad_mouse_mode = None
        elif not a_down and self.pad_mouse_mode == "ui":
            self.pad_mouse_mode = None

        # Track these edges in both modes so a button held during a mode switch
        # cannot unexpectedly switch modes twice.
        x_pressed = self._pad_edge(pad, "X", pad.button("X"))
        y_pressed = self._pad_edge(pad, "Y", pad.button("Y"))

        # L3 switches between full UI navigation and the drawing cursor.
        if self._pad_edge(pad, "LEFTSTICK", pad.button("LEFTSTICK")):
            self.toggle_pad_mode()

        # In drawing mode X is an always-available escape back to UI controls;
        # Y redoes. Undo/redo are also visible UI buttons, so no button combo
        # is required to access the history tools.
        if not self.pad_ui_mode:
            if x_pressed:
                self.toggle_pad_mode()
            if y_pressed:
                self.history(self.redo, self.undo)
        if self._pad_edge(pad, "B", pad.button("B")):
            self.close()
        if self._pad_edge(pad, "LEFTSHOULDER", pad.button("LEFTSHOULDER")):
            self.select(self.key, max(0, self.i - 1))
        if self._pad_edge(pad, "RIGHTSHOULDER", pad.button("RIGHTSHOULDER")):
            self.select(self.key, min(len(self.a["frames"]) - 1, self.i + 1))
        if self._pad_edge(pad, "START", pad.button("START")):
            self.playing = not self.playing
        if self._pad_edge(pad, "TRIGGERLEFT", pad.axis("TRIGGERLEFT") > 0.55):
            self.size = max(1, self.size - 1)
        if self._pad_edge(pad, "TRIGGERRIGHT", pad.axis("TRIGGERRIGHT") > 0.55):
            self.size = min(64, self.size + 1)
        if self._pad_edge(pad, "RIGHTSTICK", pad.button("RIGHTSTICK")):
            self.zoom(1.2, tuple(map(int, self.pad_cursor)))
        if self._pad_edge(pad, "BACK", pad.button("BACK")) and self.tool == "hitbox":
            pos = tuple(map(int, self.pad_cursor))
            self.event(pg.event.Event(pg.MOUSEBUTTONDOWN, {"pos": pos, "button": 3}))

    def run(self):
        self.ui.focus = 0  # Put the always-visible controller mode switch first.
        self.ui.focus_visible = True
        clock, tick = pg.time.Clock(), 0
        while self.running:
            self.draw(tick)
            pg.display.flip()
            events = pg.event.get()
            navs = self.controls.feed(events, stick_nav=self.pad_ui_mode) if self.controls else []
            for e in events:
                if e.type == pg.QUIT:
                    self.close()
                else:
                    self.event(e)
            self.controller_frame(navs)
            tick += 1
            clock.tick(60)
