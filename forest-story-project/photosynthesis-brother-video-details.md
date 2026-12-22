# Photosynthesis Brother Video — V9 Details

This document records the retained V9 video, its minute visual and audio
settings, source dependencies, reproduction steps, and preservation rules.
Paths are relative to `forest-story-project/` unless otherwise stated.

## 1. Retained version

| Property | Value |
|---|---|
| Version | V9 — lowered eyes, preserved natural trunk |
| Video | `renders/forest-brothers-lowered-eyes-v9/video.mp4` |
| Renderer | `script/create_complete_forest_story.py` |
| Resolution | 1920 × 1080 |
| Aspect ratio | 16:9 |
| Frame rate | 24 fps |
| Frame count | 1,647 |
| Running time | 68.625 seconds |
| Camera | Fixed wide composition |
| Character animation | Stylized 2D artwork and localized transformations |
| Voices | Synthetic preview performances |
| Boys' lip-sync | Not added |
| Tree lip-sync | Local Rhubarb cues driving 2D mouth deformations |

The renderer, opening configuration, timing manifests, cached cues, source
artwork, and WAVs are the authoritative implementation records.

## 2. Characters and appearance

| Character | Identity and appearance |
|---|---|
| Viaan | Elder brother; blue jacket and backpack |
| Yuvaan | Younger brother; orange jacket |
| Tree | Friendly tree with bark-integrated facial artwork |

The brothers stand to the right of the tree on screen. Looking toward them
means the tree looks toward **its own left**, which is **screen right**, and
slightly downward.

The brothers' body placement, proportions, clothing, names, and feet remain
unchanged during the continuation. Only selected head poses change when
viewing insets.

## 3. Story and complete dialogue

The video introduces the tree's ability to make food and its leaves, trunk,
and roots. It ends by inviting a subsequent explanation of how leaves use
sunlight and water; it is not a complete photosynthesis lesson.

These are final-video subtitle timings, rounded to milliseconds.

| Start | End | Speaker | Dialogue |
|---|---|---|---|
| 00:06.000 | 00:09.218 | Yuvaan | Anna, who gives food to the trees in the forest? |
| 00:12.000 | 00:15.747 | Tree | Hello, little friends! I'm your forest friend, the tree. |
| 00:17.250 | 00:19.096 | Viaan | Yuvaan, is the tree talking? |
| 00:19.646 | 00:24.038 | Yuvaan | I think so, Anna! Hello, Tree! Can we offer you some snacks? |
| 00:24.588 | 00:28.469 | Tree | That is very kind of you. Thank you! But I make my own food. |
| 00:29.019 | 00:30.943 | Viaan | You make your own food? How? |
| 00:31.493 | 00:32.580 | Yuvaan | How do you do that? |
| 00:33.130 | 00:38.349 | Tree | I will explain. First, let me introduce you to the different parts of my tree body. |
| 00:40.375 | 00:44.856 | Tree | These are my leaves. They catch sunlight, which helps me make my food. |
| 00:46.875 | 00:50.745 | Tree | This is my trunk. It holds me up and carries water to my leaves. |
| 00:52.750 | 00:56.955 | Tree | And these are my roots. They hold me in the ground and take in water from the soil. |
| 00:57.505 | 01:00.183 | Yuvaan | Leaves, trunk and roots! They all help you? |
| 01:00.733 | 01:05.179 | Tree | They do! Shall I tell you how my leaves use sunlight and water to make food? |
| 01:05.729 | 01:06.838 | Viaan | Yes, please! |

Exact timings are in `inputs/continuation/manifest.json` and the final render's
`manifest.json`. The final subtitle file is `dialogue.srt` in the V9 render.
The original opening performance elongates "Anna"; the displayed subtitle
uses "Anna."

## 4. Opening and continuity

### Original opening

The packaged opening preserves the forest-only introduction, brothers entering
from below the foreground, slower walking approach, continuous staged stop,
head reactions following the greeting, foliage movement, birds, falling
leaves, contact shadows, and walking-related environmental effects.

The editable opening uses one-based frame numbering:

| Frames | Shot |
|---|---|
| 1–48 | Forest-only opening, approximately two seconds |
| 49–264 | Brothers entering and walking |
| 265–456 | Stop, tree reveal, and listening response |

Walking poses hold for six frames each. Foreground entry was designed to take
approximately four seconds. The stopping action settles legs before torso and
then heads, preserving approved proportions rather than replacing the entire
character abruptly.

