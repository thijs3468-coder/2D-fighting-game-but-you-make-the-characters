import json
import os
import tempfile
import unittest
from unittest.mock import patch

import pygame as pg

import common


class SaveCharacterReplacementTests(unittest.TestCase):
    def test_saving_replaces_old_frames_and_removes_backup_folders(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(common, "CHARS", temp_dir):
                def surface(color):
                    frame = pg.Surface((4, 4), pg.SRCALPHA)
                    frame.fill(color)
                    return frame

                fighter = {
                    "name": "Replacement Test",
                    "hp": 100,
                    "anims": {
                        "idle": {
                            "dur": 6,
                            "frames": [surface((255, 0, 0, 255)), surface((0, 255, 0, 255))],
                            "hit": [None, None],
                            "spawn": [False, False],
                        }
                    },
                }
                common.save_char(fighter)
                folder = os.path.join(temp_dir, "Replacement Test")
                # Simulate a frame that was present in a previous, longer animation.
                with open(os.path.join(folder, "idle_99.png"), "wb") as handle:
                    handle.write(b"obsolete")

                fighter["anims"]["idle"]["frames"] = [surface((0, 0, 255, 255))]
                fighter["anims"]["idle"]["hit"] = [None]
                fighter["anims"]["idle"]["spawn"] = [False]
                common.save_char(fighter)

                files = set(os.listdir(folder))
                self.assertEqual(files, {"char.json", "idle_0.png"})
                self.assertFalse(os.path.exists(folder + ".tmp"))
                self.assertFalse(os.path.exists(folder + ".bak"))
                with open(os.path.join(folder, "char.json"), encoding="utf-8") as handle:
                    metadata = json.load(handle)
                self.assertEqual(metadata["anims"]["idle"]["frames"], 1)


if __name__ == "__main__":
    unittest.main()
