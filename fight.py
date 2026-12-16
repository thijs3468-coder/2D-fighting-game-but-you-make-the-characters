from common import *
from ai import AI, Dummy

ROUND_SECONDS = {1: 60, 2: 90, 3: 120}
SWAP_COOLDOWN = 80
FREE_STATES = ("idle", "walk", "crouch", "block", "jump")


class Fighter:
    def __init__(self, c, x, floor, facing, team):
        self.c, self.x, self.y, self.floor, self.facing, self.team = c, x, floor, floor, facing, team
        self.vx = self.vy = 0
        self.hp, self.stun, self.cool, self.combo, self.combo_dmg = c["hp"], 0, 0, 0, 0
        self.inv = self.ko_t = self.buf_t = 0
        self.buf, self.since_hit = None, 999
        self.scale = c["height"] / c["anims"]["idle"]["frames"][0].get_height()
        self.cache, self._drawn = {}, {}
        self.set("idle")

    def hittable(self):
        return self.hp > 0 and self.inv == 0

    def set(self, state):
        self.state, self.t, self.idx, self.hit_done = state, 0, 0, False

    def drawn(self, key):
        if key not in self._drawn:
            self._drawn[key] = any(f.get_bounding_rect().w for f in self.c["anims"][key]["frames"])
        return self._drawn[key]

    def image(self, key, idx, facing):
        ck = key, idx, facing
        if ck not in self.cache:
            f = self.c["anims"][key]["frames"][idx]
            img = pg.transform.scale(f, (max(1, int(f.get_width() * self.scale)), max(1, int(f.get_height() * self.scale))))
            self.cache[ck] = pg.transform.flip(img, facing < 0, False)
        return self.cache[ck]

    def current(self):
        key = self.state if self.drawn(self.state) else "idle"
        idx = self.idx % len(self.c["anims"][key]["frames"])
        img = self.image(key, idx, self.facing)
        return img, img.get_rect(midbottom=(int(self.x), int(self.y)))

    def body(self):
        img, r = self.current()
        b = img.get_bounding_rect()
        return b.move(r.topleft) if b.w else r

    def hitbox(self):
        hit = self.c["anims"][self.state]["hit"][self.idx]
        if not hit:
            return None
        x, y, w, h = hit
        if self.facing < 0:
            x = self.c["anims"][self.state]["frames"][self.idx].get_width() - x - w
        key = self.state if self.drawn(self.state) else None
        if key:
            r = self.current()[1]
        else:
            f = self.c["anims"][self.state]["frames"][self.idx]
            r = pg.Rect(0, 0, f.get_width() * self.scale, f.get_height() * self.scale)
            r.midbottom = int(self.x), int(self.y)
        return pg.Rect(r.x + x * self.scale, r.y + y * self.scale, w * self.scale, h * self.scale)


class Team:
    def __init__(self, chars, x, facing, floor, ti):
        self.fs = [Fighter(c, x, floor, facing, ti) for c in chars]
        self.i, self.swap_cool = 0, 0

    @property
    def active(self):
        return self.fs[self.i]

    def alive(self):
        return [k for k, f in enumerate(self.fs) if f.hp > 0]

    def ratio(self):
        return sum(f.hp for f in self.fs) / sum(f.c["hp"] for f in self.fs)

    def next_alive(self):
        for step in range(1, len(self.fs)):
            k = (self.i + step) % len(self.fs)
            if self.fs[k].hp > 0:
                return k
        return None

    def swap_to(self, k, inv):
        old, new = self.active, self.fs[k]
        new.x, new.y, new.facing = old.x, old.y, old.facing
        new.vx = new.vy = 0
        new.cool, new.buf_t, new.inv = 0, 0, inv
        new.set("idle")
        self.i, self.swap_cool = k, SWAP_COOLDOWN


