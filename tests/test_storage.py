import os
import tempfile
import unittest

from storage import migrate_packaged_data, user_data_directory


class UserStorageTests(unittest.TestCase):
    def test_windows_prefers_local_appdata_and_creates_folder(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            local = os.path.join(temp_dir, "LocalAppData")
            roaming = os.path.join(temp_dir, "Roaming")
            result = user_data_directory(
                env={"LOCALAPPDATA": local, "APPDATA": roaming},
                platform="nt",
                home=temp_dir,
            )
            self.assertEqual(result, os.path.join(local, "PixelFighterStudio"))
            self.assertTrue(os.path.isdir(result))

    def test_falls_back_to_roaming_appdata_when_local_is_not_writable(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            local_is_file = os.path.join(temp_dir, "LocalAppData")
            with open(local_is_file, "w", encoding="utf-8") as handle:
                handle.write("not a folder")
            roaming = os.path.join(temp_dir, "Roaming")
            result = user_data_directory(
                env={"LOCALAPPDATA": local_is_file, "APPDATA": roaming},
                platform="nt",
                home=temp_dir,
            )
            self.assertEqual(result, os.path.join(roaming, "PixelFighterStudio"))
            self.assertTrue(os.path.isdir(result))

    def test_migration_copies_existing_portable_saves_without_overwriting(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            packaged = os.path.join(temp_dir, "game", "data")
            user = os.path.join(temp_dir, "user", "PixelFighterStudio")
            os.makedirs(os.path.join(packaged, "characters", "Sample"))
            os.makedirs(os.path.join(user, "characters", "Sample"))
            os.makedirs(os.path.join(packaged, "backgrounds"))
            with open(os.path.join(packaged, "characters", "Sample", "char.json"), "w") as f:
                f.write('{"name":"bundled"}')
            with open(os.path.join(user, "characters", "Sample", "char.json"), "w") as f:
                f.write('{"name":"player save"}')
            with open(os.path.join(packaged, "backgrounds", "arena.png"), "wb") as f:
                f.write(b"background")
            with open(os.path.join(packaged, "controls.json"), "w") as f:
                f.write("[]")

            errors = migrate_packaged_data(packaged, user)
            self.assertEqual(errors, [])
            with open(os.path.join(user, "characters", "Sample", "char.json")) as f:
                self.assertEqual(f.read(), '{"name":"player save"}')
            self.assertTrue(os.path.isfile(os.path.join(user, "backgrounds", "arena.png")))
            self.assertTrue(os.path.isfile(os.path.join(user, "controls.json")))
            self.assertTrue(os.path.isfile(os.path.join(user, ".packaged-data-migrated")))

    def test_completed_migration_does_not_restore_deleted_character(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            packaged = os.path.join(temp_dir, "game", "data")
            user = os.path.join(temp_dir, "user", "PixelFighterStudio")
            bundled_fighter = os.path.join(packaged, "characters", "Old Fighter")
            os.makedirs(bundled_fighter)
            os.makedirs(user)
            with open(os.path.join(bundled_fighter, "char.json"), "w") as f:
                f.write('{"name":"Old Fighter"}')
            with open(os.path.join(user, ".packaged-data-migrated"), "w") as f:
                f.write("done")

            errors = migrate_packaged_data(packaged, user)
            self.assertEqual(errors, [])
            self.assertFalse(os.path.exists(os.path.join(user, "characters", "Old Fighter")))


if __name__ == "__main__":
    unittest.main()
