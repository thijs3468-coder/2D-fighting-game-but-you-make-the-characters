"""In-game dialog tools that can be operated entirely with a controller.

No OS dialogs are opened: names use an on-screen keyboard and file operations use
an in-game file browser. A mouse remains optional, but is never required.
"""

import os
import string

from common import UI, W, H, ROOT, pg, T, PALETTE

_PENDING = object()


class GamepadDialogs:
    def __init__(self, screen, controls):
        self.screen = screen
        self.controls = controls
        self.last_dir = os.path.abspath(ROOT)
        self._quit_requested = False

    def set_screen(self, screen):
        self.screen = screen

    def _base(self, ui, title, subtitle=""):
        sc = self.screen
        sc.fill((17, 20, 33))
        pg.draw.rect(sc, (25, 30, 48), (70, 50, W - 140, H - 100), border_radius=20)
        pg.draw.rect(sc, (75, 91, 124), (70, 50, W - 140, H - 100), 2, border_radius=20)
        ui.text(title, (W // 2, 88), (255, 207, 100), big=True, center=True)
        if subtitle:
            ui.text(subtitle, (W // 2, 145), (177, 195, 220), mid=True, center=True)

    def _loop(self, title, subtitle, draw_widgets, on_back=None, key_handler=None):
        """Run one modal page; callbacks set state['result'] to finish it."""
        ui = UI(self.screen)
        ui.focus = 0
        state = {"result": _PENDING}
        clock = pg.time.Clock()
        while state["result"] is _PENDING:
            ui.begin()
            self._base(ui, title, subtitle)
            draw_widgets(ui, state)
            pg.display.flip()
            events = pg.event.get()
            navs = self.controls.feed(events) if self.controls else []
            for event in events:
                if event.type == pg.QUIT:
                    self._quit_requested = True
                    state["result"] = None
                    break
                if event.type == pg.KEYDOWN and key_handler:
                    key_handler(event, state)
                if event.type == pg.MOUSEMOTION:
                    ui.hover(event.pos)
                elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                    ui.click(event.pos)
            if state["result"] is not _PENDING:
                break
            for action in navs:
                if action == "back":
                    if on_back:
                        on_back(state)
                    else:
                        state["result"] = None
                elif action in ("ok", "start"):
                    ui.nav(action)
                else:
                    ui.nav(action)
                if state["result"] is not _PENDING:
                    break
            clock.tick(60)
        if self._quit_requested:
            try:
                pg.event.post(pg.event.Event(pg.QUIT))
            except pg.error:
                pass
            self._quit_requested = False
        return state["result"]

    def message(self, title, message):
        lines = self._wrap(str(message), 68)
        def draw(ui, state):
            y = 265 - max(0, len(lines) - 1) * 13
            for line in lines:
                ui.text(line, (W // 2, y), (228, 235, 247), center=True, mid=True)
                y += 30
            ui.button((W // 2 - 115, 565, 230, 52), T("pad.ok"), lambda: state.update(result=True), True, mid=True)
        self._loop(title, T("pad.message"), draw, lambda st: st.update(result=True))

    @staticmethod
    def _wrap(value, width):
        words = str(value).split()
        lines, line = [], ""
        for word in words:
            candidate = (line + " " + word).strip()
            if len(candidate) > width and line:
                lines.append(line)
                line = word
            else:
                line = candidate
        if line:
            lines.append(line)
        return lines or [""]

    def confirm(self, title, message, yes="YES", no="NO", default=False, cancel_on_back=False):
        result = {"value": bool(default)}
        lines = self._wrap(message, 70)
        def draw(ui, state):
            y = 265 - max(0, len(lines) - 1) * 12
            for line in lines:
                ui.text(line, (W // 2, y), (228, 235, 247), center=True, mid=True)
                y += 29
            ui.button((W // 2 - 240, 545, 220, 54), yes,
                      lambda: state.update(result=True), result["value"], mid=True)
            ui.button((W // 2 + 20, 545, 220, 54), no,
                      lambda: state.update(result=False), not result["value"], mid=True)
        answer = self._loop(title, T("pad.confirm"), draw,
                            lambda st: st.update(result=None if cancel_on_back else False))
        return None if answer is None else bool(answer)

    def text_input(self, title, prompt, default="", max_length=32, allowed=None):
        value = [str(default)[:max_length]]
        # A compact virtual keyboard: letters, digits and common filename characters.
        rows = [list("qwertyuiop"), list("asdfghjkl"), list("zxcvbnm-_."),
                list("1234567890")]
        if allowed == "number":
            rows = [list("1234567890"), list("-.")]
        elif allowed == "name":
            rows = [list("qwertyuiop"), list("asdfghjkl"), list("zxcvbnm"),
                    list("1234567890"), list("-_. ")]
        def add(char):
            if len(value[0]) < max_length:
                value[0] += char
        def handle_key(event, state):
            if event.key == pg.K_BACKSPACE:
                value[0] = value[0][:-1]
            elif event.key in (pg.K_RETURN, pg.K_KP_ENTER):
                state["result"] = value[0]
            elif event.key == pg.K_ESCAPE:
                state["result"] = None
            elif event.unicode and event.unicode.isprintable() and len(value[0]) < max_length:
                char = event.unicode
                if allowed == "number" and char not in "0123456789.-":
                    return
                if allowed == "name" and not (char.isalnum() or char in " -_."):
                    return
                if allowed not in ("number", "name") and not (char.isalnum() or char in " -_."):
                    return
                value[0] += char

        def draw(ui, state):
            ui.text(prompt, (W // 2, 183), (220, 229, 244), center=True, mid=True)
            preview = value[0] if len(value[0]) <= 52 else "…" + value[0][-51:]
            pg.draw.rect(self.screen, (12, 16, 27), (180, 205, 920, 44), border_radius=8)
            pg.draw.rect(self.screen, (90, 112, 149), (180, 205, 920, 44), 2, border_radius=8)
            ui.text(preview + "_", (198, 216), (255, 224, 145), mid=True)
            y0 = 272
            for row_i, row in enumerate(rows):
                width = len(row) * 72 + (len(row) - 1) * 8
                x0 = (W - width) // 2
                for col_i, char in enumerate(row):
                    rect = (x0 + col_i * 80, y0 + row_i * 54, 72, 44)
                    ui.button(rect, T("pad.space") if char == " " else char.upper(), lambda c=char: add(c), mid=True)
            controls_y = y0 + len(rows) * 54 + 8
            control_defs = [
                (T("pad.space"), lambda: add(" "), 130),
                (T("pad.delete"), lambda: value.__setitem__(0, value[0][:-1]), 150),
                (T("pad.clear"), lambda: value.__setitem__(0, ""), 130),
            ]
            total = sum(w for _, _, w in control_defs) + 22 * (len(control_defs) - 1)
            x = (W - total) // 2
            for label, fn, width in control_defs:
                ui.button((x, controls_y, width, 42), label, fn)
                x += width + 22
            ui.button((350, 600, 220, 50), T("pad.cancel"), lambda: state.update(result=None), mid=True)
            ui.button((710, 600, 220, 50), T("pad.done"), lambda: state.update(result=value[0]), True, mid=True)
        return self._loop(title, T("pad.type"), draw, key_handler=handle_key)


    def color_picker(self, title, initial, palette=None):
        """Show the character-maker palette with a large live colour preview.

        Every swatch is a normal focusable UI widget, so the picker works with
        controller navigation as well as a mouse. The chosen value is returned
        only after the player presses Done; Back/Escape leaves it unchanged.
        """
        colors = list(palette or PALETTE)
        selected = [pg.Color(initial)]

        def pick(value):
            selected[0] = pg.Color(value)

        def choose_custom():
            current_hex = f"{selected[0].r:02x}{selected[0].g:02x}{selected[0].b:02x}"
            value = self.text_input(T("pad.custom_color"), T("pad.custom_color_help"),
                                    current_hex, 6)
            if value and len(value) == 6:
                try:
                    selected[0] = pg.Color("#" + value)
                except ValueError:
                    self.message(T("dlg.error"), T("pad.invalid_color"))

        def draw(ui, state):
            ui.text(T("pad.color_hint"), (W // 2, 184),
                    (205, 218, 237), center=True, mid=True)

            # Palette swatches match the 16 colours shown in the character editor.
            cols, sw, sh, gap = 4, 142, 65, 16
            x0, y0 = 155, 232
            for index, value in enumerate(colors):
                row, col = divmod(index, cols)
                rect = pg.Rect(x0 + col * (sw + gap), y0 + row * (sh + 16), sw, sh)
                widget_index = len(ui.widgets)
                ui.add(rect, lambda c=value: pick(c))
                pg.draw.rect(self.screen, value, rect, border_radius=8)
                is_selected = pg.Color(value) == selected[0]
                border = (255, 215, 112) if is_selected else (110, 128, 160)
                pg.draw.rect(self.screen, border, rect, 3 if is_selected else 1, border_radius=8)
                if ui.focus_visible and ui.focus == widget_index:
                    pg.draw.rect(self.screen, (255, 255, 255), rect.inflate(8, 8), 2, border_radius=10)
                # Print the hex value beneath the chip so similar colours are easy to tell apart.
                ui.text(value.upper(), (rect.centerx, rect.bottom + 5),
                        (220, 228, 240), center=True)

            preview = pg.Rect(825, 254, 270, 190)
            pg.draw.rect(self.screen, (10, 14, 24), preview.inflate(18, 18), border_radius=14)
            pg.draw.rect(self.screen, selected[0], preview, border_radius=10)
            pg.draw.rect(self.screen, (215, 224, 240), preview, 2, border_radius=10)
            hex_value = "#{:02X}{:02X}{:02X}".format(selected[0].r, selected[0].g, selected[0].b)
            ui.text(T("pad.color_selected"), (960, 482),
                    (200, 213, 233), center=True, mid=True)
            ui.text(hex_value, (960, 518), (255, 220, 125), center=True, mid=True)
            ui.button((825, 550, 270, 42), T("pad.color_custom"), choose_custom, mid=True)
            ui.button((340, 620, 220, 48), T("pad.color_cancel"),
                      lambda: state.update(result=None), mid=True)
            ui.button((710, 620, 220, 48), T("pad.color_done"),
                      lambda: state.update(result=selected[0].copy()), True, mid=True)

        return self._loop(title, T("pad.color_picker_subtitle"), draw)

    def number(self, title, prompt, initial, minimum, maximum):
        text = self.text_input(title, f"{prompt}  ({minimum} to {maximum})", str(initial), 12, "number")
        if text is None or not text.strip():
            return None
        try:
            return max(minimum, min(maximum, int(float(text))))
        except ValueError:
            self.message(T("pad.invalid_number"), T("pad.invalid_number_help"))
            return None

    def file(self, title, extensions, save=False, default_name=""):
        """Controller-operated browser. Returns a selected path, or None on cancel."""
        extensions = tuple(ext.lower() if ext.startswith(".") else "." + ext.lower()
                           for ext in (extensions or ()))
        current = self.last_dir if os.path.isdir(self.last_dir) else os.path.abspath(ROOT)
        page = [0]
        result = {"value": None}
        drive_mode = [False]

        def get_entries():
            if drive_mode[0]:
                if os.name == "nt":
                    roots = [f"{letter}:\\" for letter in string.ascii_uppercase
                             if os.path.isdir(f"{letter}:\\")]
                else:
                    roots = [os.path.abspath(os.sep)]
                return [("dir", drive) for drive in roots]
            entries = []
            try:
                with os.scandir(current) as it:
                    for entry in it:
                        if entry.name.startswith("."):
                            continue
                        try:
                            if entry.is_dir(follow_symlinks=False):
                                entries.append(("dir", entry.name))
                            elif entry.is_file(follow_symlinks=False) and (
                                    not extensions or entry.name.lower().endswith(extensions)):
                                entries.append(("file", entry.name))
                        except OSError:
                            continue
            except OSError:
                pass
            entries.sort(key=lambda item: (item[0] != "dir", item[1].casefold()))
            return entries

        def move_up():
            nonlocal current
            if drive_mode[0]:
                return
            parent = os.path.dirname(os.path.abspath(current))
            if parent == os.path.abspath(current):
                drive_mode[0] = True
            else:
                current = parent
            page[0] = 0

        def choose(entry_type, name):
            nonlocal current
            if drive_mode[0]:
                current = name
                drive_mode[0] = False
                page[0] = 0
                return
            full = os.path.join(current, name)
            if entry_type == "dir":
                current = full
                page[0] = 0
            else:
                self.last_dir = current
                result["value"] = full

        def begin_save():
            name = self.text_input(T("pad.save_title"), T("pad.save_prompt"), default_name or "fighter.pfschar", 96, "name")
            if not name:
                return
            if extensions and not name.lower().endswith(extensions[0]):
                name += extensions[0]
            result["value"] = os.path.join(current, name)
            self.last_dir = current

        def draw(ui, state):
            path_label = T("pad.this_pc") if drive_mode[0] else os.path.abspath(current)
            if len(path_label) > 100:
                path_label = "…" + path_label[-97:]
            ui.text(path_label, (W // 2, 180), (180, 210, 235), center=True)
            ui.button((100, 198, 150, 42), T("pad.up"), move_up)
            entries = get_entries()
            per_page = 9
            pages = max(1, (len(entries) + per_page - 1) // per_page)
            page[0] %= pages
            visible = entries[page[0] * per_page:(page[0] + 1) * per_page]
            if not visible:
                ui.text(T("pad.no_files"), (W // 2, 370), center=True, mid=True)
            for idx, (kind, name) in enumerate(visible):
                y = 250 + idx * 37
                prefix = T("pad.folder") if kind == "dir" else T("pad.file")
                display = prefix + name
                if len(display) > 105:
                    display = display[:102] + "..."
                ui.button((150, y, 980, 32), display,
                          lambda k=kind, n=name: choose(k, n), mid=False)
            ui.button((150, 600, 140, 42), T("pad.previous"),
                      lambda: page.__setitem__(0, (page[0] - 1) % pages), mid=False)
            ui.text(T("pad.page", n=page[0] + 1, total=pages), (W // 2, 615), (170, 190, 220), center=True)
            ui.button((990, 600, 140, 42), T("pad.next"),
                      lambda: page.__setitem__(0, (page[0] + 1) % pages), mid=False)
            if save and not drive_mode[0]:
                ui.button((425, 655, 210, 42), T("pad.save_here"), begin_save, True)
            ui.button((665, 655, 210, 42), T("pad.cancel"), lambda: state.update(result=None))
        return self._loop(title, T("pad.file_nav"), draw)
