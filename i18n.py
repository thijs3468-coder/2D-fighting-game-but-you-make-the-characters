"""Translations. English is the default; Dutch is an extra option (Settings > Language)."""

LANGS = ["en", "nl"]
LANG_NAMES = {"en": "English", "nl": "Nederlands"}
_lang = "en"

# key: (English, Nederlands)
S = {
    # ---- main menu
    "title": ("PIXEL FIGHTER STUDIO", "PIXEL FIGHTER STUDIO"),
    "menu.fight": ("FIGHT", "VECHTEN"),
    "menu.new": ("NEW CHARACTER", "NIEUW PERSONAGE"),
    "menu.library": ("LIBRARY", "BIBLIOTHEEK"),
    "menu.import_bg": ("IMPORT BACKGROUND", "ACHTERGROND IMPORTEREN"),
    "menu.settings": ("SETTINGS", "INSTELLINGEN"),
    "menu.quit": ("QUIT", "STOPPEN"),
    "back": ("Back", "Terug"),
    "controller": ("Controller", "Controller"),
    "no_controller": ("No controller found - plug one in any time", "Geen controller gevonden - sluit er gerust een aan"),
    "hint.pad": ("D-pad / stick: move    A: select    B: back    Start: pause",
                 "D-pad / stick: bewegen    A: kiezen    B: terug    Start: pauze"),
    "hint.kb": ("Arrows / WASD: move    Enter: select    Esc: back    Mouse works too",
                "Pijltjes / WASD: bewegen    Enter: kiezen    Esc: terug    Muis werkt ook"),

    # ---- fight mode menu
    "modes.title": ("CHOOSE A FIGHT MODE", "KIES EEN GEVECHTSMODUS"),
    "mode.cpu": ("VS CPU", "TEGEN CPU"),
    "mode.training": ("TRAINING", "TRAINING"),
    "mode.1v1": ("1 VS 1", "1 TEGEN 1"),
    "mode.2v2": ("2 VS 2", "2 TEGEN 2"),
    "mode.3v3": ("3 VS 3", "3 TEGEN 3"),
    "mode.cpu.desc": ("Fight the computer. Left / right changes the difficulty.",
                      "Vecht tegen de computer. Links / rechts verandert de moeilijkheid."),
    "mode.training.desc": ("Practice on a dummy. Infinite time, health refills, hitboxes shown.",
                           "Oefen op een pop. Oneindige tijd, levens vullen aan, hitboxen zichtbaar."),
    "mode.1v1.desc": ("Classic duel. Two players, one fighter each.",
                      "Klassiek duel. Twee spelers, elk een vechter."),
    "mode.2v2.desc": ("Pick 2 fighters per side and swap between them during the fight.",
                      "Kies 2 vechters per kant en wissel tijdens het gevecht."),
    "mode.3v3.desc": ("Same as 2 vs 2, but with 3 fighters per side.",
                      "Hetzelfde als 2 tegen 2, maar met 3 vechters per kant."),
    "diff.easy": ("Easy", "Makkelijk"),
    "diff.normal": ("Normal", "Normaal"),
    "diff.hard": ("Hard", "Moeilijk"),

    # ---- character select
    "sel.title": ("CHOOSE YOUR FIGHTERS", "KIES JE VECHTERS"),
    "sel.p1": ("PLAYER 1", "SPELER 1"),
    "sel.p2": ("PLAYER 2", "SPELER 2"),
    "sel.cpu": ("CPU", "CPU"),
    "sel.dummy": ("TRAINING DUMMY", "TRAININGSPOP"),
    "sel.fighter": ("Fighter {n}", "Vechter {n}"),
    "sel.opponent": ("Opponent: {v}", "Tegenstander: {v}"),
    "sel.human": ("Player 2", "Speler 2"),
    "sel.cpu_level": ("CPU ({v})", "CPU ({v})"),
    "sel.background": ("Background: {v}", "Achtergrond: {v}"),
    "sel.floor": ("Floor height: {v}", "Vloerhoogte: {v}"),
    "sel.random": ("RANDOM FIGHTERS", "WILLEKEURIGE VECHTERS"),
    "sel.go": ("FIGHT!", "VECHT!"),
    "sel.none": ("No characters yet. Create one first.", "Nog geen personages. Maak er eerst een."),
    "bg.none": ("none", "geen"),
    "bg.broken": ("{v} (damaged)", "{v} (beschadigd)"),

    # ---- library
    "lib.edit": ("Edit", "Bewerk"),
    "lib.copy": ("Duplicate", "Dupliceer"),
    "lib.delete": ("Delete", "Verwijder"),
    "lib.next": ("Next page", "Volgende pagina"),

    # ---- settings
    "set.title": ("SETTINGS", "INSTELLINGEN"),
    "set.language": ("Language: {v}", "Taal: {v}"),
    "set.fullscreen": ("Fullscreen: {v}", "Volledig scherm: {v}"),
    "set.controls": ("SHOW CONTROLS", "TOON BESTURING"),
    "on": ("On", "Aan"),
    "off": ("Off", "Uit"),
    "ctl.title": ("CONTROLS", "BESTURING"),
    "ctl.pad_head": ("CONTROLLER", "CONTROLLER"),
    "ctl.pad1": ("Left stick / D-pad: move, crouch (down), jump (up)", "Linker stick / D-pad: lopen, bukken (omlaag), springen (omhoog)"),
    "ctl.pad2": ("A: jump     X / Y / B: attack 1 / 2 / 3", "A: springen     X / Y / B: aanval 1 / 2 / 3"),
    "ctl.pad3": ("LB or LT: block     RB or RT: swap fighter (team modes)", "LB of LT: blokkeren     RB of RT: wissel van vechter (teammodi)"),
    "ctl.pad4": ("Start: pause     Controller 1 = Player 1, controller 2 = Player 2",
                 "Start: pauze     Controller 1 = Speler 1, controller 2 = Speler 2"),
    "ctl.kb_head": ("KEYBOARD", "TOETSENBORD"),
    "ctl.kb1": ("Player 1: A/D move, W jump, S crouch, R block, F/G/H attack, T swap",
                "Speler 1: A/D lopen, W springen, S bukken, R blokkeren, F/G/H aanval, T wisselen"),
    "ctl.kb2": ("Player 2: arrows move/jump/crouch, right Shift block, , . / attack, right Ctrl swap",
                "Speler 2: pijltjes lopen/springen/bukken, rechter Shift blokkeren, , . / aanval, rechter Ctrl wisselen"),
    "ctl.kb3": ("Esc: pause     F11: fullscreen     Keys can be changed in data/controls.json",
                "Esc: pauze     F11: volledig scherm     Toetsen aanpassen in data/controls.json"),
    "ctl.note": ("The character editor is made for mouse and keyboard.", "De personage-editor is gemaakt voor muis en toetsenbord."),

    # ---- dialogs (main)
    "dlg.new_title": ("New character", "Nieuw personage"),
    "dlg.name": ("Name", "Naam"),
    "dlg.exists_t": ("Already exists", "Bestaat al"),
    "dlg.exists": ("Choose another name", "Kies een andere naam"),
    "dlg.size_t": ("Size", "Formaat"),
    "dlg.size": ("Width x height in pixels", "Breedte x hoogte in pixels"),
    "dlg.error": ("Error", "Fout"),
    "dlg.open_fail": ("Could not open character: {e}", "Kon personage niet openen: {e}"),
    "dlg.damaged": ("Damaged character: {e}", "Beschadigd personage: {e}"),
    "dlg.del_t": ("Delete", "Verwijderen"),
    "dlg.del": ("Delete '{n}' permanently?", "'{n}' definitief verwijderen?"),
    "dlg.images": ("Images", "Afbeeldingen"),

    # ---- match
    "m.round": ("ROUND {n}", "RONDE {n}"),
    "m.fight": ("FIGHT!", "VECHT!"),
    "m.round_over": ("ROUND OVER", "RONDE VOORBIJ"),
    "m.draw": ("DRAW", "GELIJKSPEL"),
    "m.wins": ("{n} WINS!", "{n} WINT!"),
    "m.pause": ("PAUSED", "PAUZE"),
    "m.resume": ("Resume", "Verder"),
    "m.quit": ("Quit match", "Stop gevecht"),
    "m.rematch": ("Rematch", "Opnieuw"),
    "m.back_select": ("Back to fighter select", "Terug naar vechterkeuze"),
    "m.dummy": ("Dummy: {v}", "Pop: {v}"),
    "m.boxes": ("Show hitboxes: {v}", "Toon hitboxen: {v}"),
    "m.reset": ("Reset positions", "Zet posities terug"),
    "dummy.stand": ("Stand", "Staan"),
    "dummy.crouch": ("Crouch", "Bukken"),
    "dummy.block": ("Block", "Blokkeren"),
    "dummy.jump": ("Jump", "Springen"),
    "dummy.cpu": ("CPU", "CPU"),
    "dummy.human": ("Player 2", "Speler 2"),
    "m.training": ("TRAINING", "TRAINING"),
    "m.last_hit": ("Last hit: {d}", "Laatste treffer: {d}"),
    "m.combo_stat": ("Combo: {n} hits / {d} dmg", "Combo: {n} treffers / {d} schade"),
    "m.best": ("Best combo: {n}", "Beste combo: {n}"),
    "m.combo": ("{n} COMBO", "{n} COMBO"),
    "m.team1": ("PLAYER 1", "SPELER 1"),
    "m.team2": ("PLAYER 2", "SPELER 2"),
    "m.teamcpu": ("CPU", "CPU"),

    # ---- animations
    "anim.idle": ("Idle", "Stilstaan"),
    "anim.walk": ("Walk", "Lopen"),
    "anim.jump": ("Jump", "Springen"),
    "anim.crouch": ("Crouch", "Bukken"),
    "anim.block": ("Block", "Blokkeren"),
    "anim.hurt": ("Hurt", "Geraakt"),
    "anim.ko": ("KO", "KO"),
    "anim.win": ("Win", "Winst"),
    "anim.move1": ("Attack 1", "Aanval 1"),
    "anim.move2": ("Attack 2", "Aanval 2"),
    "anim.move3": ("Attack 3", "Aanval 3"),
    "anim.proj1": ("Projectile 1", "Projectiel 1"),
    "anim.proj2": ("Projectile 2", "Projectiel 2"),
    "anim.proj3": ("Projectile 3", "Projectiel 3"),

    # ---- editor
    "tool.pencil": ("Pencil", "Potlood"),
    "tool.eraser": ("Eraser", "Gum"),
    "tool.bucket": ("Bucket", "Emmer"),
    "tool.picker": ("Picker", "Pipet"),
    "tool.line": ("Line", "Lijn"),
    "tool.rect": ("Rectangle", "Vierkant"),
    "tool.ellipse": ("Circle", "Cirkel"),
    "tool.hitbox": ("Hitbox", "Hitbox"),
    "ed.hint": ("Scroll = zoom, middle mouse = pan, Ctrl+Z/Y, [ ] = brush size",
                "Scroll = zoom, middelste muisknop = schuiven, Ctrl+Z/Y, [ ] = penseelgrootte"),
    "ed.color": ("Color...", "Kleur..."),
    "ed.replace": ("Replace color", "Vervang kleur"),
    "ed.brush": ("{w}x{h}  brush {s}", "{w}x{h}  penseel {s}"),
    "ed.filled": ("Filled", "Gevuld"),
    "ed.grid": ("Grid", "Raster"),
    "ed.onion": ("Onion skin", "Onion skin"),
    "ed.mirror_h": ("Mirror <>", "Spiegel <>"),
    "ed.mirror_v": ("Mirror ^v", "Spiegel ^v"),
    "ed.canvas": ("Canvas size", "Formaat"),
    "ed.import": ("Import", "Importeer"),
    "ed.export": ("Export", "Exporteer"),
    "ed.hp": ("HP", "HP"),
    "ed.speed": ("Speed", "Snelheid"),
    "ed.jump": ("Jump", "Sprong"),
    "ed.height": ("Height", "Grootte"),
    "ed.save": ("SAVE", "OPSLAAN"),
    "ed.rename": ("Rename attack", "Naam wijzigen"),
    "ed.dmg": ("Damage", "Schade"),
    "ed.kb": ("Knockback", "Knockback"),
    "ed.stun": ("Hitstun", "Hitstun"),
    "ed.lunge": ("Forward", "Vooruit"),
    "ed.cooldown": ("Cooldown", "Cooldown"),
    "ed.pspeed": ("Proj. speed", "Proj. snelheid"),
    "ed.pvy": ("Proj. vertical", "Proj. verticaal"),
    "ed.plife": ("Proj. lifetime", "Proj. levensduur"),
    "ed.spawn": ("Fire projectile on this frame", "Schiet projectiel op dit frame"),
    "ed.close": ("Back (Esc)", "Terug (Esc)"),
    "ed.frame_new": ("+ Frame", "+ Frame"),
    "ed.frame_dup": ("Duplicate", "Dupliceer"),
    "ed.frame_del": ("Delete", "Verwijder"),
    "ed.copy": ("Copy", "Kopieer"),
    "ed.paste": ("Paste", "Plak"),
    "ed.play": ("Play", "Speel"),
    "ed.duration": ("Duration: {v}", "Duur: {v}"),
    "ed.del_frame_t": ("Delete", "Verwijderen"),
    "ed.del_frame": ("Delete this frame?", "Dit frame verwijderen?"),
    "ed.atk_name_t": ("Name", "Naam"),
    "ed.atk_name": ("Name of the attack", "Naam van de aanval"),
    "ed.anim_size_t": ("Size", "Formaat"),
    "ed.anim_size": ("Width x height for this animation", "Breedte x hoogte voor deze animatie"),
    "ed.bad_size": ("Invalid size or not enough memory", "Ongeldig formaat of niet genoeg geheugen"),
    "ed.import_fail": ("Import failed: {e}", "Importeren mislukt: {e}"),
    "ed.saved": ("'{n}' saved", "'{n}' opgeslagen"),
    "ed.save_fail": ("Save failed: {e}", "Opslaan mislukt: {e}"),
    "ed.close_t": ("Close", "Sluiten"),
    "ed.close_q": ("Save before you go back?", "Opslaan voor je teruggaat?"),
    "ed.hit_only": ("Hitboxes can only be placed on attacks", "Hitboxen kun je alleen op aanvallen zetten"),
    "ed.num_label": ("{l} ({lo} to {hi})", "{l} ({lo} t/m {hi})"),
    "ed.ticks": ("Ticks per frame", "Ticks per frame"),
    "ed.png": ("PNG", "PNG"),
}


def set_lang(code):
    global _lang
    _lang = code if code in LANGS else "en"


def get_lang():
    return _lang


def T(key, **kw):
    pair = S.get(key)
    if pair is None:
        return key
    s = pair[LANGS.index(_lang)]
    return s.format(**kw) if kw else s


def all_forms(key):
    """Every language's text for a key (used to recognise untouched default names)."""
    return set(S[key])
