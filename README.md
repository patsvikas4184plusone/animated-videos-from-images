# Script-driven animated videos

## Current retained project

The latest video and all of its editable inputs are in
[`forest-story-project/`](forest-story-project/README.txt). `src/`, tests and
repository tooling are retained. The old root-level `outputs/`, `assets/`,
`script/` and the project's older `reference/` copy were moved to the system
Recycle Bin, not permanently deleted.

```bash
python3 forest-story-project/script/create_complete_forest_story.py \
  --output forest-story-project/renders/another-version
```

Latest video:
`forest-story-project/renders/forest-brothers-lowered-eyes-v9/video.mp4`.

Run the current tests from the repository root:

```bash
python3 -m unittest discover -s tests -q
```

Tests use the retained opening project and synthetic media fixtures, not the
recycled previews. Media integration tests require Blender, FFmpeg and FFprobe;
tests requiring unavailable tools are skipped.

The sections below are historical development notes. Commands referring to
the recycled folders are no longer current; use the project README above.

## Historical development notes

Local JSON -> Blender frames -> supplied audio mix -> FFmpeg MP4 -> FFprobe
verification. No remote inference services or model downloads are built into
the renderer.

## Run the approved walking-brothers POC

Preview 11 is the retained portrait story script. Earlier portrait scripts
have been removed. Older preview output folders have also been deleted.

```bash
python3 render.py validate poc-script-walking-brothers-jungle-preview-11.json
python3 render.py render poc-script-walking-brothers-jungle-preview-11.json
```

The 16-second, 720x1080, 24-fps video uses the tree forest artwork throughout.
The brothers enter continuously from below and walk along the right-hand path. Small selected
leaf patches flutter without whole-tree sway. Birds, drifting leaves, soil
puffs and short leaf scatters at visible footfalls complete the opening.
The tree's face gradually appears within a feathered region of the supplied
smiling-tree SVG; the surrounding forest remains unchanged. At second
11 the tree says, "Hello, little friends! I'm your forest friend, the tree."
Independent neck-pivot head layers visibly lift and turn toward him as he speaks;
the torsos remain still and the camera remains fixed. Mouth movement follows the supplied WAV's
energy, not phoneme-accurate lip sync. These are stylized 2D reactions,
not true 3D gaze changes or facial rigs.
The head reaction extends upward from the fixed neck rather than compressing
the head downward; the final listening pose holds through the tree's line.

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

## Widescreen forest preview 12

The separate `poc-script-walking-brothers-forest-widescreen-preview-12` project
uses the supplied widescreen forest at 1920x1080, 24 fps, for 16 seconds.
It retains its own source images, transparent walking and looking-up layers,
bark-integrated face artwork and copies of preview 11's synthetic dialogue
and procedural ambience. Preview 11's script and assets are not replaced.

```bash
python3 render.py render poc-script-walking-brothers-forest-widescreen-preview-12.json
```

The fixed wide composition includes localized foliage flutter, distant birds,
falling leaves, contact shadows, footstep dust and leaf scatter. The tree's
small amber bark-knot eyes and smile appear locally; the brothers transition
to the supplied looking-at-tree pose. This remains a stylized 2D preview,
not a fully rigged walk or production-approved voice performance.

`script/prepare_forest_widescreen.py` records source hashes and preparation
details in the new asset folder. It requires the optional preparation
dependencies and an explicitly supplied local segmentation model, and refuses
to overwrite an existing project. Run it only when creating a fresh asset folder:

```bash
python3 script/prepare_forest_widescreen.py \
  --source /path/to/forest-image-10-year-widescreen \
  --segmentation-model /path/to/u2netp.onnx
```

## Layout and generated outputs

### Complete forest story with talking tree

The consolidated editable project is in [`forest-story-project/`](forest-story-project/README.txt).
It includes the original opening layers and config, source artwork, voices and
timing, fonts, cached local lip-sync cues and a standalone complete-story renderer.
It does not depend on old output folders. Nothing was deleted or committed.

```bash
python3 forest-story-project/script/create_complete_forest_story.py \
  --output forest-story-project/renders/another-version
```

The latest `forest-story-project/renders/forest-brothers-breeze-v5/video.mp4`
retains refined-v4's audio, subtitles, timing, poses and insets, adding only
very subtle localized leaf flutter and a slightly farther right/down tree gaze.
Generated renders and the approved reference copy remain on disk but are
ignored by the project's `.gitignore`; source inputs are not ignored.

