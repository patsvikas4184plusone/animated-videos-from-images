# Script-driven animated videos

Local JSON -> Blender frames -> supplied audio mix -> FFmpeg MP4 -> FFprobe
verification. No remote inference services or model downloads are built into
the renderer.

## Run the approved walking-brothers POC

Preview 11 is the retained story script. Earlier story scripts have been
removed. Older preview output folders have also been deleted.

```bash
python3 render.py validate poc-script-walking-brothers-jungle-preview-11.json
python3 render.py render poc-script-walking-brothers-jungle-preview-11.json
```

The ten-second, 720x1080, 24-fps video starts in the forest, then the brothers
enter continuously from below and walk gently along the path. Small selected
leaf patches flutter without whole-tree sway. Birds, drifting leaves, soil
puffs and short leaf scatters at visible footfalls complete the scene.

**Keep `assets/poc-script-walking-brothers-jungle-preview-11/`.** Preview 11
uses its source images, four prepared character layers and audio.
The output directory alone is not a self-contained source project.

Dialogue begins at second five: "Anna, who gives food to the trees in the
forest?" The current dialogue is a local synthetic preview performance and
the ambience is procedural. **Natural giggling remains pending and is not
included.** Approved performances and licensing review are required before
production. The cutout walk is not a fully rigged anatomical gait.

Only the script filename changes for another story:

```bash
python3 render.py render another-story.json
python3 render.py render --script script/another-story.json
```

Bare filenames resolve in `script/` relative to the working directory.
Absolute script paths are also supported. No installation is needed when
running from the checkout. Optional editable installation provides the
`animated-videos` command and `python3 -m animated_videos`.

## Layout and generated outputs

```text
script/<name>.json                 Story, shots, timing, media and settings
assets/<name>/images/              Copied source artwork
assets/<name>/layers/              Prepared transparent character layers
assets/<name>/audio/               Supplied performances and ambience
assets/<name>/blender/             Reusable rigged Blender scenes
src/animated_videos/config.py      Strict configuration validation
src/animated_videos/assets.py      Input checking and SVG rasterization
src/animated_videos/blender/       Scene generation and forest effects
src/animated_videos/audio.py       Timed stereo audio mix
src/animated_videos/encoding.py    H.264/AAC encoding and verification
src/animated_videos/pipeline.py    Orchestration and run manifests
tests/                            Configuration and real media-tool tests
outputs/<name>/<run-id>/           Generated artifacts, ignored by Git
```

Source artwork was copied from
`/home/azureuser/code/poc/animated-images/forest-image-10-year/`;
runtime rendering does not link back to that directory. Confirm artwork
and audio rights before distribution.

Each run retains a script snapshot, resolved render plan, numbered PNGs,
editable per-shot Blender projects, stage logs and `manifest.json`.
Delivery is `video.mp4`, or `visual-preview.mp4` with explicit `--visual-only`.
Missing audio otherwise fails preflight rather than producing silent success.
Delivery checks verify duration, dimensions, FPS, frame count, codecs and
full-duration stereo 48 kHz AAC. Failed runs retain their logs. Repeated renders
never overwrite prior runs. `--output-root PATH` changes the output parent.

## Script contract (version 1)

Use the retained JSON as a complete example. Unknown fields are rejected.

- `schema_version`: `1`; `title`: nonempty string.
- `asset_root`: relative to the script directory or absolute; defaults to
  `../assets/<script-stem>`. All media paths must stay inside this root.
- `output`: positive duration, integer FPS (1-120), even positive dimensions.
  Duration must resolve to a whole number of frames.
- `shots`: unique IDs covering the full timeline exactly once. Start/end
  frames are inclusive. Optional `description` is documentation only.
- `audio_tracks`: unique IDs, `file`, `start_seconds`, `duration_seconds`,
  `gain_db`, `loop`. Optional `text` and `delivery` do not invoke TTS.

| Mode | Required media/motion fields | Optional fields |
| --- | --- | --- |
| `still` | `image` | `zoom` |
| `pose_sequence` | `poses`, `hold_frames` | `ping_pong`, `zoom` |
| `layered_walk` | `background`, RGBA `poses`, `hold_frames`, `motion` | `ground_feet`, `footstep_dust`, `footstep_leaves` |
| `blender_scene` | `blend_file` | `source_start_frame` |

`motion.start/end` are normalized `[center_x, bottom_y, height]` using a
top-left origin. Positions permit off-screen entrance; heights are 0.01-1.
Optional `motion.keyframes` are strictly increasing internal absolute frames
with `position` values. Positions interpolate linearly. `ground_feet` measures
sole anchors instead of transparent canvas padding. Dust and leaf scatter
require grounded feet and remain at their original contacts before fading.

`poses` is explicitly ordered, never a runtime glob. `ping_pong` reverses
intermediate poses without duplicating endpoints. `zoom` is fitted scale
between 1 and 2. Images are fitted, not stretched; PNG/JPEG and full SVG
rasterization through FFmpeg's librsvg decoder are supported.

Prepared Blender scenes must contain trusted artwork, animation, camera or
sequencer and enough source frames. Their FPS must match the story; animation,
lighting and engine are preserved, with no automatic retiming.

Optional `environment` works on `still` and `layered_walk` shots:

- `wind`: `amplitude_pixels` (0-16), `period_seconds` (2-30), and `regions`
  ellipses `[center_x, center_y, radius_x, radius_y]` above 55% image height.
  Default `mode: "canopy"` deforms regions; `"leaf_flutter"` adds a leaf-color
  mask. This is flattened-artwork texture motion, not leaf segmentation.
- `wind.edge_regions`: up to 24 small ellipses in the outer 20% on each side,
  at any height, with radii 0.01-0.08. Requires leaf-flutter mode and amplitude
  at most four pixels.
- `wind.all_leaves`: optional boolean replacing regional displacement with
  a continuous color-masked field, requiring leaf-flutter mode and amplitude
  at most four pixels. **Disabled in preview 11:** greenish bark can also
  match the color mask, so selected foliage patches are preferred.
- `birds`: up to eight global frame ranges, normalized `start/end` points,
  `width` (0.005-0.05), `flap_hz` (0.5-6), `phase` (0-2*pi).
- `breeze_leaves`: up to sixteen global frame ranges, normalized `start/end`,
  `width` (0.005-0.035), `phase` (0-2*pi). Paths flutter and fade at endpoints.

Forest animation uses global time across cuts. Blender's bundled NumPy
generates forest plates and original procedural bird/leaf artwork; no host
dependencies are added. Without `environment`, backgrounds remain static.

Non-looped audio exceeding its slot is rejected, not clipped. Shorter clips
end naturally. Looped ambience fills its slot. Inputs are resampled, delayed
sample-accurately, mixed with gains and peak-limited.

Optional `prepare.py` consumes a script with a `preparation` recipe and
explicit local segmentation/Piper model arguments; it refuses overwrites.
The retained script renders already prepared assets and has no preparation
recipe. Existing `preparation-manifest.json` records how the shared assets
were generated. Preparation requires NumPy, Pillow and ONNX Runtime;
normal rendering does not.

## Prerequisites and validation

Python 3.10+ and `blender`, `ffmpeg`, `ffprobe` on `PATH`. FFmpeg needs libx264,
AAC and librsvg for SVG artwork. Blender was verified headlessly; older APIs
have compatibility handling but are not guaranteed.

```bash
python3 -m unittest discover -s tests -v
```

Media tests use installed tools, synthetic fixtures and temporary directories.
They skip when required tools are absent. Review the rendered POC at normal
speed and approve visuals and performances before production.
