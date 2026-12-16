"""Writable per-user storage helpers for Pixel Fighter Studio.

The game executable may be extracted to or installed in a Windows-protected
folder. Writable saves therefore belong in the current user's application-data
folder, never beside the executable by default.
"""
from __future__ import annotations

import os
import shutil
import tempfile
from typing import Mapping


def user_data_directory(
    app_name: str = "PixelFighterStudio",
    *,
    env: Mapping[str, str] | None = None,
    platform: str | None = None,
    home: str | None = None,
    resource_root: str | None = None,
) -> str:
    """Return a directory that this user can write to, creating it if needed.

    Windows prefers LOCALAPPDATA, then APPDATA. Other platforms honour
    XDG_DATA_HOME and otherwise use ~/.local/share. A portable data folder is
    only used as a last resort if the normal user locations are unavailable.
    """
    env = os.environ if env is None else env
    platform = os.name if platform is None else platform
    home = os.path.expanduser("~") if home is None else home

    if platform == "nt":
        bases = [
            env.get("LOCALAPPDATA"),
            env.get("APPDATA"),
            os.path.join(home, "AppData", "Local"),
        ]
    elif platform == "darwin":
        bases = [
            env.get("XDG_DATA_HOME"),
            os.path.join(home, "Library", "Application Support"),
            os.path.join(home, ".local", "share"),
        ]
    else:
        bases = [env.get("XDG_DATA_HOME"), os.path.join(home, ".local", "share")]

    candidates = []
    for base in bases:
        if base:
            candidate = os.path.abspath(os.path.join(os.path.expandvars(base), app_name))
            if candidate not in candidates:
                candidates.append(candidate)

    # Last resort for portable copies placed in a writable folder.
    if resource_root:
        candidate = os.path.abspath(os.path.join(resource_root, "userdata"))
        if candidate not in candidates:
            candidates.append(candidate)

    failures = []
    for candidate in candidates:
        try:
            os.makedirs(candidate, exist_ok=True)
            fd, probe = tempfile.mkstemp(prefix=".pfs-write-test-", dir=candidate)
            os.close(fd)
            os.unlink(probe)
            return candidate
        except OSError as exc:
            failures.append(f"{candidate}: {exc}")

    details = "\n".join(failures) if failures else "No writable folder candidates were found."
    raise OSError(
        "Pixel Fighter Studio could not create a writable save folder. "
        "Check your Windows user profile permissions. Tried:\n" + details
    )


def migrate_packaged_data(source_data: str, user_data: str) -> list[str]:
    """Copy bundled defaults to user storage once, without overwriting saves.

    Existing character folders and settings in the old portable ``data`` folder
    are preserved during the first migration. The marker prevents a fighter
    deliberately deleted by the player from being copied back on later starts.
    """
    source_data = os.path.abspath(source_data)
    user_data = os.path.abspath(user_data)
    marker = os.path.join(user_data, ".packaged-data-migrated")
    if os.path.isfile(marker):
        return []

    errors: list[str] = []
    os.makedirs(user_data, exist_ok=True)

    for folder_name in ("characters", "backgrounds"):
        source = os.path.join(source_data, folder_name)
        target = os.path.join(user_data, folder_name)
        if not os.path.isdir(source):
            continue
        try:
            os.makedirs(target, exist_ok=True)
            for current, dirs, files in os.walk(source):
                relative = os.path.relpath(current, source)
                out_dir = target if relative == "." else os.path.join(target, relative)
                os.makedirs(out_dir, exist_ok=True)
                # Avoid traversing symbolic-link directories from packaged data.
                dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(current, d))]
                for filename in files:
                    src_file = os.path.join(current, filename)
                    dst_file = os.path.join(out_dir, filename)
                    if os.path.islink(src_file) or os.path.exists(dst_file):
                        continue
                    try:
                        # copyfile deliberately does not preserve read-only source
                        # permission bits that could make a copied save unwritable.
                        shutil.copyfile(src_file, dst_file)
                    except OSError as exc:
                        errors.append(f"{src_file}: {exc}")
        except OSError as exc:
            errors.append(f"{source}: {exc}")

    for filename in ("settings.json", "controls.json"):
        src_file = os.path.join(source_data, filename)
        dst_file = os.path.join(user_data, filename)
        if os.path.isfile(src_file) and not os.path.exists(dst_file):
            try:
                shutil.copyfile(src_file, dst_file)
            except OSError as exc:
                errors.append(f"{src_file}: {exc}")

    if not errors:
        try:
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write("Pixel Fighter Studio user-data migration complete.\n")
        except OSError as exc:
            errors.append(f"{marker}: {exc}")
    return errors