`script/create_complete_forest_story.py` combines the approved preview 16
video with the previously rendered talking-tree continuation. It adds names
and subtitles to the opening, reuses the continuation's dialogue audio, and
uses crops of the supplied leaf, trunk and root inset artwork over the approved
final scene so the tree and boys retain their positions. The waterfall is
animated throughout, with flying bird silhouettes in the continuation. The
boys' heads tilt toward the lower insets, and the tree's face subtly turns
toward them. Rhubarb Lip Sync generates dialogue-timed viseme cues for stylized
tree-mouth deformations; it is not neural facial animation. The voices are
synthetic.

The face points toward the boys from its original reveal onward. The opening
greeting has stronger visemes than the later dialogue, and the bird in the
held background is replaced with a moving silhouette. The roots pose looks
farther down; all three insets appear in their original positions at 57.5
seconds and fade out with Viaan's reply at 65.75 seconds. Audio, subtitles and
the 68.625-second running time are unchanged.

The script requires Pillow, FFmpeg, FFprobe and a local Rhubarb executable, as well as the approved video,
the continuation's manifest, audio files and video, and the original source
images, clean forest plate and opening greeting WAV. Paths can be overridden
with the command's options:

```bash
python3 script/create_complete_forest_story.py \
  --rhubarb /path/to/rhubarb \
  --output outputs/forest-brothers-complete-story-new
```

The output directory must not already exist. It contains the finished video,
subtitles, source-derived images, tree-mouth animation, logs and a manifest.
`gpu-memory.json` records device-wide GPU memory sampled once per second,
including the baseline and other processes, not the render's isolated usage.
The current FFmpeg encoding uses the CPU.

### Talking-tree continuation

`script/create_forest_continuation.py` creates a separate, voiced continuation
of the approved preview 16 ending. Viaan is the older brother in blue; Yuvaan
is the younger brother in orange. Their names appear on their backs. The
dialogue introduces leaves, trunk and roots, using close crops of the supplied
tree image and the separate roots-inset image. This is a still-image preview
with slow camera moves and dissolves, not character animation or lip sync.
The dialogue uses pitch-shifted synthetic Piper voices, not recorded actors.

The script requires Pillow, FFmpeg, FFprobe, a local Piper executable and a
local Piper voice model. It also requires the approved preview's final frame,
its ambience and the supplied new images; see the script's defaults or pass
`--help` for alternate paths. For example:

```bash
python3 script/create_forest_continuation.py \
  --piper /path/to/piper --voice-model /path/to/voice.onnx \
  --output outputs/forest-brothers-talking-tree-continuation-new
```

The output directory must not already exist. It contains the video, prepared
images and dialogue, subtitles, a manifest and `gpu-memory.json`. The latter
records device-wide GPU memory sampled once per second, including any baseline
and other processes; it is not a per-render VRAM measurement. Sampling errors
are recorded rather than treated as zero usage.

### Widescreen preview 16: slower entrance and continuous stop

```bash
python3 render.py render poc-script-walking-brothers-forest-widescreen-preview-16.json
```

This 19-second refinement retains preview 15's artwork, proportions and
approved final placement. The foreground entrance takes four seconds instead
of two; the original six-frame pose cadence stays unchanged. Eased path
positions and small stride-linked speed changes reduce the fast slide-in.
The response starts with the exact last walking pose, then settles the legs
and torso separately before turning the heads after the tree speaks at 12
seconds. It ends on the same approved listening artwork without warping.
`script/prepare_forest_widescreen_preview16.py` creates a separate project;
the cutout-walk limitations still apply.

### Widescreen preview 15: forest opening and larger original cutouts

```bash
python3 render.py render poc-script-walking-brothers-forest-widescreen-preview-15.json
```

This 16-second Full HD version restores a two-second forest-only opening.
The original unwarped walking cutouts then enter from below the foreground,
with six-frame pose holds instead of preview 13's ten-frame holds. The
characters stay larger, ending at 43% canvas height instead of 35%.
No leg stretching, head replacement, shear or nonuniform character scaling
from preview 14 is used. It is still a limited cutout walk, not a fully
rigged natural gait. The visible tree face and slower dialogue remain;
speech begins at nine seconds and the look-up begins at 9.5 seconds.
`script/prepare_forest_widescreen_preview15.py` verifies source hashes and
creates independent assets without replacing previous previews.