The original face reveal is configured for frames 279–288; speech animation
starts at frame 289. The original source has amplitude-driven speech strength
4 pixels, but V9 replaces its greeting-mouth region with Rhubarb-guided poses.

### Portion used in V9

Only the first **390 frames**, or **16.25 seconds**, of the original 19-second
opening are used. Zero-based frame **389** becomes the continuation reference.
Names are added, the frozen bird is removed, and the final face treatment is
applied.

The continuation retains this forest composition. It does not switch to a
different full-scene artwork when the insets begin.

### Audio alignment

| Component | Duration / count |
|---|---|
| Original continuation | 1,287 frames / 53.625 seconds |
| Trimmed from its beginning | 30 frames / 1.25 seconds |
| Retained continuation | 1,257 frames / 52.375 seconds |
| Opening portion | 390 frames / 16.25 seconds |
| Final video | 1,647 frames / 68.625 seconds |

Original continuation dialogue times receive a **+15-second** offset in the
final video. The greeting ends around 15.747 seconds; Viaan begins at 17.25,
leaving approximately **1.503 seconds** between those dialogue slots.

## 5. Scene progression and dissolves

Continuation transitions use **0.75-second crossfades**:

| Scene | Transition starts | Transition finishes | Result |
|---|---:|---:|---|
| Conversation | 16.250 | 17.000 | Same forest, final face treatment |
| Leaves | 39.375 | 40.125 | Leaves inset appears |
| Trunk | 45.875 | 46.625 | Trunk replaces leaves |
| Roots | 51.750 | 52.500 | Roots replace trunk; boys look farther down |
| All parts | 57.500 | 58.250 | Leaves, trunk, and roots together |
| Final response | 65.750 | 66.500 | Insets disappear; base listening pose returns |

Continuation-local scene starts are:
`[0, 23.125, 29.625, 35.5, 41.25, 49.5]`.

The all-inset transition begins almost exactly with Yuvaan's 57.505-second
line. Removal starts about 0.021 seconds after Viaan's final reply begins,
and dissolves rather than cutting instantaneously.

## 6. Final face treatment: preserve the natural trunk

### Accepted version history

- V5 supplied gentle face shaping and a subtle leaf breeze.
- V6 and V7 increased the face turn and downward gaze.
- Those stronger turns were rejected because the trunk looked less natural.
- V8 restored V5-style shaping, then added small face and eye translations.
- **V9 changes only the eye lowering relative to V8.**

Do not reintroduce the stronger V6/V7 trunk-distorting transformations.

### Coordinates and face region

Origin is top-left; X increases toward screen right and Y downward.
Crop boxes use `(left, top, right, bottom)`.

```text
Face box: (470, 434, 704, 614)
Size: 234 × 180 pixels
```

The full trunk silhouette and full scene are not rotated.

### Restored gentle shaping

The face uses a five-pixel mesh grid with bicubic resampling. Face-local
inverse sampling is:

```text
influence = exp(-2 × (
    ((x - width/2) / 85)² + ((y - height/2) / 70)²
))
source_x = x - 11 × influence
source_y = y - 2 × influence
```

Blending mask:

```text
Ellipse: (22, 12, width - 22, height - 12)
Gaussian blur: 15 pixels
```

This is localized 2D shaping, not a genuine 3D head turn.

### Base eye direction

Before additional translation, face-local eye centers are `(100, 70)` and
`(154, 70)`. Each patch is 36 × 26 pixels.

A two-pixel mesh grid applies localized inverse shifts:

```text
influence = exp(-2 × (
    ((x - 18) / 14)² + ((y - 13) / 10)²
))
source_x = x - 3 × influence
source_y = y - 1.8 × influence
Eye mask ellipse: (2, 2, 33, 23)
Mask Gaussian blur: 2 pixels
```

### Additional face translation

Features translate **eight pixels screen right**, the tree's own left toward
the boys, through an affine translation rather than another stronger mesh:

```text
Inverse affine sampling: (1, 0, -8, 0, 1, 0)
Feature-mask ellipse: (52, 26, 195, 153)
Feature-mask Gaussian blur: 8 pixels
```

The feathered mask protects surrounding bark from a hard seam. The gentler
base shaping still exists; this is not a completely undeformed source face.

### V9 eye lowering

After face translation:

