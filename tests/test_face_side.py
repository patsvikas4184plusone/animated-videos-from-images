import importlib.util
import sys
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "forest-story-project/script"
sys.path.insert(0, str(SCRIPT))
spec = importlib.util.spec_from_file_location("face_side", SCRIPT / "correct_face_side.py")
correction = importlib.util.module_from_spec(spec)
spec.loader.exec_module(correction)
sys.path.pop(0)


class FaceSideTests(unittest.TestCase):
    def test_mask_is_localized_and_feathered(self):
        mask = correction.correction_mask()
        self.assertEqual(mask.size, (80, 178))
        self.assertEqual(mask.getpixel((0, 0)), 0)
        self.assertEqual(mask.getpixel((30, 90)), 255)
        self.assertTrue(any(0 < value < 255 for value in mask.getdata()))

    def test_correction_excludes_eyes_and_mouth_center(self):
        self.assertLess(correction.BOX[2], 578)
        self.assertLess(correction.BOX[2], correction.story.MOUTH_CENTER[0])


if __name__ == "__main__":
    unittest.main()
