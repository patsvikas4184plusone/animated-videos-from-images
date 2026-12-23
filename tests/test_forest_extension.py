import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "forest-story-project/script"
sys.path.insert(0, str(SCRIPT))
spec = importlib.util.spec_from_file_location("forest_extension",
                                              SCRIPT / "append_two_forest_scenes.py")
extension = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extension)
sys.path.pop(0)


class ForestExtensionTests(unittest.TestCase):
    def test_gaze_follows_inset_appearance(self):
        scenes = [{"scene_start": .5}, {"scene_start": 13.2916666667}]
        self.assertEqual(extension.head_angle(.5, scenes), 12)
        self.assertEqual(extension.head_angle(.85, scenes), 12)
        self.assertEqual(extension.head_angle(1.6, scenes), 0)
        self.assertEqual(extension.head_angle(13.3, scenes), 0)
        self.assertEqual(extension.head_angle(14.4, scenes), 32)

    def test_sentence_slots_cover_speech_without_crossing_scene_boundaries(self):
        scenes = [{"speaker": "Tree", "text": "Sunlight helps! Water travels up.",
                   "start": 1, "duration": 6},
                  {"speaker": "Tree", "text": "Roots absorb water.",
                   "start": 9, "duration": 3}]
        lines = extension.subtitle_lines(scenes)
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0]["start"], 1)
        self.assertAlmostEqual(lines[1]["start"] + lines[1]["duration"], 7)
        self.assertEqual(lines[2]["start"], 9)
        self.assertAlmostEqual(lines[2]["start"] + lines[2]["duration"], 12)

    def test_srt_uses_existing_format_and_speaker(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dialogue.srt"
            extension.write_subtitles(path, [{"speaker": "Tree", "text": "Hello!",
                                             "start": 68.625, "duration": 2}])
            self.assertIn("00:01:08,625 --> 00:01:10,625\nTree: Hello!", path.read_text())

    def test_default_is_new_video_not_v9(self):
        self.assertEqual(len(extension.SCENES), 2)
        self.assertEqual(extension.SOURCE.name, "forest-brothers-lowered-eyes-v9")


if __name__ == "__main__":
    unittest.main()
