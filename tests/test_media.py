"""Real media-tool tests; synthetic tones are fixtures, never story voices."""

import array
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from animated_videos.audio import mix_audio, validate_audio
from animated_videos.blender.runner import render_shots
from animated_videos.encoding import encode, verify_video
from animated_videos.pipeline import render


FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")
BLENDER = shutil.which("blender")


def tone(path, duration=0.1):
    samples = array.array("h", (
        round(12000 * math.sin(2 * math.pi * 440 * i / 48000))
        for i in range(round(48000 * duration))
    ))
    if sys.byteorder != "little":
        samples.byteswap()
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        stream.writeframes(samples.tobytes())


def png(path, color, width=100, height=150, transparent=False, textured=False,
        texture_height=0.4):
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(
            ">I", zlib.crc32(name + data) & 0xFFFFFFFF
        )
    # A contrasting border makes unintended Blender cropping detectable.
    rows = []
    for y in range(height):
        values = []
        for x in range(width):
            border = x < 10 or y < 10 or x >= width - 10 or y >= height - 10
            if transparent:
                values.append(bytes((*color, 0 if border else 255)))
            elif textured and y < height * texture_height and not border and x % 8 < 4:
                values.append(bytes((0, 0, 255)))
            else:
                values.append(bytes((255, 0, 0) if border else color))
        row = b"".join(values)
        rows.append(b"\0" + row)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8,
                                   6 if transparent else 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b"")
    )


@unittest.skipUnless(FFMPEG and FFPROBE, "FFmpeg and FFprobe required")
class AudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        tone(self.root / "tone.wav")
        self.track = {
            "id": "test-line", "file": "tone.wav", "start_seconds": 0.5,
            "duration_seconds": 0.2, "gain_db": 0, "loop": False, "text": "Test",
        }

    def test_rejects_long_dialogue_instead_of_truncating(self):
        self.track["duration_seconds"] = 0.05
        with self.assertRaisesRegex(ValueError, "will not be clipped"):
            validate_audio(self.root, [self.track], FFPROBE)

    def test_short_audio_ends_naturally_and_starts_at_requested_time(self):
        validate_audio(self.root, [self.track], FFPROBE)
        result = mix_audio(
            self.root, {"output": {"duration_seconds": 1}, "audio_tracks": [self.track]},
            self.root, FFMPEG,
        )
        with wave.open(str(result), "rb") as stream:
            self.assertEqual(stream.getparams()[:3], (2, 2, 48000))
            self.assertEqual(stream.getnframes(), 48000)
            values = array.array("h", stream.readframes(48000))
            if sys.byteorder != "little":
                values.byteswap()
        self.assertEqual(max(abs(v) for v in values[:47000]), 0)
        self.assertGreater(max(abs(v) for v in values[49000:55000]), 1000)
        self.assertEqual(max(abs(v) for v in values[60000:]), 0)

    def test_looping_ambience_fills_slot(self):
        self.track.pop("text")
        self.track.update(loop=True, start_seconds=0, duration_seconds=1)
        result = mix_audio(
            self.root, {"output": {"duration_seconds": 1}, "audio_tracks": [self.track]},
            self.root, FFMPEG,
        )
        with wave.open(str(result), "rb") as stream:
            stream.setpos(40000)
            samples = array.array("h", stream.readframes(1000))
        self.assertGreater(max(abs(v) for v in samples), 1000)