### Widescreen preview 14: grounded short approach, then a delayed reaction

```bash
python3 render.py render poc-script-walking-brothers-forest-widescreen-preview-14.json
```

The boys are fully visible from the first frame; there is no bottom-edge
entrance or long sliding translation. Prepared 2D legs alternate stance and
swing, with fixed world-space foot targets during stance and individual
contact shadows. The six-second short approach eases to a rear-facing stop.
The tree speaks at 10 seconds, and the head-only look-up starts at 10.4
seconds. Body and foot placement remain unchanged during the reaction.
This is still 2D puppet animation rather than an anatomically rigged 3D walk.
The 18-second Full HD video retains the clearer face, slower dialogue, birds
and falling leaves from preview 13. Earlier projects are not replaced.

`script/prepare_forest_widescreen_preview14.py` prepares its independent
assets using verified preview 13 cutouts and the current source images.
Its manifest records the speech/reaction timings and planted-foot targets.

### Widescreen preview 13: clearer face and slower pacing

```bash
python3 render.py render poc-script-walking-brothers-forest-widescreen-preview-13.json
```

This separate 20-second, Full HD project uses the latest
`look-up-continuity` and `stopped-looking-at-tree` source images. The boys
retain their walking position and scale through short pose dissolves.
The actual smiling-tree face from preview 11 replaces preview 12's faint
bark features, with feathered edges and audio-driven mouth motion.
Walking takes ten seconds instead of eight, with ten-frame pose holds
instead of eight (80% speed). Both dialogue clips use pitch-preserving
`atempo=0.9` (90% speed); their audio slots and the timeline are extended,
not truncated. Birds, foliage flutter, falling leaves and footstep effects
are retained.

The independent asset folder retains all current widescreen source images,
prepared cutouts, slower WAVs and a preparation manifest with source hashes.
`script/prepare_forest_widescreen_preview13.py` accepts the same `--source`
and `--segmentation-model` arguments as the preview 12 preparation script
and refuses to overwrite an existing project.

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
| `layered_scene` | `background`, RGBA `layers`, `camera` | `transition_frames`, `face_reveal`, `speech` |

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

Optional `environment` works on `still` and `layered_walk` shots. A
`layered_scene` can opt in with `animate_environment: true` when its background
uses the same artwork coordinates. This is off by default, preserving preview
11's scene behavior. An opted-in scene requires a script-level `environment`.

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

Forest animation uses global time across opening/walking cuts and opted-in
layered scenes. Other `layered_scene` shots use their own scene composition
without applying the opening's foliage coordinates. Blender's bundled NumPy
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

### Layered scene reactions

Each layer has `image`, normalized `center`, `height` and a source-relative
`pivot`. Optional `frame_images` explicitly lists one transparent PNG for
every frame of the shot, for prepared per-frame character animation; images
are streamed rather than loaded into memory together. The `image` remains
the reference layer. Optional `reaction` defines inclusive `start_frame` / `end_frame`,
`angle_degrees` (-15 to 15), `scale_y` (0.8-1.2), and optional `lean_x`
(-0.5 to 0.5). The lean shears the head around its pivot to suggest a lateral
turn; it does not create a true side view. Quintic easing starts
and ends at rest, then the reaction holds. Transparent PNGs are required.

`camera.start/end` contain `[center_x, center_y, zoom]` (zoom 1-1.3);
centers must keep the frame within the source artwork. `transition_frames`
crossfades from the preceding rendered composition over at least two frames.
It requires a preceding shot; the first transition frame exactly matches it.
Scene backgrounds must match the output aspect ratio to avoid stretching.

Optional `speech` has a 16-bit PCM WAV `file`, `start_frame`, an elliptical
mouth `region` `[center_x, center_y, radius_x, radius_y]` and bounded
`strength_pixels`. It must match one non-looped audio track at the same
time, with its slot inside the scene. The WAV drives local smile expansion;
there is no synthetic talking motion during silence. Paths resolve from
`asset_root` just like other media. Changing dialogue text still requires
regenerating its WAV before rendering.

Optional `face_reveal` has an `image`, an elliptical `region`
`[center_x, center_y, radius_x, radius_y]`, and inclusive `start_frame` /
`end_frame` values. It gradually blends only the feathered ellipse from the
second image into the background. Both images must have matching aspect ratios
and aligned artwork. Speech displacement applies to the composited face.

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
