"""Portable game-data folder selection and save migration for Pixel Fighter Studio.

Normal portable installs keep fighters in ``<game>/data/characters`` beside the
bundled sample fighters. A per-user ``data`` folder is used only when Windows
protects the game installation directory.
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


def _test_writable_directory(path: str) -> bool:
    """Return True only when this process can create and remove files there."""
    try:
        os.makedirs(path, exist_ok=True)
        fd, probe = tempfile.mkstemp(prefix=".pfs-write-test-", dir=path)
        os.close(fd)
        os.unlink(probe)
        return True
    except OSError:
        return False


def game_data_directory(resource_root: str, user_data_root: str) -> str:
    """Prefer the portable ``<game>/data`` folder; fall back to ``<user>/data``.

    This keeps fighters beside bundled characters for normal portable installs,
    while still avoiding Windows access-denied errors when the game is launched
    from a protected folder such as Program Files. Both locations use the same
    ``data/characters`` layout.
    """
    preferred = os.path.abspath(os.path.join(resource_root, "data"))
    if _test_writable_directory(preferred):
        return preferred

    fallback = os.path.abspath(os.path.join(user_data_root, "data"))
    if _test_writable_directory(fallback):
        return fallback

    raise OSError(
        "Pixel Fighter Studio cannot write to its character data folder.\n"
        f"Tried: {preferred}\nAnd: {fallback}\n"
        "Move/extract the game to a folder your Windows account can modify."
    )


def migrate_user_data_to_game_data(source_user_data: str, target_data: str) -> list[str]:
    """Move legacy per-user saves into the game's ``data`` directory once.

    Earlier builds stored ``characters`` and settings directly under
    ``%LOCALAPPDATA%\\PixelFighterStudio``. New builds use ``data/characters``.
    User versions replace bundled copies with the same fighter name, and the
    whole fighter folder is copied through a staging directory so removed frames
    do not survive the migration.
    """
    source_user_data = os.path.abspath(source_user_data)
    target_data = os.path.abspath(target_data)
    marker = os.path.join(target_data, ".legacy-user-data-migrated")
    if os.path.isfile(marker):
        return []
    if source_user_data == target_data:
        return []

    errors: list[str] = []
    os.makedirs(target_data, exist_ok=True)
    source_chars = os.path.join(source_user_data, "characters")
    target_chars = os.path.join(target_data, "characters")
    if os.path.isdir(source_chars):
        try:
            os.makedirs(target_chars, exist_ok=True)
            for name in os.listdir(source_chars):
                src = os.path.join(source_chars, name)
                if os.path.islink(src) or not os.path.isdir(src):
                    continue
                stage = tempfile.mkdtemp(prefix=".pfs-migrate-", dir=target_chars)
                backup = None
                try:
                    shutil.rmtree(stage)
                    shutil.copytree(
                        src, stage,
                        ignore=shutil.ignore_patterns(".DS_Store", "Thumbs.db"),
                    )
                    dst = os.path.join(target_chars, name)
                    if os.path.exists(dst):
                        backup = os.path.join(target_chars, f".{name}.migration-backup")
                        if os.path.exists(backup):
                            shutil.rmtree(backup, ignore_errors=True)
                        os.replace(dst, backup)
                    try:
                        os.replace(stage, dst)
                        stage = None
                    except Exception:
                        if backup and os.path.exists(backup) and not os.path.exists(dst):
                            os.replace(backup, dst)
                            backup = None
                        raise
                    if backup and os.path.isdir(backup):
                        shutil.rmtree(backup, ignore_errors=True)
                except OSError as exc:
                    errors.append(f"{src}: {exc}")
                finally:
                    if stage and os.path.isdir(stage):
                        shutil.rmtree(stage, ignore_errors=True)
        except OSError as exc:
            errors.append(f"{source_chars}: {exc}")

    source_bgs = os.path.join(source_user_data, "backgrounds")
    target_bgs = os.path.join(target_data, "backgrounds")
    if os.path.isdir(source_bgs):
        try:
            os.makedirs(target_bgs, exist_ok=True)
            for current, dirs, files in os.walk(source_bgs):
                dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(current, d))]
                relative = os.path.relpath(current, source_bgs)
                out_dir = target_bgs if relative == "." else os.path.join(target_bgs, relative)
                os.makedirs(out_dir, exist_ok=True)
                for filename in files:
                    src = os.path.join(current, filename)
                    if os.path.islink(src):
                        continue
                    try:
                        shutil.copyfile(src, os.path.join(out_dir, filename))
                    except OSError as exc:
                        errors.append(f"{src}: {exc}")
        except OSError as exc:
            errors.append(f"{source_bgs}: {exc}")

    # Preserve the player's settings and controller bindings over packaged defaults.
    for filename in ("settings.json", "controls.json"):
        src = os.path.join(source_user_data, filename)
        dst = os.path.join(target_data, filename)
        if os.path.isfile(src) and not os.path.islink(src):
            try:
                shutil.copyfile(src, dst)
            except OSError as exc:
                errors.append(f"{src}: {exc}")

    if not errors:
        try:
            with open(marker, "w", encoding="utf-8") as handle:
                handle.write("Legacy Pixel Fighter Studio saves migrated into data/.\n")
        except OSError as exc:
            errors.append(f"{marker}: {exc}")
    return errors
