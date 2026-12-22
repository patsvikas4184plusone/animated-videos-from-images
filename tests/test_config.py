import copy
import json
import math
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from animated_videos.assets import validate_assets
from animated_videos.cli import main
from animated_videos.config import load_script


ROOT = Path(__file__).resolve().parents[1]
POC = ROOT / "script" / "poc-script-walking-brothers-jungle-preview-11.json"


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "different-story.json"
        _, root, self.data = load_script(POC)
        self.data["asset_root"] = str(root)

    def load(self):
        self.path.write_text(json.dumps(self.data))
        return load_script(self.path)

    def test_poc_uses_same_forest_throughout_and_reveals_face_locally(self):
        _, root, data = load_script(POC)
        validate_assets(root, data)
        self.assertEqual(data["shots"][0]["start_frame"], 1)
        self.assertEqual(data["shots"][1]["end_frame"], 240)
        self.assertEqual(data["shots"][-1]["end_frame"], 384)
        self.assertEqual(data["output"], {
            "duration_seconds": 16, "fps": 24, "width": 720, "height": 1080})
        shot = data["shots"][1]
        self.assertEqual(shot["mode"], "layered_walk")
        self.assertEqual(len(shot["poses"]), 4)
        self.assertEqual(shot["hold_frames"], 11)
        self.assertTrue(shot["ground_feet"])
        self.assertTrue(shot["footstep_dust"])
        self.assertTrue(shot["footstep_leaves"])
        self.assertEqual(shot["motion"], {
            "start": [0.72, 1.38, 0.36],
            "keyframes": [{"frame": 156, "position": [0.74, 0.96, 0.32]}],
            "end": [0.75, 0.90, 0.30]})
        self.assertEqual(data["audio_tracks"][1]["start_seconds"], 5)
        scene = data["shots"][2]
        self.assertEqual(scene["start_frame"], 241)
        self.assertEqual(scene["transition_frames"], 12)
        self.assertEqual(data["shots"][0]["image"], "images/forest-image1-tree1.svg")
        self.assertEqual(shot["background"], data["shots"][0]["image"])
        self.assertEqual(scene["background"], shot["background"])
        self.assertEqual(scene["face_reveal"]["image"], "images/forest-image1-tree1-smiling1.svg")
        self.assertEqual(scene["speech"]["start_frame"], 265)
        self.assertEqual(scene["layers"][2]["reaction"]["start_frame"], 265)
        self.assertEqual(scene["layers"][3]["reaction"]["start_frame"], 267)
        for layer in scene["layers"][2:]:
            self.assertGreater(layer["reaction"]["scale_y"], 1.1)
            self.assertLessEqual(layer["reaction"]["lean_x"], -0.18)
        self.assertEqual(data["audio_tracks"][-1]["start_seconds"], 11)

    def test_poc_uses_small_leaf_patches_not_full_image_flutter(self):
        wind = self.data["environment"]["wind"]
        self.assertEqual(wind["mode"], "leaf_flutter")
        self.assertFalse(wind["all_leaves"])
        self.assertEqual(wind["amplitude_pixels"], 2.4)
        self.assertEqual(wind["period_seconds"], 3.8)
        self.assertTrue(all(max(region[2:]) <= 0.045
                            for region in wind["regions"] + wind["edge_regions"]))
        self.assertNotIn([0.28, 0.30, 0.030, 0.038], wind["regions"])
        self.assertNotIn([0.88, 0.35, 0.028, 0.035], wind["regions"])
        self.assertEqual(len(self.data["environment"]["birds"]), 3)
        self.assertEqual(len(self.data["environment"]["breeze_leaves"]), 4)

    def test_default_and_relative_assets_resolve_from_script(self):
        del self.data["asset_root"]
        _, root, _ = self.load()
        self.assertEqual(root, self.path.parent.parent / "assets" / self.path.stem)
        self.data["asset_root"] = "local-assets"
        _, root, _ = self.load()
        self.assertEqual(root, self.path.parent / "local-assets")

    def test_widescreen_project_is_separate_and_retains_scene_environment(self):
        _, root, data = load_script(
            ROOT / "script/poc-script-walking-brothers-forest-widescreen-preview-12.json")
        validate_assets(root, data)
        self.assertIn("widescreen", root.name)
        self.assertNotEqual(root, Path(self.data["asset_root"]))
        self.assertEqual(data["output"], {
            "duration_seconds": 16, "fps": 24, "width": 1920, "height": 1080})
        self.assertTrue(data["shots"][-1]["animate_environment"])
        self.assertNotIn("animate_environment", self.data["shots"][-1])

    def test_scene_environment_opt_in_requires_boolean_and_environment(self):
        self.data["shots"][-1]["animate_environment"] = "true"
        with self.assertRaisesRegex(ValueError, "must be boolean"):
            self.load()
        self.data["shots"][-1]["animate_environment"] = True
        self.load()
        del self.data["environment"]
        with self.assertRaisesRegex(ValueError, "requires a script environment"):
            self.load()

    def test_widescreen13_uses_latest_poses_and_requested_speed_ratios(self):
        _, root, data = load_script(
            ROOT / "script/poc-script-walking-brothers-forest-widescreen-preview-13.json")
        _, old_root, old = load_script(
            ROOT / "script/poc-script-walking-brothers-forest-widescreen-preview-12.json")
        validate_assets(root, data)
        self.assertNotEqual(root, old_root)
        self.assertEqual(data["output"]["duration_seconds"], 20)
        walk, old_walk = data["shots"][1], old["shots"][1]
        self.assertEqual(old_walk["hold_frames"] / walk["hold_frames"], .8)
        self.assertEqual((old_walk["end_frame"] - old_walk["start_frame"] + 1) /
                         (walk["end_frame"] - walk["start_frame"] + 1), .8)
        look, stopped = data["shots"][2:]
        self.assertIn("look-up-continuity", look["layers"][0]["image"])
        self.assertIn("stopped-looking-at-tree", stopped["layers"][0]["image"])
        self.assertEqual(look["layers"][0]["center"], stopped["layers"][0]["center"])
        self.assertEqual(look["layers"][0]["center"][0], walk["motion"]["end"][0])
        self.assertEqual(look["layers"][0]["height"], walk["motion"]["end"][2])
        self.assertEqual(stopped["speech"]["start_frame"], 325)
        for track, original in zip(data["audio_tracks"][1:], old["audio_tracks"][1:]):
            with wave.open(str(root / track["file"]), "rb") as stream:
                duration = stream.getnframes() / stream.getframerate()
            with wave.open(str(old_root / original["file"]), "rb") as stream:
                original_duration = stream.getnframes() / stream.getframerate()
            self.assertAlmostEqual(duration, original_duration / .9, delta=.06)
            self.assertGreaterEqual(track["duration_seconds"], duration)
            self.assertLessEqual(track["start_seconds"] + track["duration_seconds"], 20)

    def test_widescreen14_reacts_after_speech_and_pins_stance_contacts(self):
        _, root, data = load_script(
            ROOT / "script/poc-script-walking-brothers-forest-widescreen-preview-14.json")
        validate_assets(root, data)
        scene, = data["shots"]
        frames = scene["layers"][0]["frame_images"]
        self.assertEqual(len(frames), 432)
        self.assertEqual(data["output"]["duration_seconds"], 18)
        self.assertEqual(data["audio_tracks"][2]["start_seconds"], 10)
        self.assertEqual(scene["speech"]["start_frame"], 241)
        manifest = json.loads((root / "preparation-manifest.json").read_text())
        self.assertGreater(manifest["look_start_seconds"], manifest["speech_start_seconds"])
        standing = (root / frames[144]).read_bytes()
        self.assertEqual(standing, (root / frames[240]).read_bytes())
        self.assertEqual(standing, (root / frames[249]).read_bytes())
        self.assertNotEqual(standing, (root / frames[263]).read_bytes())
        phases = {51: 0, 105: .5, 207: .12, 258: .62}
        contacts = {}
        for frame, x, world_x, world_y in manifest["gait"]["world_space_contacts"]:
            cycle = math.floor((frame - 1) / 24 / 1.5 + phases[x])
            key = (x, cycle)
            if key in contacts:
                self.assertEqual(contacts[key], (world_x, world_y))
            contacts[key] = (world_x, world_y)
        self.assertGreater(len(contacts), 8)

    def test_widescreen15_opens_on_forest_and_uses_larger_original_characters(self):
        _, root, data = load_script(
            ROOT / "script/poc-script-walking-brothers-forest-widescreen-preview-15.json")
        validate_assets(root, data)
        opening, walk, response = data["shots"]
        self.assertEqual(opening["mode"], "still")
        self.assertEqual((opening["start_frame"], opening["end_frame"]), (1, 48))
        self.assertNotIn("layers", opening)
        self.assertEqual(walk["start_frame"], 49)
        self.assertEqual(walk["hold_frames"], 6)
        self.assertGreaterEqual(walk["motion"]["end"][2], .43)
        self.assertGreater(walk["motion"]["start"][1] - walk["motion"]["start"][2], 1)
        previous = ROOT / "assets/poc-script-walking-brothers-forest-widescreen-preview-13"
        for name in walk["poses"]:
            self.assertEqual((root / name).read_bytes(), (previous / name).read_bytes())
        self.assertEqual(response["speech"]["start_frame"], 217)
        frames = response["layers"][1]["frame_images"]
        self.assertEqual(len(frames), 192)
        self.assertEqual((root / frames[0]).read_bytes(), (root / frames[35]).read_bytes())
        self.assertNotEqual((root / frames[0]).read_bytes(), (root / frames[48]).read_bytes())
        self.assertEqual(data["audio_tracks"][2]["start_seconds"], 9)

    def test_widescreen16_slows_entrance_and_keeps_stop_endpoints_continuous(self):
        _, root, data = load_script(
            ROOT / "script/poc-script-walking-brothers-forest-widescreen-preview-16.json")
        _, old_root, old = load_script(
            ROOT / "script/poc-script-walking-brothers-forest-widescreen-preview-15.json")
        validate_assets(root, data)
        opening, walk, response = data["shots"]
        self.assertEqual(data["output"]["duration_seconds"], 19)
        self.assertEqual(opening, old["shots"][0])
        self.assertEqual(walk["hold_frames"], old["shots"][1]["hold_frames"])
        self.assertEqual(walk["motion"]["end"], old["shots"][1]["motion"]["end"])
        self.assertEqual(response["layers"][1]["center"], old["shots"][2]["layers"][1]["center"])
        self.assertEqual(response["layers"][1]["height"], old["shots"][2]["layers"][1]["height"])
        at_145 = next(key["position"] for key in walk["motion"]["keyframes"]
                      if key["frame"] == 145)
        self.assertEqual(at_145, [.535, 1.06, .49])
        self.assertEqual(walk["end_frame"], 264)
        frames = response["layers"][1]["frame_images"]
        self.assertEqual((root / frames[0]).read_bytes(), (root / "layers/walk-06.png").read_bytes())
        self.assertEqual((root / frames[-1]).read_bytes(),
                         (old_root / old["shots"][2]["layers"][1]["frame_images"][-1]).read_bytes())
        self.assertEqual(response["speech"]["start_frame"], 289)
        self.assertEqual(data["audio_tracks"][2]["start_seconds"], 12)

    def test_layer_frame_images_requires_exact_count_pngs_and_contained_paths(self):
        layer = self.data["shots"][-1]["layers"][0]
        for value in ([], "frames.png", ["layer.png"] * 143,
                      ["layer.jpg"] * 144, ["../layer.png"] * 144):
            with self.subTest(value=str(value)[:50]):
                layer["frame_images"] = value
                with self.assertRaises(ValueError):
                    self.load()
        layer["frame_images"] = ["layers/frame.png"] * 144
        self.load()

    def test_rejects_bad_settings(self):
        for field, value in [
            ("fps", True), ("fps", 24.0), ("fps", 0), ("fps", 121),
            ("width", 721), ("height", -2), ("duration_seconds", 10.01),
            ("duration_seconds", float("nan")), ("duration_seconds", 0),
        ]:
            with self.subTest(field=field, value=value):
                original = self.data["output"][field]
                self.data["output"][field] = value
                with self.assertRaises(ValueError):
                    self.load()
                self.data["output"][field] = original

    def test_rejects_gaps_overlaps_and_incomplete_timeline(self):
        for change in (
            {"start_frame": 26}, {"start_frame": 24}, {"end_frame": 239},
            {"end_frame": 241}, {"end_frame": 20},
        ):
            original = copy.deepcopy(self.data["shots"][1])
            self.data["shots"][1].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.load()
            self.data["shots"][1] = original

    def test_rejects_typos_and_fields_for_wrong_mode(self):
        self.data["shots"][0]["hold_frames"] = 3
        with self.assertRaisesRegex(ValueError, "do not apply"):
            self.load()
        del self.data["shots"][0]["hold_frames"]
        self.data["output"]["fpps"] = 24
        with self.assertRaisesRegex(ValueError, "unknown keys"):
            self.load()

    def test_rejects_asset_escape_and_duplicate_ids(self):
        self.data["shots"][0]["image"] = "../outside.png"
        with self.assertRaisesRegex(ValueError, "escapes"):
            self.load()
        self.data["shots"][0]["image"] = "images/forest-image1.svg"
        self.data["shots"][1]["id"] = self.data["shots"][0]["id"]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.load()

    def test_pose_order_is_explicit_and_unchanged(self):
        _, _, data = self.load()
        self.assertEqual(data["shots"][1]["poses"], self.data["shots"][1]["poses"])

    def test_rejects_bad_pose_sequence(self):
        self.data.pop("environment")
        self.data["shots"][1] = {
            "id": "poses", "mode": "pose_sequence", "start_frame": 25, "end_frame": 240,
            "poses": ["one.png", "two.png"], "hold_frames": 11,
            "ping_pong": False, "zoom": [1, 1]}
        shot = self.data["shots"][1]
        for field, value in [("poses", []), ("hold_frames", 0), ("ping_pong", "yes"),
                             ("zoom", [0.9, 1]), ("mode", "automatic_magic")]:
            original = shot[field]
            shot[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.load()
            shot[field] = original

    def test_rejects_audio_overrun_and_looped_dialogue(self):
        track = self.data["audio_tracks"][1]
        track["start_seconds"] = 12
        with self.assertRaisesRegex(ValueError, "extends"):
            self.load()
        track["start_seconds"] = 5
        track["loop"] = True
        with self.assertRaisesRegex(ValueError, "cannot loop"):
            self.load()

    def test_missing_audio_is_error_not_silent_fallback(self):
        self.data["audio_tracks"][0]["file"] = "audio/missing-test-input.wav"
        _, root, data = self.load()
        with self.assertRaisesRegex(ValueError, "Required asset files"):
            validate_assets(root, data)

    def test_cli_failure_has_nonzero_status(self):
        self.assertEqual(main(["validate", str(self.path)]), 1)

    def test_rejects_invalid_layer_motion(self):
        self.data["shots"][1]["motion"]["end"] = [0.5, 0.6, -1]
        with self.assertRaises(ValueError):
            self.load()

    def test_rejects_invalid_motion_keyframes(self):
        for keyframes in [
            "invalid",
            [{"frame": 25, "position": [0.5, 1.1, 0.4]}],
            [{"frame": 240, "position": [0.5, 1.1, 0.4]}],
            [{"frame": 100, "position": [0.5, 1.1, 0.4]},
             {"frame": 99, "position": [0.5, 1.0, 0.4]}],
            [{"frame": 100, "position": [0.5, 4, 0.4]}],
            [{"frame": True, "position": [0.5, 1.1, 0.4]}],
        ]:
            self.data["shots"][1]["motion"]["keyframes"] = keyframes
            with self.subTest(keyframes=keyframes), self.assertRaises(ValueError):
                self.load()

    def test_rejects_invalid_environment(self):
        original = copy.deepcopy(self.data)
        for field, value in [
            ("amplitude_pixels", 17), ("period_seconds", 0), ("period_seconds", True),
            ("regions", []), ("regions", [[0.5, 0.5, 0.4, 0.3]]),
            ("mode", ["invalid"]), ("all_leaves", "true"), ("all_leaves", 1),
            ("edge_regions", [[0.5, 0.8, 0.04, 0.04]]),
            ("edge_regions", [[0.1, 0.8, 0.09, 0.04]]),
            ("edge_regions", [[0.1, 1.1, 0.04, 0.04]]),
            ("edge_regions", [[0.1, 0.8, 0.04]]),
            ("edge_regions", "invalid"),
            ("edge_regions", [[0.1, 0.8, 0.04, 0.04]] * 25),
            ("mode", "canopy"), ("amplitude_pixels", 5),
        ]:
            self.data = copy.deepcopy(original)
            self.data["environment"]["wind"][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.load()
        for field, value in [
            ("end_frame", 385), ("start_frame", 160), ("width", 0.2),
            ("phase", float("nan")), ("start", [0.2]), ("flap_hz", True),
        ]:
            self.data = copy.deepcopy(original)
            self.data["environment"]["birds"][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.load()
        self.data = copy.deepcopy(original)
        self.data["shots"][0] = {
            "id": "prepared", "mode": "blender_scene", "start_frame": 1,
            "end_frame": 24, "blend_file": "prepared.blend"}
        with self.assertRaisesRegex(ValueError, "environment supports"):
            self.load()

    def test_rejects_invalid_all_leaf_flutter(self):
        self.data["environment"]["wind"].update(all_leaves=True, edge_regions=[])
        original = copy.deepcopy(self.data)
        for field, value in (("mode", "canopy"), ("amplitude_pixels", 4.1)):
            self.data = copy.deepcopy(original)
            self.data["environment"]["wind"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.load()

    def test_rejects_ungrounded_or_invalid_footfall_effects(self):
        original = copy.deepcopy(self.data)
        for effect in ("footstep_dust", "footstep_leaves"):
            self.data = copy.deepcopy(original)
            self.data["shots"][1].update(footstep_dust=False, footstep_leaves=False,
                                          ground_feet=False)
            self.data["shots"][1][effect] = True
            with self.assertRaisesRegex(ValueError, f"{effect} requires ground_feet"):
                self.load()
            self.data["shots"][1].update(ground_feet=True)
            self.data["shots"][1][effect] = "true"
            with self.assertRaisesRegex(ValueError, f"{effect} must be boolean"):
                self.load()

    def test_rejects_invalid_breeze_leaves(self):
        original = copy.deepcopy(self.data)
        for field, value in (("width", 0.1), ("start_frame", 0),
                             ("end_frame", 385), ("phase", float("nan")),
                             ("start", [0.2]), ("end", [1.1, 0.5])):
            self.data = copy.deepcopy(original)
            self.data["environment"]["breeze_leaves"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.load()

    def test_rejects_invalid_layered_scene(self):
        original = copy.deepcopy(self.data)
        cases = [
            ("camera", {"start": [0.2, 0.5, 1], "end": [0.5, 0.5, 1.1]}),
            ("camera", {"start": [0.5, 0.5], "end": [0.5, 0.5, 1.1]}),
            ("layers", []), ("transition_frames", 1), ("transition_frames", 145),
        ]
        for field, value in cases:
            self.data = copy.deepcopy(original)
            self.data["shots"][2][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.load()
        for field, value in (("start_frame", 240), ("end_frame", 385),
                             ("angle_degrees", 30), ("scale_y", 0.1),
                             ("lean_x", -0.51), ("lean_x", 0.51)):
            self.data = copy.deepcopy(original)
            self.data["shots"][2]["layers"][2]["reaction"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.load()
        for field, value in (("file", "audio/other.wav"), ("start_frame", 266),
                             ("region", [0.4, 0.5]), ("strength_pixels", 20)):
            self.data = copy.deepcopy(original)
            self.data["shots"][2]["speech"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.load()
        for field, value in (("image", "../outside.svg"), ("start_frame", 240),
                             ("end_frame", 385), ("region", [0.4, 0.5]),
                             ("region", [0.01, 0.5, 0.1, 0.1]),
                             ("region", [0.5, 0.5, 0, 0.1])):
            self.data = copy.deepcopy(original)
            self.data["shots"][2]["face_reveal"][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.load()


if __name__ == "__main__":
    unittest.main()