```text
Face-local eye centers: (108, 70), (162, 70)
Full-image eye centers: (578, 504), (632, 504)
Patch size: 36 × 26 pixels
Full-image patches: (560, 491, 596, 517), (614, 491, 650, 517)
Inverse affine sampling: (1, 0, 0, 0, 1, -5)
Eye-mask ellipse: (5, 5, 30, 21)
Eye-mask Gaussian blur: 2 pixels
```

The sampled eye artwork lowers by **five pixels**, feathered at the edges.
V8 used three pixels; V9 adds only another two pixels downward.

These are implementation offsets, not physical centimetres on a display.
The treatment moves feathered eye artwork, not separately rigged eyeballs.

The adjusted direction is applied during the original face reveal. From
12 seconds onward the opening uses the same prepared face as the continuation.
There is no intentional face-direction change at 18 seconds.

## 7. Tree lip-sync

### Method and location

Local Rhubarb Lip Sync cues `A`–`H` drive mesh deformation of existing mouth
artwork; `X` preserves the resting face. No neural talking-face generation,
boys' mouth animation, or external inference service is used.

```text
Mouth center: (599, 556)
Patch size: 180 × 110 pixels
Patch top-left: (509, 501)
Mask ellipse: (25, 20, 155, 90)
Mask Gaussian blur: 10 pixels
Mesh spacing: 5 pixels
Interpolation: bicubic
```

| Dialogue section | Intensity multiplier |
|---|---:|
| Opening greeting | 0.95 |
| All continuation tree lines | 0.65 |

The greeting has deliberately more visible movement than the older opening.
Later dialogue retains cue timing but reduces deformation to avoid overacting.

### Base mouth-shape parameters

Each pair is `(vertical strength, width change)` before the intensity multiplier:

| Cue | Parameters |
|---|---|
| A | `(-0.62, 0.00)` |
| B | `(-0.32, 0.04)` |
| C | `(0.25, 0.00)` |
| D | `(1.05, 0.00)` |
| E | `(0.68, -0.18)` |
| F | `(0.25, -0.35)` |
| G | `(-0.20, 0.00)` |
| H | `(0.50, 0.00)` |
| X | Transparent overlay; resting face visible |

```text
influence = exp(-1.5 × (
    ((x - width/2) / 55)² + ((y - height/2) / 30)²
))
source_y = height/2 + (y - height/2) /
           (1 + strength × 1.4 × influence)
source_x = width/2 + (x - width/2) /
           (1 + width_change × influence)
```

### Timing and caching

Continuation cues are sampled at each frame's midpoint, including the
1.25-second trim:

```text
cue_timestamp = scene_start + 1.25 + (frame + 0.5) / 24
```

Cached alignments and transcripts:

```text
inputs/visemes/greeting/
inputs/visemes/continuation/
```

Caches are checked against exact dialogue text and WAV SHA-256. A mismatch
raises an error instead of silently reusing incorrect alignment. Default
rendering does not need Rhubarb installed. New alignment uses:

```text
rhubarb -q --threads 2 -f json -d transcript.txt -o cues.json dialogue.wav
```

## 8. Insets

### Original artwork

All files are under `inputs/artwork/`.

| File | Dimensions |
|---|---|
| `forest-image2-tree1-brothers1-looking-at-tree.png` | 1920 × 1080 |
| `forest-image1-tree1-talking-leaves-boys-looking.png` | 1671 × 941 |
| `forest-image1-tree1-talking-trunk-boys-looking.png` | 1671 × 941 |
| `forest-image1-tree1-talking-roots-boys-looking.png` | 1672 × 941 |

The first artwork is retained and validated, but the actual continuation
background derives from the approved opening frame rather than this artwork.

| Inset | Crop in original source pixels | Final top-left |
|---|---|---|
| Leaves | `(715, 165, 940, 330)` | `(630, 210)` |
| Trunk | `(668, 365, 865, 535)` | `(700, 405)` |
| Roots | `(610, 560, 885, 750)` | `(560, 665)` |

### Frame styling

```text
Illustration: 270 × 180 pixels
Outer frame: 282 × 192 pixels
Image position within frame: (6, 6)
Corner radius: 12 pixels
Frame RGBA: (255, 252, 235, 255)
Resizing: LANCZOS ImageOps.fit
```

The trunk inset stays clear of the face and mouth animation. The combined
display keeps all three individual positions exactly; they are not rearranged.

## 9. Boys' inset reactions