class Match:
    def __init__(self, chars, floor=620, training=False, labels=("PLAYER 1", "PLAYER 2")):
        self.chars, self.floor, self.training, self.labels = chars, floor, training, labels
        self.size = len(chars[0])
        self.wins, self.round = [0, 0], 0
        self.show_boxes = training
        self.stats = dict(last=0, hits=0, dmg=0, best=0)
        self.reset()

    @property
    def p(self):
        return [t.active for t in self.teams]

    def reset(self):
        self.round += 1
        self.teams = [Team(self.chars[0], 340, 1, self.floor, 0), Team(self.chars[1], 940, -1, self.floor, 1)]
        self.shots, self.over, self.shake, self.tie = [], 0, 0, False
        self.time = 60 * ROUND_SECONDS[self.size]
        self.intro = 0 if self.training else 100

    # ------------------------------------------------------------ combat
    def damage(self, target, move, direction, attacker):
        if not target.hittable():
            return
        blocked = target.state == "block" and target.facing == -direction
        target.hp = max(0, target.hp - move["dmg"] * (0.2 if blocked else 1))
        target.vx = move["kb"] * direction * (0.3 if blocked else 1)
        target.since_hit = 0
        self.shake = 6
        if not blocked:
            chain = target.state == "hurt"
            attacker.combo = attacker.combo + 1 if chain else 1
            attacker.combo_dmg = (attacker.combo_dmg if chain else 0) + move["dmg"]
            if attacker.team == 0:
                st = self.stats
                st.update(last=move["dmg"], hits=attacker.combo, dmg=attacker.combo_dmg)
                st["best"] = max(st["best"], attacker.combo)
            target.set("hurt")
            target.stun = move["stun"]
            if move["kb"] >= 12:
                target.vy = -move["kb"] * 0.6

    def spawn(self, f):
        n = f.state[-1]
        self.shots.append(dict(owner=f, team=f.team, key="proj" + n, move=f.c["anims"][f.state], t=0,
                               x=f.x + f.facing * 60, y=f.y - f.c["height"] * 0.55, dir=f.facing))

    def step(self, f, other, held, pressed):
        grounded = f.y >= f.floor
        f.cool = max(0, f.cool - 1)
        f.inv = max(0, f.inv - 1)
        f.since_hit += 1
        f.buf_t = max(0, f.buf_t - 1)
        for m in MOVES:
            if m in pressed:
                f.buf, f.buf_t = m, 8  # small input buffer: pad and keyboard presses feel forgiving
        if f.state == "ko":
            pass
        elif f.state == "hurt":
            f.stun -= 1
            if f.stun <= 0:
                f.set("idle")
        elif f.state not in MOVES:
            f.facing = 1 if other.x > f.x else -1
            d = ("right" in held) - ("left" in held)
            attack = f.buf if f.buf_t and not f.cool else None
            if attack:
                f.buf_t = 0
                f.set(attack)
                if f.c["anims"][attack]["spawn"][0]:
                    self.spawn(f)
            else:
                new = "idle"
                if not grounded:
                    new = "jump"
                elif "block" in held:
                    new = "block"
                elif "down" in held:
                    new = "crouch"
                elif d:
                    new = "walk"
                if grounded and "up" in pressed:
                    f.vy, new = -f.c["jump"], "jump"
                if new not in ("block", "crouch"):
                    f.x += d * f.c["speed"]
                if new != f.state:
                    f.set(new)
        a = f.c["anims"][f.state]
        if f.state in MOVES:
            f.x += a["lunge"] * f.facing
            box = f.hitbox()
            if box and not f.hit_done and other.hittable() and box.colliderect(other.body()):
                f.hit_done = True
                self.damage(other, a, f.facing, f)
        f.x += f.vx
        f.vx *= 0.85
        f.vy += 0.9
        f.y += f.vy
        if f.y >= f.floor:
            f.y, f.vy = f.floor, 0
        f.x = max(40, min(W - 40, f.x))
        f.t += 1
        if f.t >= a["dur"]:
            f.t = 0
            f.idx += 1
            if f.idx >= len(a["frames"]):
                if f.state in MOVES:
                    f.cool = a["cooldown"]
                    f.set("idle")
                elif f.state == "ko":
                    f.idx = len(a["frames"]) - 1
                else:
                    f.idx = 0
            elif f.state in MOVES:
                if not a["hit"][f.idx]:
                    f.hit_done = False  # a new hitbox after a gap may hit again
                if a["spawn"][f.idx]:
                    self.spawn(f)

    def try_swap(self, ti):
        t = self.teams[ti]
        f = t.active
        k = t.next_alive()
        if k is None or t.swap_cool or f.state not in FREE_STATES or f.hp <= 0:
            return
        t.swap_to(k, 20)

    def update(self, ins):
        """ins = [(held, pressed), (held, pressed)] for team 0 and 1."""
        self.shake = max(0, self.shake - 1)
        if self.over:
            self.over -= 1
            for f in self.p:
                f.t += 1
                if f.t >= f.c["anims"][f.state]["dur"]:
                    f.t = 0
                    last = len(f.c["anims"][f.state]["frames"]) - 1
                    f.idx = min(last, f.idx + 1)
                f.y = min(f.floor, f.y + 8)
            if not self.over and max(self.wins) < 2:
                self.reset()
            return
        if self.intro:
            self.intro -= 1
            return
        for i, t in enumerate(self.teams):
            t.swap_cool = max(0, t.swap_cool - 1)
            if "swap" in ins[i][1]:
                self.try_swap(i)
        for i in (0, 1):
            self.step(self.p[i], self.p[1 - i], *ins[i])
        for s in self.shots[:]:
            m = s["move"]
            s["x"] += m["pspeed"] * s["dir"]
            s["y"] += m["pvy"]
            s["t"] += 1
            other = self.p[1 - s["team"]]
            r = self.shot_image(s).get_rect(center=(s["x"], s["y"]))
            if other.hittable() and r.colliderect(other.body()):
                self.damage(other, m, s["dir"], s["owner"])
                self.shots.remove(s)
            elif s["t"] >= m["plife"] or not -100 < s["x"] < W + 100:
                self.shots.remove(s)
        if self.training:
            for f in self.p:  # health always refills, nobody ever dies
                if f.hp <= 0 or (f.since_hit > 150 and f.hp < f.c["hp"]):
                    f.hp = f.c["hp"]
            return
        for t in self.teams:  # knocked-out fighter makes room for the next one
            f = t.active
            if f.hp <= 0:
                if f.state != "ko":
                    f.set("ko")
                    f.ko_t = 0
                f.ko_t += 1
                nxt = t.next_alive()
                if f.ko_t >= 50 and nxt is not None:
                    t.swap_to(nxt, 70)
        self.time -= 1
        dead = [not t.alive() for t in self.teams]
        if any(dead) or self.time <= 0:
            ra, rb = (t.ratio() for t in self.teams)
            for i, (t, won) in enumerate(zip(self.teams, (ra > rb, rb > ra))):
                t.active.set("win" if won else "ko")
                self.wins[i] += won
            self.tie = ra == rb
            self.shots, self.over = [], 150

    # ------------------------------------------------------------ drawing
    def shot_image(self, s):
        f = s["owner"]
        a = f.c["anims"][s["key"]]
        if not f.drawn(s["key"]):
            img = blank(24, 24)  # only while nothing is drawn yet
            pg.draw.circle(img, (255, 160, 40), (12, 12), 12)
            return img
        return f.image(s["key"], (s["t"] // a["dur"]) % len(a["frames"]), s["dir"])

    def winner_name(self):
        i = self.wins.index(max(self.wins))
        return self.chars[i][0]["name"] if self.size == 1 else self.labels[i]

    def draw_hud(self, ui):
        sc = ui.screen
        for i, t in enumerate(self.teams):
            f, left = t.active, i == 0
            x = 40 if left else W - 540
            pg.draw.rect(sc, (90, 20, 20), (x, 30, 500, 26))
            wbar = int(500 * f.hp / f.c["hp"])
            pg.draw.rect(sc, (250, 200, 40), (x if left else x + 500 - wbar, 30, wbar, 26))
            pg.draw.rect(sc, (200, 200, 220), (x, 30, 500, 26), 2)
            self.text_side(ui, f.c["name"], x if left else x + 500, 64, left)
            for k in range(0 if self.training else 2):
                cx = x + 10 + k * 20 if left else x + 490 - k * 20
                pg.draw.circle(sc, (255, 220, 60), (cx, 100), 7, 0 if k < self.wins[i] else 2)
            row = 0
            if self.size > 1:
                for k, r in enumerate(t.fs):
                    if k == t.i:
                        continue
                    y = 118 + row * 20
                    bx = x if left else x + 340
                    pg.draw.rect(sc, (70, 30, 30), (bx, y, 160, 10))
                    pg.draw.rect(sc, (200, 160, 40) if r.hp > 0 else (70, 70, 70),
                                 (bx if left else bx + 160 - int(160 * r.hp / r.c["hp"]), y,
                                  int(160 * r.hp / r.c["hp"]), 10))
                    self.text_side(ui, r.c["name"], x + 168 if left else x + 332, y - 4, left,
                                   (235, 235, 245) if r.hp > 0 else (120, 120, 130))
                    row += 1
            if f.combo > 1 and not self.training:
                self.text_side(ui, T("m.combo", n=f.combo), x if left else x + 500, 118 + row * 20 + 4, left,
                               (255, 140, 60))
        if self.training:
            ui.text(T("m.training"), (W // 2, 44), center=True, mid=True)
            st = self.stats
            ui.text(T("m.last_hit", d=st["last"]), (40, H - 90))
            ui.text(T("m.combo_stat", n=st["hits"], d=st["dmg"]), (40, H - 68), (255, 140, 60))
            ui.text(T("m.best", n=st["best"]), (40, H - 46))
        else:
            ui.text(max(0, self.time // 60), (W // 2, 44), big=True, center=True)

    @staticmethod
    def text_side(ui, s, x, y, left, color=(235, 235, 245)):
        """Left team: text starts at x. Right team: text ends at x."""
        img = ui.font.render(str(s), False, color)
        ui.screen.blit(img, img.get_rect(**({"topleft": (x, y)} if left else {"topright": (x, y)})))

    def draw(self, ui, bg):
        sc = ui.screen
        off = (self.shake if self.shake % 2 else -self.shake)
        sc.fill((60, 60, 90))
        if bg:
            sc.blit(bg, (off, 0))
        else:
            pg.draw.rect(sc, (60, 45, 40), (0, self.floor, W, H - self.floor))
        for f in self.p:
            img, r = f.current()
            blink = f.inv and (f.inv // 3) % 2
            if blink:
                img.set_alpha(110)
            sc.blit(img, r.move(off, 0))
            if blink:
                img.set_alpha(255)
        for s in self.shots:
            img = self.shot_image(s)
            sc.blit(img, img.get_rect(center=(s["x"] + off, s["y"])))
        if self.show_boxes:
            for f in self.p:
                pg.draw.rect(sc, (60, 140, 255), f.body().move(off, 0), 2)
                hb = f.hitbox() if f.state in MOVES else None
                if hb:
                    pg.draw.rect(sc, (255, 50, 50), hb.move(off, 0), 3)
            for s in self.shots:
                pg.draw.rect(sc, (255, 50, 50), self.shot_image(s).get_rect(center=(s["x"] + off, s["y"])), 2)
        self.draw_hud(ui)
        if self.intro:
            msg = T("m.round", n=self.round) if self.intro > 50 else T("m.fight")
            ui.text(msg, (W // 2, 250), big=True, center=True)
        elif self.over:
            if max(self.wins) >= 2:
                msg = T("m.wins", n=self.winner_name())
            elif self.tie:
                msg = T("m.draw")
            else:
                msg = T("m.round_over")
            ui.text(msg, (W // 2, 250), big=True, center=True)


# ---------------------------------------------------------------- match loop
def run_match(ui, ctl, chars, floor, bg, training=False, cpu=None, labels=("PLAYER 1", "PLAYER 2")):
    """Plays one match. Returns when the player leaves (or closes the window: returns 'quit')."""
    match = Match(chars, floor, training, labels)
    dummy = Dummy() if training else None
    ai = AI(cpu) if (cpu and not training) else None
    st = dict(paused=False, leave=False)
    clock = pg.time.Clock()
    shade = pg.Surface((W, H), pg.SRCALPHA)
    shade.fill((0, 0, 0, 150))
    was_menu = False

    def resume():
        st["paused"] = False

    def leave():
        st["leave"] = True

    def rematch():
        nonlocal match
        match = Match(chars, floor, training, labels)

    def cycle_dummy(d):
        dummy.cycle(d)

    def toggle_boxes():
        match.show_boxes = not match.show_boxes

    def reset_pos():
        wins = match.wins
        match.reset()
        match.wins = wins

    def toggle_fullscreen():
        fullscreen = not is_fullscreen()
        try:
            ui.screen = set_display_mode(fullscreen)
            save_settings({**load_settings(), "fullscreen": fullscreen})
        except pg.error:
            # Keep the previous display surface alive if the driver rejects a mode.
            return False
        return True

    while True:
        events = pg.event.get()
        navs = ctl.feed(events)
        escape_pressed = any(e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE for e in events)
        for e in events:
            if e.type == pg.QUIT:
                return "quit"
            if e.type == pg.KEYDOWN and e.key == pg.K_F11:
                toggle_fullscreen()
            elif e.type == pg.MOUSEMOTION:
                ui.focus_visible = False
                ui.hover(e.pos)
            elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                ui.click(e.pos)
        finished = max(match.wins) >= 2 and not match.over
        menu = st["paused"] or finished
        single = ai is not None or (training and dummy.mode != "human")
        p1 = ctl.player(0, single)
        p2 = ctl.player(1, False)
        if not menu:
            # Start pauses on a controller. Escape remains the keyboard pause key.
            # B is Attack 3 during a fight, so it must not also pause the match.
            if "start" in navs or escape_pressed:
                st["paused"] = True
                ui.focus = 0
            else:
                if ai:
                    p2 = ai.think(match, 1)
                elif training and dummy.mode != "human":
                    p2 = dummy.think(match, 1)
                match.update([p1, p2])
        elif was_menu:
            if st["paused"] and ("back" in navs or "start" in navs):
                st["paused"] = False
            elif finished and "back" in navs:
                st["leave"] = True
        if menu and not was_menu:
            ui.focus = 0

        match.draw(ui, bg)
        ui.begin()
        if st["paused"] or finished:
            sc = ui.screen
            sc.blit(shade, (0, 0))
            x, y = W // 2 - 220, 230
            if st["paused"]:
                ui.text(T("m.pause"), (W // 2, 160), big=True, center=True)
                ui.button((x, y, 440, 50), T("m.resume"), resume, mid=True)
                y += 62
                if training:
                    ui.selector((x, y, 440, 50), T("m.dummy", v=T("dummy." + dummy.mode)),
                                lambda: cycle_dummy(-1), lambda: cycle_dummy(1))
                    y += 62
                    ui.selector((x, y, 440, 50), T("m.boxes", v=T("on" if match.show_boxes else "off")),
                                toggle_boxes, toggle_boxes)
                    y += 62
                    ui.button((x, y, 440, 50), T("m.reset"), lambda: (reset_pos(), resume()), mid=True)
                    y += 62
                ui.button((x, y, 440, 50), T("m.quit"), leave, mid=True)
                fullscreen_y = y + 62
            else:
                ui.text(T("m.wins", n=match.winner_name()), (W // 2, 160), big=True, center=True)
                ui.button((x, y, 440, 50), T("m.rematch"), rematch, mid=True)
                ui.button((x, y + 62, 440, 50), T("m.back_select"), leave, mid=True)
                fullscreen_y = y + 124
            fullscreen_on = is_fullscreen()
            ui.selector((x, fullscreen_y, 440, 46),
                        T("set.fullscreen", v=T("on" if fullscreen_on else "off")),
                        toggle_fullscreen, toggle_fullscreen)
            if was_menu:
                for n in navs:
                    ui.nav(n)
        if st["leave"]:
            return
        was_menu = menu
        pg.display.flip()
        clock.tick(60)
