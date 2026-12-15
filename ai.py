"""CPU opponents. An AI returns (held, pressed) action sets, exactly like a human player."""
import random
from common import MOVES

LEVELS = {
    # react: frames between decisions, block: chance to defend, aggr: chance to attack when in range,
    # anti: chance to anti-air, punish: chance to punish recovery, proj: projectile use, swap: team swapping
    "easy":   dict(react=28, block=0.10, aggr=0.30, anti=0.00, punish=0.00, proj=0.20, jump=0.04, swap=0.05, idle=0.30),
    "normal": dict(react=12, block=0.40, aggr=0.55, anti=0.35, punish=0.35, proj=0.40, jump=0.08, swap=0.40, idle=0.10),
    "hard":   dict(react=4,  block=0.80, aggr=0.90, anti=0.85, punish=0.85, proj=0.55, jump=0.10, swap=0.85, idle=0.00),
}


def move_info(f):
    """Reach and type of each usable attack of a fighter (facing right, measured from its x)."""
    cache = getattr(f, "_move_info", None)
    if cache is not None:
        return cache
    out = []
    for key in MOVES:
        a = f.c["anims"][key]
        reach, first, ticks = 0.0, None, 0
        for i, hit in enumerate(a["hit"]):
            if hit:
                x, y, w, h = hit
                fw = a["frames"][i].get_width()
                reach = max(reach, (x + w - fw / 2) * f.scale)
                if first is None:
                    first = ticks
            ticks += a["dur"]
        proj = any(a["spawn"])
        if proj:
            reach = 9999
        elif reach <= 0:
            continue
        reach += a.get("lunge", 0) * (first or 0)
        out.append(dict(key=key, reach=reach, proj=proj, ticks=ticks))
    f._move_info = out
    return out


class AI:
    def __init__(self, level="normal", seed=None):
        self.level, self.L = level, LEVELS[level]
        self.rng = random.Random(seed)
        self.t = 0
        self.held, self.fire = set(), None

    def think(self, m, ti):
        me, foe = m.p[ti], m.p[1 - ti]
        pressed = set()
        if me.state in MOVES or me.state in ("hurt", "ko"):
            self.t = 0
            return set(), pressed
        if self.fire:
            pressed.add(self.fire)
            self.fire = None
        self.t -= 1
        if self.t <= 0:
            self.plan(m, ti, me, foe, pressed)
        return set(self.held), pressed

    def plan(self, m, ti, me, foe, pressed):
        L, r = self.L, self.rng
        self.held, self.fire = set(), None
        self.t = max(1, int(L["react"] * r.uniform(0.7, 1.3)))
        dx = foe.x - me.x
        toward, away = ("right", "left") if dx > 0 else ("left", "right")
        gap = max(0, abs(dx) - foe.body().w / 2)
        grounded = me.y >= me.floor
        moves = move_info(me)
        melee = [mv for mv in moves if not mv["proj"] and mv["reach"] >= gap]
        shots = [mv for mv in moves if mv["proj"]]
        foe_reach = max([mv["reach"] for mv in move_info(foe) if not mv["proj"]] or [0])

        # team swap: weak fighter out, healthy one in
        team = m.teams[ti]
        if len(team.alive()) > 1 and team.swap_cool == 0 and grounded \
                and me.hp / me.c["hp"] < 0.3 and r.random() < L["swap"] * 0.5:
            pressed.add("swap")
            return

        # defend
        incoming = any(s["owner"].team != ti and abs(s["x"] - me.x) < 320 and (s["x"] - me.x) * s["dir"] < 0
                       for s in m.shots)
        if grounded and ((foe.state in MOVES and gap <= foe_reach + 25) or incoming) and r.random() < L["block"]:
            self.held, self.t = {"block"}, max(8, L["react"])
            return

        # anti-air
        if foe.y < foe.floor - 40 and gap < 160 and melee and r.random() < L["anti"]:
            self.fire = r.choice(melee)["key"]
            return

        # punish recovery / hit when in range
        recovering = foe.state not in MOVES and foe.cool > 6
        if melee and (r.random() < L["aggr"] or (recovering and r.random() < L["punish"])):
            self.fire = r.choice(melee)["key"]
            self.held = {toward}
            return

        if r.random() < L["idle"]:
            return

        # zone with projectiles from a distance
        if shots and gap > 240 and r.random() < L["proj"]:
            self.fire = r.choice(shots)["key"]
            return

        # spacing: back off a little if too close for comfort and nothing to hit with
        if not melee and gap < 60 and r.random() < 0.5:
            self.held = {away}
            return

        # approach (sometimes jumping in)
        self.held = {toward}
        if grounded and gap > 120 and r.random() < L["jump"]:
            pressed.add("up")
        self.t = max(self.t, int(L["react"] * 1.5))


class Dummy:
    MODES = ["stand", "crouch", "block", "jump", "cpu", "human"]

    def __init__(self):
        self.mode = "stand"
        self.ai = AI("normal")
        self.n = 0

    def cycle(self, d):
        self.mode = self.MODES[(self.MODES.index(self.mode) + d) % len(self.MODES)]

    def think(self, m, ti):
        self.n += 1
        if self.mode == "crouch":
            return {"down"}, set()
        if self.mode == "block":
            return {"block"}, set()
        if self.mode == "jump":
            return set(), ({"up"} if self.n % 70 == 0 else set())
        if self.mode == "cpu":
            return self.ai.think(m, ti)
        return set(), set()
