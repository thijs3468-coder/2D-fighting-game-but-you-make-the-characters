"""BAT -> EXE converter.

Wraps a .bat file in a small launcher .exe (built with PyInstaller). Double-click the .exe and it runs
the embedded batch script from the folder where the .exe lives.

Usage:   py tools/bat2exe.py [file.bat] [--hidden] [--name NAME]
  --hidden   no console window (use only for scripts that need no console output)
Result:  NAME.exe next to the .bat file.   (Normally you just run BAT_TO_EXE.bat.)
"""
import os, sys, shutil, subprocess, tempfile, argparse

STUB = '''import os, sys, subprocess, tempfile
BAT = {bat!r}
HIDDEN = {hidden!r}


def main():
    base = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    text = BAT.replace("%~dp0", base.rstrip("\\\\") + "\\\\")
    fd, path = tempfile.mkstemp(suffix=".bat", prefix="b2e_")
    with os.fdopen(fd, "w", newline="") as fh:
        fh.write(text)
    flags = 0x08000000 if HIDDEN else 0  # CREATE_NO_WINDOW
    try:
        code = subprocess.call(["cmd.exe", "/c", path], cwd=base, creationflags=flags)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
    sys.exit(code)


main()
'''


def build(bat_path, name=None, hidden=False):
    bat_path = os.path.abspath(bat_path)
    if not os.path.isfile(bat_path):
        sys.exit(f"File not found: {bat_path}")
    out_dir = os.path.dirname(bat_path)
    name = name or os.path.splitext(os.path.basename(bat_path))[0]
    with open(bat_path, encoding="utf-8", errors="replace") as fh:
        text = fh.read()
    work = tempfile.mkdtemp(prefix="bat2exe_")
    try:
        stub = os.path.join(work, "launcher.py")
        with open(stub, "w", encoding="utf-8") as fh:
            fh.write(STUB.format(bat=text, hidden=hidden))
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
               "--windowed" if hidden else "--console", "--name", name,
               "--distpath", os.path.join(work, "dist"), "--workpath", os.path.join(work, "build"),
               "--specpath", work, stub]
        print("Building", name + ".exe ...")
        if subprocess.call(cmd) != 0:
            sys.exit("PyInstaller failed (see the messages above).")
        for f in os.listdir(os.path.join(work, "dist")):
            target = os.path.join(out_dir, f)
            shutil.copy(os.path.join(work, "dist", f), target)
            print("Created:", target)
            return target
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Convert a .bat file into an .exe launcher")
    ap.add_argument("bat", nargs="?", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "run_game.bat"))
    ap.add_argument("--name")
    ap.add_argument("--hidden", action="store_true")
    a = ap.parse_args()
    build(a.bat, a.name, a.hidden)