| Scene | Head rotation |
|---|---:|
| Conversation | Base listening pose |
| Leaves | Base upward-looking pose |
| Trunk | 9 degrees |
| Roots | 32 degrees |
| All insets | Roots pose retained |
| Final response | Base listening pose |

| Character | Head crop | Neck pivot |
|---|---|---|
| Viaan | `(870, 600, 995, 712)` | `(930, 699)` |
| Yuvaan | `(1020, 700, 1145, 810)` | `(1080, 795)` |

Head polygons:

```text
Viaan:
[(920,618), (951,619), (976,638), (980,663), (964,688),
 (944,698), (920,696), (893,681), (888,661), (899,643), (908,632)]

Yuvaan:
[(1075,718), (1100,719), (1126,740), (1129,763), (1114,785),
 (1090,797), (1062,794), (1040,780), (1038,767), (1048,748), (1062,735)]
```

Exposed background is restored from the clean forest plate, not generative
inpainting. Restoration masks use a nine-pixel maximum filter and two-pixel
Gaussian blur. Rotated head cutouts use one-pixel Gaussian blur and bicubic
rotation. A neck boundary at `pivot_y - 3` limits collar removal.

Bodies, hands, feet, and name placement remain fixed. These are stylized 2D
head reactions, not tracked 3D gaze.

## 10. Names on clothing

Names are uppercase `VIAAN` and `YUVAAN`.

### Opening labels

```text
Font: bundled DejaVuSans-Bold.ttf
Font size: 16
Fill: #fff5d8
Border: 1 pixel, #3a2a19
Enabled from: 5.5 seconds
p = clip((t - 6) / 5, 0, 1)
Viaan center:  (934 - 20p, 850 - 65p)
Yuvaan center: (1116 - 50p, 930 - 70p)
```

### Continuation labels

Names are drawn into the prepared base using a 15-pixel font, one-pixel
stroke, centered anchoring, and the same colors:

```text
Viaan:  (914, 785)
Yuvaan: (1066, 860)
```

## 11. Subtitles

- Burned into the delivered video; separate `dialogue.srt` retained.
- Speaker names included.
- Font: DejaVu Sans, with bundled fonts supplied through `fontsdir`.
- Font-size setting: 17 in libass styling, not a literal output-pixel height.
- Outline: 1; shadow: 1.
- Alignment: bottom center (`2`).
- Vertical margin setting: 20.

Text, subtitle timing, and audio were retained through final face/eye revisions.

## 12. Water movement

Localized waterfall movement runs from the beginning of the complete video,
not only after the continuation starts.

```text
Source crop: (1190, 665, 1300, 775)
Size: 110 × 110 pixels
Mask ellipse: (9, 8, width - 9, height - 8)
Mask alpha: 130
Mask Gaussian blur: 12 pixels
Mesh spacing: 5 pixels
```

Source is the approved reference frame. Vertical sampling displacement:

```text
2.8 × [
    sin(t × 3.2 - y × 0.12 + x × 0.035)
    - sin(-y × 0.12 + x × 0.035)
]
```

This is localized flowing/rippling approximation, not fluid simulation or
whole-river animation.

## 13. Birds and frozen-bird correction

The opening retains its original animated birds. A bird in the held reference
frame would otherwise freeze throughout the continuation.

### Stationary bird removal

```text
Repair box: (1205, 74, 1237, 94)
Source: matching clean forest plate
Mask rectangle: (3, 3, patch_width - 4, patch_height - 4)
Mask Gaussian blur: 1 pixel
```

### Replacement bird

Starts at 16.25 seconds. For elapsed continuation time `e`:

```text
Screen X: 1220 + 27e
Screen Y: 83 + 8 × sin(0.8e)
Wing displacement: 5 × sin(7e)
Color RGBA: (27, 36, 36, 230)
Stroke width: 2 pixels
```

It crosses the sky and leaves the overlay region rather than freezing.

### Three additional distant silhouettes

| Offset | Speed | Vertical offset |
|---:|---:|---:|
| 0 | 27 | 0 |
| 150 | 23 | 23 |
| 300 | 30 | -12 |

For each bird, with full-video time `t`:

```text
Overlay-local X: (t × speed + offset) % 760 - 55
Overlay-local Y: 155 + vertical_offset + 8 × sin(t × 0.8 + offset)
Wing displacement: 7 × sin(t × 7 + offset)
Opacity: 190 × clamp(t - 16.25, 0, 1)
RGB: (27, 36, 36)
Stroke width: 2 pixels
```