@unittest.skipUnless(FFMPEG and FFPROBE and BLENDER, "Blender, FFmpeg and FFprobe required")
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        png(self.root / "one.png", (0, 255, 0))
        png(self.root / "two.png", (0, 0, 255))
        tone(self.root / "line.wav")
        self.settings = {"duration_seconds": 1, "fps": 24, "width": 64, "height": 96}
        self.data = {
            "schema_version": 1, "title": "Different story", "asset_root": str(self.root),
            "output": self.settings,
            "shots": [
                {"id": "opening", "mode": "still", "image": "one.png",
                 "start_frame": 1, "end_frame": 6},
                {"id": "walking", "mode": "pose_sequence", "poses": ["one.png", "two.png"],
                 "start_frame": 7, "end_frame": 24, "hold_frames": 3, "ping_pong": True},
            ],
            "audio_tracks": [
                {"id": "line", "file": "line.wav", "start_seconds": 0.5,
                 "duration_seconds": 0.5, "gain_db": -3, "loop": False, "text": "Test"}
            ],
        }

    def test_real_pipeline_with_supplied_audio_and_second_script(self):
        script = self.root / "another-story.json"
        script.write_text(json.dumps(self.data))
        target = render(script, output_root=self.root / "outputs")
        self.assertEqual(target.name, "video.mp4")
        self.assertEqual(target.parent.parent.name, "another-story")
        report = verify_video(target, self.settings, FFPROBE, expect_audio=True)
        self.assertEqual(len(report["streams"]), 2)
        manifest = json.loads((target.parent / "manifest.json").read_text())
        self.assertEqual(manifest["status"], "complete")
        self.assertEqual(len(list((target.parent / "frames").glob("*.png"))), 24)
        result = subprocess.run(
            [FFMPEG, "-v", "error", "-i", str(target.parent / "frames" / "000001.png"),
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            check=True, capture_output=True,
        ).stdout
        self.assertEqual(tuple(result[:3]), (255, 0, 0), "FIT must retain the source border")
        center = (48 * 64 + 32) * 3
        self.assertEqual(tuple(result[center:center + 3]), (0, 255, 0))
        self.assertNotEqual(
            (target.parent / "frames" / "000007.png").read_bytes(),
            (target.parent / "frames" / "000010.png").read_bytes(),
            "Pose sequence must actually change images",
        )

    def test_prepared_blender_scene_uses_source_animation_and_timeline_numbering(self):
        blend = self.root / "prepared.blend"
        expression = (
            "import bpy; s=bpy.context.scene; s.render.engine='BLENDER_WORKBENCH'; "
            "s.render.fps=24; s.frame_start=11; s.frame_end=34; "
            "o=bpy.data.objects['Cube']; o.location.x=-1; "
            "o.keyframe_insert(data_path='location', frame=11); o.location.x=1; "
            "o.keyframe_insert(data_path='location', frame=34); "
            f"bpy.ops.wm.save_as_mainfile(filepath={str(blend)!r})"
        )
        subprocess.run(
            [BLENDER, "--background", "--factory-startup", "--python-exit-code", "1",
             "--python-expr", expression], check=True, capture_output=True,
        )
        self.data["shots"] = [
            {"id": "rigged", "mode": "blender_scene", "blend_file": "prepared.blend",
             "start_frame": 1, "end_frame": 24, "source_start_frame": 11},
        ]
        run_dir = self.root / "prepared-output"
        (run_dir / "frames").mkdir(parents=True)
        render_shots(self.root, self.data, {}, run_dir, BLENDER)
        target = encode(run_dir, self.settings, FFMPEG)
        verify_video(target, self.settings, FFPROBE, expect_audio=False)
        self.assertEqual(len(list((run_dir / "frames").glob("*.png"))), 24)
        self.assertNotEqual(
            (run_dir / "frames" / "000001.png").read_bytes(),
            (run_dir / "frames" / "000024.png").read_bytes(),
        )

    def test_failed_blender_run_retains_failure_manifest_and_logs(self):
        (self.root / "one.png").write_text("invalid image")
        script = self.root / "bad-media.json"
        script.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Command failed"):
            render(script, visual_only=True, output_root=self.root / "outputs")
        manifests = list((self.root / "outputs").glob("*/*/manifest.json"))
        self.assertEqual(len(manifests), 1)
        self.assertEqual(json.loads(manifests[0].read_text())["status"], "failed")

    def test_layered_walk_advances_and_shrinks_without_moving_background(self):
        png(self.root / "layer.png", (0, 0, 255), transparent=True)
        self.data["shots"] = [
            {"id": "forward", "mode": "layered_walk", "background": "one.png",
             "poses": ["layer.png", "layer.png"], "start_frame": 1, "end_frame": 24,
             "hold_frames": 6, "ground_feet": True,
             "motion": {"start": [0.6, 0.94, 0.6], "end": [0.5, 0.60, 0.3]}}
        ]
        script = self.root / "forward.json"
        script.write_text(json.dumps(self.data))
        target = render(script, output_root=self.root / "outputs")
        boxes = []
        for frame in (1, 12, 24):
            raw = subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout
            self.assertEqual(tuple(raw[:3]), (255, 0, 0), "Background must stay stationary")
            points = [(i % 64, i // 64) for i in range(64 * 96)
                      if raw[i * 3 + 2] > 200 and raw[i * 3] < 20 and raw[i * 3 + 1] < 20]
            self.assertTrue(points)
            boxes.append((max(y for _, y in points),
                          max(y for _, y in points) - min(y for _, y in points)))
        self.assertGreater(boxes[0][0], boxes[1][0])
        self.assertGreater(boxes[1][0], boxes[2][0])
        self.assertGreater(boxes[0][1], boxes[2][1] * 1.7)
        self.assertLessEqual(abs(boxes[0][0] - round(0.94 * 96)), 2)
        self.assertLessEqual(abs(boxes[2][0] - round(0.60 * 96)), 2)

    def test_layered_walk_rejects_opaque_whole_frames(self):
        self.data["shots"] = [
            {"id": "forward", "mode": "layered_walk", "background": "one.png",
             "poses": ["two.png", "two.png"], "start_frame": 1, "end_frame": 24,
             "hold_frames": 6,
             "motion": {"start": [0.6, 0.94, 0.6], "end": [0.5, 0.60, 0.3]}}
        ]
        script = self.root / "opaque.json"
        script.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Command failed"):
            render(script, output_root=self.root / "outputs")

    def test_walk_enters_from_below_without_full_body_pop_in(self):
        png(self.root / "layer.png", (0, 0, 255), transparent=True)
        self.data["shots"] = [
            {"id": "entrance", "mode": "layered_walk", "background": "one.png",
             "poses": ["layer.png", "layer.png"], "start_frame": 1, "end_frame": 24,
             "hold_frames": 6, "ground_feet": True,
             "motion": {
                 "start": [0.6, 1.6, 0.5],
                 "keyframes": [{"frame": 18, "position": [0.6, 0.94, 0.5]}],
                 "end": [0.59, 0.9, 0.46],
             }}
        ]
        script = self.root / "entrance.json"
        script.write_text(json.dumps(self.data))
        target = render(script, output_root=self.root / "outputs")
        counts = []
        for frame in (1, 8, 18, 24):
            raw = subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout
            points = [(i % 64, i // 64) for i in range(64 * 96)
                      if raw[i * 3 + 2] > 200 and raw[i * 3] < 20 and raw[i * 3 + 1] < 20]
            counts.append(len(points))
            self.assertEqual(tuple(raw[:3]), (255, 0, 0))
            if frame == 8:
                self.assertTrue(points)
                self.assertGreater(min(y for _, y in points), 65)
                self.assertEqual(max(y for _, y in points), 95)
            if frame == 18:
                self.assertLessEqual(abs(max(y for _, y in points) - round(0.94 * 96)), 2)
        self.assertEqual(counts[0], 0, "Both characters must start outside the image")
        self.assertGreater(counts[1], 0, "Entrance must reveal a partial character")
        self.assertGreater(counts[2], counts[1])
        self.assertGreater(counts[3], 0)

    def test_environment_animates_canopy_and_birds_without_moving_ground(self):
        png(self.root / "canopy.png", (0, 255, 0), textured=True)
        self.data["shots"] = [
            {"id": "opening", "mode": "still", "image": "canopy.png",
             "start_frame": 1, "end_frame": 6},
            {"id": "continuation", "mode": "still", "image": "canopy.png",
             "start_frame": 7, "end_frame": 24},
        ]
        self.data["environment"] = {
            "wind": {"amplitude_pixels": 3, "period_seconds": 2,
                     "regions": [[0.5, 0.2, 0.4, 0.2]]},
            "birds": [
                {"start_frame": 2, "end_frame": 22, "start": [0.25, 0.48],
                 "end": [0.75, 0.48], "width": 0.04, "flap_hz": 2, "phase": 0},
            ],
        }
        script = self.root / "forest.json"
        script.write_text(json.dumps(self.data))
        target = render(script, output_root=self.root / "outputs")
        images = []
        for frame in (1, 12, 24):
            images.append(subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout)
        self.assertEqual(images[0][60 * 64 * 3:], images[1][60 * 64 * 3:])
        self.assertEqual(images[0][60 * 64 * 3:], images[2][60 * 64 * 3:])
        self.assertNotEqual(images[0][:35 * 64 * 3], images[1][:35 * 64 * 3])
        bird_area = slice(43 * 64 * 3, 50 * 64 * 3)
        self.assertNotEqual(images[0][bird_area], images[1][bird_area])
        self.assertEqual(images[0][bird_area], images[2][bird_area])

        # A continuous shot must generate the same forest at global frame 7 as a cut.
        original = (target.parent / "forest" / "000007.png").read_bytes()
        self.data["shots"] = [
            {"id": "continuous", "mode": "still", "image": "canopy.png",
             "start_frame": 1, "end_frame": 24},
        ]
        script.write_text(json.dumps(self.data))
        continuous = render(script, visual_only=True, output_root=self.root / "outputs")
        self.assertEqual(original, (continuous.parent / "forest" / "000007.png").read_bytes())

    def test_all_leaf_flutter_covers_image_preserves_nonleaves_and_survives_cut(self):
        png(self.root / "foliage.png", (0, 255, 0), width=128, height=192,
            textured=True, texture_height=1)
        self.settings.update(width=128, height=192)
        self.data["shots"] = [
            {"id": "foliage", "mode": "still", "image": "foliage.png",
             "start_frame": 1, "end_frame": 24}
        ]
        self.data["environment"] = {
            "wind": {"mode": "leaf_flutter", "all_leaves": True,
                     "amplitude_pixels": 2.4, "period_seconds": 3.8,
                     "regions": [[0.5, 0.1, 0.02, 0.02]]},
            "birds": [],
        }
        script = self.root / "foliage.json"
        script.write_text(json.dumps(self.data))
        target = render(script, visual_only=True, output_root=self.root / "outputs")
        images = [
            subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout for frame in (1, 24)
        ]
        changes = {i // 3 for i, (a, b) in enumerate(zip(*images)) if abs(a - b) > 2}
        for row in range(3):
            for col in range(3):
                self.assertTrue(any(
                    (p // 128) * 3 // 192 == row and (p % 128) * 3 // 128 == col
                    for p in changes), (row, col))
        # Red border (bark proxy) and blue stripes (sky proxy) must not warp.
        for y in range(192):
            for x in range(128):
                if x < 10 or y < 10 or x >= 118 or y >= 182 or x % 8 < 4:
                    pixel = (y * 128 + x) * 3
                    expected = bytes((255, 0, 0) if (
                        x < 10 or y < 10 or x >= 118 or y >= 182) else (0, 0, 255))
                    self.assertEqual(images[0][pixel:pixel + 3], expected)
                    self.assertEqual(images[1][pixel:pixel + 3], expected)
        original = (target.parent / "forest" / "000007.png").read_bytes()
        self.data["shots"] = [
            {"id": "opening", "mode": "still", "image": "foliage.png",
             "start_frame": 1, "end_frame": 6},
            {"id": "continuation", "mode": "still", "image": "foliage.png",
             "start_frame": 7, "end_frame": 24},
        ]
        script.write_text(json.dumps(self.data))
        cut = render(script, visual_only=True, output_root=self.root / "outputs")
        self.assertEqual(original, (cut.parent / "forest" / "000007.png").read_bytes())

    def test_layered_scene_helpers_ease_reactions_and_follow_audio_silence(self):
        module = Path(__file__).resolve().parents[1] / "src/animated_videos/blender"
        expression = (
            f"import sys; sys.path.insert(0, {str(module)!r}); "
            "from layered_scene import ease, draw_layer, speech_levels; import numpy as np; "
            "values=[ease(i/100) for i in range(101)]; "
            "assert values[0]==0 and values[-1]==1; "
            "assert all(a<=b for a,b in zip(values,values[1:])); "
            "assert values[1]<0.00002 and 1-values[-2]<0.00002; "
            f"levels=speech_levels({{'file': {str(self.root / 'line.wav')!r}, 'start_frame': 1}}, 24, 24); "
            "assert levels[:3].max()>0; assert np.all(levels[3:]==0); "
            "source=np.zeros((40,40,4),dtype=np.float32); source[5:15,10:30]=[1,0,0,1]; "
            "layer={'center':[.5,.5],'height':.5,'pivot':[.5,.5],"
            "'reaction':{'start_frame':9,'end_frame':18,'angle_degrees':-10,'scale_y':.9}}; "
            "a=np.zeros((96,64,4),dtype=np.float32); b=a.copy(); c=a.copy(); d=a.copy(); "
            "draw_layer(a,source,layer,1); draw_layer(b,source,layer,9); "
            "draw_layer(c,source,layer,18); draw_layer(d,source,layer,24); "
            "assert np.array_equal(a,b); assert not np.array_equal(a,c); "
            "assert np.array_equal(c,d); assert not c[60:,:,:3].any()"
        )
        subprocess.run(
            [BLENDER, "--background", "--factory-startup", "--threads", "4",
             "--python-exit-code", "1", "--python-expr", expression],
            check=True, capture_output=True,
        )

    def test_layered_scene_transition_reactions_and_speech(self):
        png(self.root / "head.png", (0, 0, 255), transparent=True)
        self.data["shots"] = [
            {"id": "opening", "mode": "still", "image": "one.png",
             "start_frame": 1, "end_frame": 6},
            {
                "id": "reaction", "mode": "layered_scene", "background": "two.png",
                "start_frame": 7, "end_frame": 24, "transition_frames": 4,
                "camera": {"start": [0.5, 0.5, 1], "end": [0.49, 0.49, 1.06]},
                "layers": [
                    {"image": "head.png", "center": [0.6, 0.7], "height": 0.4,
                     "pivot": [0.5, 0.8],
                     "reaction": {"start_frame": 9, "end_frame": 18,
                                  "angle_degrees": -10, "scale_y": 0.9}}
                ],
                "speech": {"file": "line.wav", "start_frame": 9,
                           "region": [0.5, 0.5, 0.1, 0.1], "strength_pixels": 4},
            },
        ]
        self.data["audio_tracks"][0].update(start_seconds=8 / 24, duration_seconds=0.2)
        script = self.root / "reaction.json"
        script.write_text(json.dumps(self.data))
        target = render(script, output_root=self.root / "outputs")
        def raw(frame):
            return subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout
        self.assertEqual(raw(6), raw(7), "Transition must begin at the preceding composition")
        self.assertNotEqual(raw(7), raw(10))
        self.assertNotEqual(raw(10), raw(24))
        self.assertTrue((target.parent / "reaction" / "000024.png").is_file())
        self.assertTrue((target.parent / "shot-000007.blend").is_file())
        self.assertEqual(self.data["shots"][1]["layers"][0]["image"], "head.png",
                         "Runner must not mutate script data when resolving nested assets")
        self.data["shots"][1]["layers"][0]["image"] = "one.png"
        script.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Command failed"):
            render(script, output_root=self.root / "outputs")

    def test_face_reveal_changes_only_its_feathered_region(self):
        png(self.root / "head.png", (255, 255, 0), transparent=True)
        self.data["shots"] = [
            {"id": "opening", "mode": "still", "image": "one.png",
             "start_frame": 1, "end_frame": 6},
            {"id": "reveal", "mode": "layered_scene", "background": "one.png",
             "start_frame": 7, "end_frame": 24,
             "camera": {"start": [0.5, 0.5, 1], "end": [0.5, 0.5, 1]},
             "face_reveal": {"image": "two.png", "region": [0.5, 0.4, 0.15, 0.15],
                             "start_frame": 9, "end_frame": 18},
             "layers": [{"image": "head.png", "center": [0.8, 0.8], "height": 0.2,
                         "pivot": [0.5, 0.5]}]},
        ]
        script = self.root / "face-reveal.json"
        script.write_text(json.dumps(self.data))
        target = render(script, visual_only=True, output_root=self.root / "outputs")

        def raw(frame):
            return subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout

        before, during, after = (raw(frame) for frame in (9, 14, 18))
        center = (38 * 64 + 32) * 3
        self.assertGreater(before[center + 1], during[center + 1])
        self.assertGreater(during[center + 1], after[center + 1])
        self.assertGreater(after[center + 2], during[center + 2])
        for y in range(96):
            for x in range(64):
                if ((x / 64 - 0.5) / 0.15) ** 2 + ((y / 96 - 0.4) / 0.15) ** 2 >= 1:
                    pixel = (y * 64 + x) * 3
                    self.assertEqual(before[pixel:pixel + 3], after[pixel:pixel + 3])
        self.assertEqual(raw(18), raw(24))

    def test_layered_scene_environment_is_opt_in_and_uses_global_time(self):
        png(self.root / "head.png", (255, 255, 0), transparent=True)
        self.data["environment"] = {
            "wind": {"mode": "leaf_flutter", "amplitude_pixels": 0,
                     "period_seconds": 4, "regions": [[0.3, 0.2, 0.1, 0.1]]},
            "birds": [{"start_frame": 1, "end_frame": 24, "start": [0.2, 0.3],
                       "end": [0.8, 0.3], "width": 0.05, "flap_hz": 2, "phase": 0}],
            "breeze_leaves": [{"start_frame": 1, "end_frame": 24,
                              "start": [0.3, 0.3], "end": [0.6, 0.6],
                              "width": 0.035, "phase": 1}],
        }
        self.data["shots"] = [{
            "id": "forest-scene", "mode": "layered_scene", "background": "one.png",
            "start_frame": 1, "end_frame": 24, "animate_environment": True,
            "camera": {"start": [0.5, 0.5, 1], "end": [0.5, 0.5, 1]},
            "layers": [{"image": "head.png", "center": [0.8, 0.8], "height": 0.2,
                        "pivot": [0.5, 0.5]}],
        }]
        script = self.root / "forest-scene.json"
        script.write_text(json.dumps(self.data))
        target = render(script, visual_only=True, output_root=self.root / "outputs")

        def raw(frame):
            return subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout

        first, middle, last = (raw(frame) for frame in (1, 12, 24))
        self.assertNotEqual(first, middle)
        self.assertEqual(first, last, "Particles fade at their global endpoints")
        self.data["shots"][0]["animate_environment"] = False
        script.write_text(json.dumps(self.data))
        target = render(script, visual_only=True, output_root=self.root / "outputs")
        self.assertEqual(raw(1), raw(12))

    def test_layered_scene_streams_the_exact_frame_image_without_mutating_sources(self):
        png(self.root / "head-one.png", (0, 0, 255), transparent=True)
        png(self.root / "head-two.png", (255, 255, 0), transparent=True)
        frames = ["head-one.png", "head-two.png"] * 12
        self.data["shots"] = [{
            "id": "frame-layers", "mode": "layered_scene", "background": "one.png",
            "start_frame": 1, "end_frame": 24,
            "camera": {"start": [.5, .5, 1], "end": [.5, .5, 1]},
            "layers": [{"image": frames[0], "frame_images": frames.copy(),
                        "center": [.5, .5], "height": .6, "pivot": [.5, .5]}],
        }]
        script = self.root / "frame-layers.json"
        script.write_text(json.dumps(self.data))
        target = render(script, visual_only=True, output_root=self.root / "outputs")

        def raw(frame):
            return subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout

        self.assertEqual(raw(1), raw(3))
        self.assertEqual(raw(2), raw(24))
        self.assertNotEqual(raw(1), raw(2))
        self.assertEqual(self.data["shots"][0]["layers"][0]["frame_images"], frames)

    def test_poc_heads_lift_toward_tree_independently_of_camera(self):
        project = Path(__file__).resolve().parents[1]
        module = project / "src/animated_videos/blender"
        script = project / "script/poc-script-walking-brothers-jungle-preview-11.json"
        expression = f"""
import sys, json
from pathlib import Path
sys.path.insert(0, {str(module)!r})
import numpy as np
from layered_scene import draw_layer, load_pixels
script = Path({str(script)!r})
data = json.loads(script.read_text())
root = (script.parent / data['asset_root']).resolve()
scene = data['shots'][2]
for layer in scene['layers'][2:]:
    source = load_pixels(str(root / layer['image']))
    images = []
    for frame in (264, layer['reaction']['end_frame'], 384):
        canvas = np.zeros((1080, 720, 4), dtype=np.float32)
        draw_layer(canvas, source, layer, frame)
        images.append(canvas)
    def bounds(image):
        rows, cols = np.nonzero(image[:,:,:3].max(axis=2) > 0.05)
        return rows.min(), cols.min(), rows.mean(), cols.mean()
    initial, raised = bounds(images[0]), bounds(images[1])
    assert initial[0] - raised[0] >= 5, (layer['image'], initial, raised)
    assert initial[2] - raised[2] >= 2, (layer['image'], initial, raised)
    assert initial[3] - raised[3] >= 9, (layer['image'], initial, raised)
    assert np.array_equal(images[1], images[2]), 'Listening pose must hold'
    print(layer['image'], 'top rise:', initial[0]-raised[0],
          'center rise:', initial[2]-raised[2], 'turn left:', initial[3]-raised[3])
"""
        result = subprocess.run(
            [BLENDER, "--background", "--factory-startup", "--threads", "4",
             "--python-exit-code", "1", "--python-expr", expression],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_edge_leaf_flutter_moves_both_sides_without_moving_center(self):
        png(self.root / "edge-leaves.png", (0, 255, 0), textured=True)
        self.settings.update(width=256, height=384)
        self.data["shots"] = [
            {"id": "edges", "mode": "still", "image": "edge-leaves.png",
             "start_frame": 1, "end_frame": 24}
        ]
        self.data["environment"] = {
            "wind": {"mode": "leaf_flutter", "amplitude_pixels": 2.4,
                     "period_seconds": 2, "regions": [[0.5, 0.1, 0.02, 0.02]],
                     "edge_regions": [[0.14, 0.25, 0.055, 0.08],
                                      [0.86, 0.25, 0.055, 0.08],
                                      [0.10, 0.75, 0.06, 0.08],
                                      [0.90, 0.75, 0.06, 0.08]]},
            "birds": [],
        }
        script = self.root / "edges.json"
        script.write_text(json.dumps(self.data))
        target = render(script, visual_only=True, output_root=self.root / "outputs")
        images = [
            subprocess.run(
                [FFMPEG, "-v", "error", "-i",
                 str(target.parent / "frames" / f"{frame:06d}.png"),
                 "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                check=True, capture_output=True,
            ).stdout for frame in (1, 12)
        ]
        changes = {i // 3 for i, (a, b) in enumerate(zip(*images)) if a != b}
        self.assertTrue(any(pixel % 256 < 51 for pixel in changes))
        self.assertTrue(any(pixel % 256 > 205 for pixel in changes))
        self.assertTrue(all(pixel % 256 < 51 or pixel % 256 > 205
                            or pixel // 256 < 50 for pixel in changes))

    def test_soil_puffs_are_local_and_fade_instead_of_trailing_the_boys(self):
        png(self.root / "layer.png", (0, 0, 255), transparent=True)
        self.settings.update(width=128, height=192)
        self.data["shots"] = [
            {"id": "soil", "mode": "layered_walk", "background": "one.png",
             "poses": ["layer.png", "layer.png"], "start_frame": 1, "end_frame": 24,
             "hold_frames": 11, "ground_feet": True, "footstep_dust": True,
             "motion": {"start": [0.55, 0.9, 0.5], "end": [0.54, 0.88, 0.48]}}
        ]
        script = self.root / "soil.json"
        script.write_text(json.dumps(self.data))
        with_dust = render(script, visual_only=True, output_root=self.root / "outputs")
        self.data["shots"][0]["footstep_dust"] = False
        script.write_text(json.dumps(self.data))
        without_dust = render(script, visual_only=True, output_root=self.root / "outputs")
        for frame in (1, 7, 14):
            images = []
            for target in (with_dust, without_dust):
                images.append(subprocess.run(
                    [FFMPEG, "-v", "error", "-i",
                     str(target.parent / "frames" / f"{frame:06d}.png"),
                     "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                    check=True, capture_output=True,
                ).stdout)
            if frame == 7:
                self.assertNotEqual(images[0], images[1])
                self.assertEqual(images[0][:150 * 128 * 3], images[1][:150 * 128 * 3])
            else:
                self.assertEqual(images[0], images[1], "Soil must fade to zero between footfalls")

    def test_breeze_and_footfall_leaves_are_local_move_and_fade(self):
        png(self.root / "layer.png", (0, 0, 255), transparent=True)
        self.settings.update(width=128, height=192)
        shot = {
            "id": "leaves", "mode": "layered_walk", "background": "one.png",
            "poses": ["layer.png", "layer.png"], "start_frame": 1, "end_frame": 24,
            "hold_frames": 11, "ground_feet": True, "footstep_leaves": True,
            "motion": {"start": [0.55, 0.9, 0.5], "end": [0.54, 0.88, 0.48]},
        }
        self.data["shots"] = [shot]
        self.data["environment"] = {
            "wind": {"amplitude_pixels": 0, "period_seconds": 4,
                     "regions": [[0.5, 0.2, 0.1, 0.1]]},
            "birds": [],
            "breeze_leaves": [
                {"start_frame": 2, "end_frame": 22, "start": [0.7, 0.2],
                 "end": [0.8, 0.3], "width": 0.035, "phase": 1.0}
            ],
        }
        script = self.root / "leaves.json"
        script.write_text(json.dumps(self.data))
        with_leaves = render(script, visual_only=True, output_root=self.root / "outputs")
        shot["footstep_leaves"] = False
        self.data["environment"]["breeze_leaves"] = []
        script.write_text(json.dumps(self.data))
        without_leaves = render(script, visual_only=True, output_root=self.root / "outputs")
        areas = {}
        for frame in (1, 7, 12, 21):
            images = []
            for target in (with_leaves, without_leaves):
                images.append(subprocess.run(
                    [FFMPEG, "-v", "error", "-i",
                     str(target.parent / "frames" / f"{frame:06d}.png"),
                     "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                    check=True, capture_output=True,
                ).stdout)
            changes = {i // 3 for i, (a, b) in enumerate(zip(*images)) if a != b}
            if frame == 1:
                self.assertFalse(changes)
            else:
                self.assertTrue(changes)
                self.assertTrue(all(30 <= pixel // 128 < 65 or pixel // 128 >= 150
                                    for pixel in changes))
                if frame == 7:
                    self.assertTrue(any(pixel // 128 >= 150 for pixel in changes))
                if frame == 21:
                    self.assertTrue(all(pixel // 128 < 65 for pixel in changes),
                                    "Footfall leaves must settle and fade between steps")
                areas[frame] = {pixel for pixel in changes if pixel // 128 < 65}
        self.assertNotEqual(areas[7], areas[12], "Breeze leaves must actually move")

        original = (with_leaves.parent / "forest" / "000007.png").read_bytes()
        self.data["environment"]["breeze_leaves"] = [
            {"start_frame": 2, "end_frame": 22, "start": [0.7, 0.2],
             "end": [0.8, 0.3], "width": 0.035, "phase": 1.0}
        ]
        self.data["shots"] = [
            {"id": "opening", "mode": "still", "image": "one.png",
             "start_frame": 1, "end_frame": 6},
            {"id": "after-cut", "mode": "still", "image": "one.png",
             "start_frame": 7, "end_frame": 24},
        ]
        script.write_text(json.dumps(self.data))
        cut = render(script, visual_only=True, output_root=self.root / "outputs")
        self.assertEqual(original, (cut.parent / "forest" / "000007.png").read_bytes())


if __name__ == "__main__":
    unittest.main()
