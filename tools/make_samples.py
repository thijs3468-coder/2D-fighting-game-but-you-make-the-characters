"""Generates two simple sample fighters in the current user data folder (safe to delete the results)."""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import *

pg.init()
pg.display.set_mode((64, 64))
SKIN = (240, 200, 160)
CW, CH = 32, 48


def fig(body, dark, arm=None, leg=None, crouch=False, lie=False, up=False, lean=0, tuck=False):
    s = blank(CW, CH)
    if lie:
        pg.draw.rect(s, body, (2, 36, 22, 10))
        pg.draw.rect(s, SKIN, (24, 36, 7, 9))
        pg.draw.rect(s, dark, (0, 40, 6, 6))
        return s
    top = 14 if crouch else 0
    x = 10 + lean
    pg.draw.rect(s, SKIN, (x + 1, 2 + top, 9, 9))                     # head
    pg.draw.rect(s, dark, (x, 1 + top, 11, 3))                         # hair
    pg.draw.rect(s, body, (x, 12 + top, 11, 16 if not crouch else 12))  # torso
    ly = 28 + top if not crouch else 26 + top
    if tuck:
        pg.draw.rect(s, dark, (x, 28, 5, 8)); pg.draw.rect(s, dark, (x + 6, 28, 5, 8))
    elif leg == "kick":
        pg.draw.rect(s, dark, (x, ly, 5, 20 - top)); pg.draw.rect(s, dark, (x + 4, ly, 19, 5))
    else:
        o = 2 if leg == "a" else -2 if leg == "b" else 0
        pg.draw.rect(s, dark, (x + o, ly, 5, 48 - ly)); pg.draw.rect(s, dark, (x + 6 - o, ly, 5, 48 - ly))
    if up:
        pg.draw.rect(s, SKIN, (x - 3, 0, 4, 14)); pg.draw.rect(s, SKIN, (x + 10, 0, 4, 14))
    elif arm == "punch":
        pg.draw.rect(s, SKIN, (x + 8, 15 + top, 22 - x + 10, 5))
    elif arm == "back":
        pg.draw.rect(s, SKIN, (x - 6, 15 + top, 10, 5))
    elif arm == "guard":
        pg.draw.rect(s, SKIN, (x + 7, 10 + top, 5, 14))
    elif arm == "cast":
        pg.draw.rect(s, SKIN, (x + 8, 15 + top, 12, 5))
    else:
        pg.draw.rect(s, SKIN, (x + 3, 15 + top, 5, 10))
    return s


def ball(color):
    out = []
    for r in (6, 7):
        s = blank(16, 16)
        pg.draw.circle(s, color, (8, 8), r)
        pg.draw.circle(s, (255, 255, 255), (8, 8), r // 2)
        out.append(s)
    return out


def make(name, body, dark, glow, hp, speed, jump, dmgs):
    c = new_char(name, CW, CH)
    A = c["anims"]
    A["idle"]["frames"] = [fig(body, dark), fig(body, dark, lean=0)]
    A["idle"]["frames"][1].scroll(0, 1); A["idle"]["hit"] = [None] * 2; A["idle"]["spawn"] = [False] * 2
    A["walk"]["frames"] = [fig(body, dark, leg="a"), fig(body, dark, leg="b")]
    A["walk"]["hit"], A["walk"]["spawn"] = [None] * 2, [False] * 2
    A["jump"]["frames"] = [fig(body, dark, tuck=True)]
    A["crouch"]["frames"] = [fig(body, dark, crouch=True)]
    A["block"]["frames"] = [fig(body, dark, arm="guard")]
    A["hurt"]["frames"] = [fig((255, 120, 120), dark, lean=-3)]
    A["ko"]["frames"] = [fig(body, dark, lean=-3), fig(body, dark, lie=True)]
    A["ko"]["hit"], A["ko"]["spawn"] = [None] * 2, [False] * 2
    A["win"]["frames"] = [fig(body, dark, up=True)]
    def attack(key, frames, hits, spawns, **kw):
        a = A[key]
        a["frames"], a["hit"], a["spawn"] = frames, hits, spawns
        a.update(kw)
    attack("move1", [fig(body, dark, arm="back"), fig(body, dark, arm="punch"), fig(body, dark)],
           [None, [17, 14, 15, 8], None], [False] * 3, name="Punch", dmg=dmgs[0], kb=6, stun=14, cooldown=10, dur=4)
    attack("move2", [fig(body, dark, arm="back"), fig(body, dark, leg="kick"), fig(body, dark)],
           [None, [18, 28, 14, 8], None], [False] * 3, name="Kick", dmg=dmgs[1], kb=12, stun=22, cooldown=22, dur=6)
    attack("move3", [fig(body, dark, arm="back"), fig(body, dark, arm="cast"), fig(body, dark)],
           [None, None, None], [False, True, False], name="Fireball", dmg=dmgs[2], kb=8, stun=20,
           cooldown=50, pspeed=11, plife=70, dur=7)
    A["proj3"]["frames"] = ball(glow)
    A["proj3"]["hit"], A["proj3"]["spawn"] = [None] * 2, [False] * 2
    c.update(hp=hp, speed=speed, jump=jump)
    save_char(c)


if __name__ == "__main__":
    make("Sample Red", (200, 50, 50), (60, 20, 20), (255, 150, 40), 100, 5, 17, (7, 12, 10))
    make("Sample Blue", (50, 90, 210), (20, 30, 70), (80, 200, 255), 110, 4, 16, (8, 11, 9))
    print(list_chars())