They fade in over the first continuation second and wrap through the region.
Nature overlay is 650 × 800 pixels, placed at `(1100, 0)`.

## 14. Very subtle breeze

| Region | Full-image box |
|---|---|
| Left foliage | `(190, 70, 480, 250)` |
| Right foliage | `(1660, 80, 1870, 300)` |

The effect does not sway the whole tree or move characters or insets.

```text
Horizontal sine coefficient: 0.8 pixels
Vertical sine coefficient: 0.35 pixels
Horizontal period: 6 seconds
Vertical period: 7 seconds
Mesh spacing: 10 pixels
Region phases: 0 and 1.7
```

Displacement subtracts the initial sine value so motion starts at zero:

```text
dx = 0.8 × [sin(t × 2π/6 + y/70 + phase) - sin(y/70 + phase)]
dy = 0.35 × [sin(t × 2π/7 + x/90 + phase) - sin(x/90 + phase)]
```

Because these are sine differences, 0.8 and 0.35 are not strict maximum
displacement bounds: mathematical bounds are 1.6 pixels horizontally and
0.7 pixels vertically before blending.

Masking:

- Ellipse inset 15 pixels from patch edges, alpha 175.
- Ellipse Gaussian blur: 14 pixels.
- Leaf-color mask: `max(red, green) - blue`.
- Remapping: `clamp((value - 15) × 5, 0, 255)`.
- Multiply masks, then Gaussian blur by one pixel.

This favors foliage and reduces contamination of blue sky.

The original opening also contains its previously approved foliage effects.
Its editable configuration records local wind amplitude 2.2 pixels and
period 4.8 seconds; the two new breeze patches are additional overlays, not
a replacement for all original opening effects.

## 15. Audio

Sources:

```text
inputs/opening.mp4
inputs/continuation/mix.m4a
inputs/continuation/audio/*.wav
opening-project/assets/audio/tree-introduction-slow90.wav
```

Individual WAVs provide editable dialogue sources and alignment inputs. The
encoded continuation mix is the actual final-render continuation audio.

The opening preserves ambience and performances. Its configuration records:

- Forest ambience gain: −8 dB.
- Spoken-line gains: −2 dB.
- Slowed opening dialogue reused from the approved version.

Continuation voices were previously generated locally with Piper. Default
rendering does not regenerate speech.

Final processing:

1. Trim opening audio to 16.25 seconds.
2. Trim continuation mix from 1.25 seconds.
3. Convert both to 48 kHz stereo.
4. Concatenate.
5. Encode AAC at target 192 kb/s.

Measured audio duration: **68.608 seconds**, approximately 17 milliseconds
shorter than the video.

## 16. Rendering and encoding

### Runtime

- Python; current shared interpreter:
  `/home/azureuser/code/common-virtual-env/bin/python`.
- Pillow **11.3.0**, pinned in `requirements.txt`.
- FFmpeg with libass and FFprobe.
- Bundled DejaVu Sans regular/bold fonts and license.
- Optional `nvidia-smi` for GPU reporting.
- Optional Rhubarb for new alignment only.

Default complete-story rendering needs no Blender, voice model, network
service, or recycled old output folders.

### Composition order

1. Trim the original opening.
2. Apply opening face and greeting-mouth overlay.
3. Draw opening names.
4. Prepare six continuation scenes.
5. Apply scene-specific mouth overlays.
6. Crossfade continuation scenes.
7. Concatenate opening and continuation.
8. Add water and birds.
9. Add localized breeze overlays.
10. Burn subtitles.
11. Concatenate and encode audio.
12. Encode final MP4.
13. Verify frame count, dimensions, and audio duration.

### Encoder settings and measured output

```text
Video encoder: libx264 / H.264
Preset: medium
CRF: 18
Pixel format: yuv420p
Filter-complex threads: 2
MP4 faststart: enabled
Audio encoder: AAC
Audio target bitrate: 192 kb/s
Sample rate: 48000 Hz
Channels: 2
```

| Measurement | V9 |
|---|---|
| File size | 16,199,485 bytes |
| Container bitrate | Approximately 1.888 Mb/s |
| Video bitrate | Approximately 1.690 Mb/s |
| Audio bitrate | Approximately 192.7 kb/s |

Transparent intermediates use QuickTime Animation (`qtrle`) MOVs, not lossy
video overlays. Alpha overlays are encoded as `argb`.

