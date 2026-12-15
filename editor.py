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
    def __init__(self, ui, c):
        self.ui, self.c = ui, c
        self.tool, self.color, self.size = "pencil", pg.Color("#000000"), 1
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
            if ask(messagebox.askyesno, T("ed.del_frame_t"), T("ed.del_frame")):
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
        v = ask(simpledialog.askinteger, label, T("ed.num_label", l=label, lo=lo, hi=hi),
                initialvalue=target[key], minvalue=lo, maxvalue=hi)
        if v is not None:
            target[key] = v

    def rename(self):
        v = ask(simpledialog.askstring, T("ed.atk_name_t"), T("ed.atk_name"), initialvalue=self.a["name"])
        if v:
            self.a["name"] = v[:20]

    def pick_color(self):
        v = ask(colorchooser.askcolor, color=self.color[:3])[0]
        if v:
            self.color = pg.Color(*map(int, v))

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
        v = ask(simpledialog.askstring, T("ed.anim_size_t"), T("ed.anim_size"), initialvalue=f"{w}x{h}")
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
        path = ask(filedialog.askopenfilename, filetypes=[(T("dlg.images"), "*.png *.jpg *.jpeg *.bmp")])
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
        path = ask(filedialog.asksaveasfilename, defaultextension=".png", filetypes=[(T("ed.png"), "*.png")])
        if path:
            w = sum(f.get_width() for f in self.a["frames"])
            sheet = blank(w, max(f.get_height() for f in self.a["frames"]))
            x = 0
            for f in self.a["frames"]:
                sheet.blit(f, (x, 0))
                x += f.get_width()
            pg.image.save(sheet, path)

    def save(self):
        try:
            save_char(self.c)
            self.message = T("ed.saved", n=self.c["name"])
        except (OSError, pg.error) as e:
            self.message = T("ed.save_fail", e=e)
            ask(messagebox.showerror, T("dlg.error"), self.message)

    def close(self):
        answer = ask(messagebox.askyesnocancel, T("ed.close_t"), T("ed.close_q"))
        if answer:
            self.save()
        if answer is not None:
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
            z = self.z * (1.25 ** e.y)
            if e.y > 0 and z < self.z + 1 and z >= 1:
                z = self.z + 1
            z = max(0.05, min(200, int(z) if z >= 1 else z))
            self.ox, self.oy = mx - (mx - self.ox) * z / self.z, my - (my - self.oy) * z / self.z
            self.z = z
        elif e.type == pg.KEYDOWN:
            if e.mod & pg.KMOD_CTRL and e.key == pg.K_z:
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

    def draw(self, tick):
        ui, sc, a = self.ui, self.ui.screen, self.a
        sc.fill((28, 28, 42))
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
        for n, col in enumerate(PALETTE):
            r = pg.Rect(160 + n * 30, 10, 28, 28)
            pg.draw.rect(sc, col, r)
            ui.add(r, lambda c=col: setattr(self, "color", pg.Color(c)))
        pg.draw.rect(sc, self.color, (650, 10, 40, 28))
        ui.button((695, 10, 110, 28), T("ed.color"), self.pick_color)
        ui.button((810, 10, 140, 28), T("ed.replace"), self.replace_color)
        ui.text(T("ed.brush", w=w, h=h, s=self.size), (960, 16))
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

    def run(self):
        self.ui.focus_visible = False
        clock, tick = pg.time.Clock(), 0
        while self.running:
            self.draw(tick)
            pg.display.flip()
            for e in pg.event.get():
                if e.type == pg.QUIT:
                    self.close()
                else:
                    self.event(e)
            tick += 1
            clock.tick(60)
