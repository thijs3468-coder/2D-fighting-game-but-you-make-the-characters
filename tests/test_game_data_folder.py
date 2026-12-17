import os
import tempfile
import unittest

from storage import game_data_directory, migrate_user_data_to_game_data


class GameDataFolderTests(unittest.TestCase):
    def test_prefers_data_folder_beside_game_when_writable(self):
        with tempfile.TemporaryDirectory() as root:
            user = os.path.join(root, "user")
            result = game_data_directory(root, user)
            self.assertEqual(result, os.path.join(root, "data"))
            self.assertTrue(os.path.isdir(result))

    def test_uses_user_data_folder_when_game_root_is_not_a_directory(self):
        with tempfile.TemporaryDirectory() as root:
            blocked_root = os.path.join(root, "not-a-folder")
            with open(blocked_root, "w", encoding="utf-8") as handle:
                handle.write("file blocks a directory path")
            user = os.path.join(root, "user")
            result = game_data_directory(blocked_root, user)
            self.assertEqual(result, os.path.join(user, "data"))
            self.assertTrue(os.path.isdir(result))

    def test_legacy_user_fighters_replace_bundled_folders_completely(self):
        with tempfile.TemporaryDirectory() as root:
            old_user = os.path.join(root, "old_user")
            target = os.path.join(root, "game", "data")
            old_fighter = os.path.join(old_user, "characters", "Sample Blue")
            bundled_fighter = os.path.join(target, "characters", "Sample Blue")
            os.makedirs(old_fighter)
            os.makedirs(bundled_fighter)
            with open(os.path.join(old_fighter, "char.json"), "w", encoding="utf-8") as f:
                f.write('{"name":"Player version"}')
            with open(os.path.join(old_fighter, "idle_0.png"), "wb") as f:
                f.write(b"player frame")
            with open(os.path.join(bundled_fighter, "char.json"), "w", encoding="utf-8") as f:
                f.write('{"name":"Bundled version"}')
            with open(os.path.join(bundled_fighter, "idle_99.png"), "wb") as f:
                f.write(b"old bundled frame")
            with open(os.path.join(old_user, "settings.json"), "w", encoding="utf-8") as f:
                f.write('{"fullscreen":true}')

            errors = migrate_user_data_to_game_data(old_user, target)
            self.assertEqual(errors, [])
            with open(os.path.join(bundled_fighter, "char.json"), encoding="utf-8") as f:
                self.assertIn("Player version", f.read())
            self.assertTrue(os.path.isfile(os.path.join(bundled_fighter, "idle_0.png")))
            self.assertFalse(os.path.exists(os.path.join(bundled_fighter, "idle_99.png")))
            self.assertTrue(os.path.isfile(os.path.join(target, "settings.json")))

    def test_legacy_migration_only_runs_once(self):
        with tempfile.TemporaryDirectory() as root:
            old_user = os.path.join(root, "old_user")
            target = os.path.join(root, "game", "data")
            fighter = os.path.join(old_user, "characters", "My Fighter")
            os.makedirs(fighter)
            os.makedirs(target)
            with open(os.path.join(fighter, "char.json"), "w", encoding="utf-8") as f:
                f.write('{"name":"Original"}')
            self.assertEqual(migrate_user_data_to_game_data(old_user, target), [])
            with open(os.path.join(fighter, "char.json"), "w", encoding="utf-8") as f:
                f.write('{"name":"Changed later"}')
            self.assertEqual(migrate_user_data_to_game_data(old_user, target), [])
            migrated = os.path.join(target, "characters", "My Fighter", "char.json")
            with open(migrated, encoding="utf-8") as f:
                self.assertIn("Original", f.read())


if __name__ == "__main__":
    unittest.main()