## 17. GPU VRAM

| Measurement | V9 result |
|---|---|
| Device | NVIDIA A10-12Q |
| Total VRAM | 12,288 MiB = 12 GiB |
| Baseline usage | 259 MiB |
| Peak usage | 259 MiB |
| Baseline/peak in GiB | Approximately 0.253 GiB |
| Sampling errors | None |

Samples are taken approximately once per second using `nvidia-smi`.
They are **device-wide**, including existing allocations and other processes,
not isolated render-process measurements.

Effects and `libx264` encoding use CPU. No GPU-memory increase was observed.
Unavailable monitoring is recorded as an error, not zero usage.

Record: `renders/forest-brothers-lowered-eyes-v9/gpu-memory.json`.

## 18. Retained project structure

```text
forest-story-project/
├── script/
│   └── create_complete_forest_story.py
├── inputs/
│   ├── opening.mp4
│   ├── artwork/
│   ├── continuation/
│   │   ├── manifest.json
│   │   ├── mix.m4a
│   │   └── audio/
│   ├── visemes/
│   │   ├── greeting/
│   │   └── continuation/
│   └── fonts/
├── opening-project/
│   ├── story.json
│   └── assets/
│       ├── images/
│       ├── layers/
│       └── audio/
├── renders/
│   └── forest-brothers-lowered-eyes-v9/
│       ├── video.mp4
│       ├── dialogue.srt
│       ├── manifest.json
│       ├── gpu-memory.json
│       ├── images/
│       ├── mouth/
│       ├── visemes/
│       └── logs/
├── requirements.txt
├── package-manifest.json
├── photosynthesis-brother-video-details.md
├── README.txt
└── .gitignore
```

Repository `src/` is retained outside this folder.

Old root-level story resources and render versions V5–V8 were moved to the
Recycle Bin, not permanently deleted. Required latest-video sources remain.
Generated `renders/` files are ignored by the project `.gitignore`; preserving
them on disk is not the same as committing them.

## 19. Reproduction

From the repository root, render to a fresh directory:

```bash
/home/azureuser/code/common-virtual-env/bin/python \
  forest-story-project/script/create_complete_forest_story.py \
  --output forest-story-project/renders/v9-reproduction
```

The renderer refuses to overwrite an existing output directory. Running with
no arguments targets the existing V9 path and will therefore refuse to
overwrite it.

To rebuild the original opening from prepared layers instead of reusing its
packaged MP4:

```bash
cd forest-story-project
PYTHONPATH=../src python3 -m animated_videos render \
  opening-project/story.json \
  --output-root renders/opening
```

That separate operation requires the original renderer's dependencies,
including Blender.

If dialogue changes, update WAVs, timing and the audio mix, and regenerate
alignment with `--realign --rhubarb /path/to/rhubarb`. Merely changing an
individual WAV does not update the encoded continuation mix.

Operational continuation paths are relative. Absolute paths in generated
render manifests are provenance; the portable renderer resolves its packaged
inputs from its own location.

## 20. Verification and preservation rules

V9 was fully decoded without FFmpeg errors. Frame count, resolution, and
duration were checked. Its audio bitstream and subtitles matched V8 exactly.
All six scene images differed from V8 only inside the two eye patches.
Silent face samples across the opening/continuation join had a mean absolute
pixel difference of approximately 0.504 on the 0–255 decoded channel scale.

Preserve these decisions unless explicitly requested otherwise:

- Natural trunk appearance restored from the gentler V5 treatment.
- No exaggerated V6/V7 trunk warping.
- Face moves toward the boys, not screen left.
- Five-pixel downward eye translation.
- Mouth center `(599, 556)`.
- Stronger greeting movement and gentler later tree speech.
- No boys' lip-sync.
- No full-background switch at the opening/continuation boundary.
- Water movement from the beginning.
- No bird frozen throughout the continuation.
- Subtle localized breeze, not whole-tree sway.
- Existing names, voices, subtitle text/timing, and character placement.
- Existing individual inset positions.
- All insets during Yuvaan's recap and the following tree line.
- Insets dissolve out during Viaan's last reply.
- Roots head reaction retained.
- 1920 × 1080, 24 fps, 68.625 seconds.
- GPU measurements identified as device-wide, not render-only usage.

This document records settings; it does not embed or replace the source media,
renderer, cached cues, package integrity inventory, or final MP4. Committing
this document alone does not commit those other files.
