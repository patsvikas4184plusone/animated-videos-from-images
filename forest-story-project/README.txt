FOREST STORY - SELF-CONTAINED EDITABLE PROJECT

Viaan is the older brother in blue; Yuvaan is the younger brother in orange.
The voices are synthetic preview performances.

RENDER

From this folder, run:
  python3 script/create_complete_forest_story.py

Python needs the Pillow version in requirements.txt, FFmpeg (including libass)
and FFprobe. Both subtitle and bold name-label fonts are included with their
license. On the current machine:
  /home/azureuser/code/common-virtual-env/bin/python script/create_complete_forest_story.py

The default new video is renders/forest-brothers-lowered-eyes-v9/video.mp4.
An output folder must not already exist. For subsequent versions:
  python3 script/create_complete_forest_story.py --output renders/another-version

No old outputs/, sibling image folder, src/, network service, voice model or
Rhubarb installation is needed for this complete-story render. Recorded local
Rhubarb cues are included and checked against the exact dialogue text and WAV
files. To change dialogue, update WAVs, timing and the mix, then generate new
cues with --realign --rhubarb /path/to/rhubarb. That optional tool is not bundled.

WHAT TO KEEP

script/                  Current complete-story renderer, independent of src/.
inputs/opening.mp4        Approved original opening used as the render input.
inputs/continuation/      Dialogue WAVs, exact encoded audio mix and timing.
inputs/artwork/           Original supplied scene and inset artwork.
inputs/visemes/           Cached local Rhubarb cues and transcripts.
inputs/fonts/            Name-label font and its license.
opening-project/         Editable original opening config, layers, images, audio.
renders/                 New finished videos and regenerable rendering intermediates.
package-manifest.json    Relative input paths, sizes and integrity checksums.
requirements.txt         Exact Pillow dependency for the current renderer.

The whole folder can be moved together. Paths in the operational continuation
manifest are relative. Absolute paths in generated render metadata are
provenance only; they are not read by the current renderer.

opening-project/story.json and its prepared assets preserve the editable
original walk, stop, face reveal and character layers. To rebuild that original
19-second opening from layers, retain the repository's src/ and its runtime
dependencies (including Blender), then run from this project folder:
  PYTHONPATH=../src python3 -m animated_videos render opening-project/story.json --output-root renders/opening
The complete-story command above simply reuses inputs/opening.mp4 instead.
Other historic videos and source projects are NOT archived here.

LATEST VIDEO CHANGES

Version 9 retains version 8's restored gentle face shaping to preserve the natural
trunk. The facial features translate 8 pixels toward the tree's left (screen
right) with a feathered boundary, and the eyes translate 5 pixels down
(2 pixels lower than version 8). Only the eye patches changed from version 8.
These are approximate visual offsets, not physical centimetres on a display.
The extra trunk-distorting turns from versions 6 and 7 are removed.
Version 5's very small leaf-cluster breeze is retained.
These are stylized 2D effects, not true 3D gaze or a neural talking-face model.
Dialogue, lip-sync cue timing/intensities, names, subtitles, inset placement,
head reactions, birds, water, 1920x1080 resolution, 24 fps and 68.625-second
duration remain unchanged.

GPU

Each render has gpu-memory.json with device-wide memory measurements, including
baseline/other processes. Encoding and the 2D effects use CPU, not GPU.
Unavailable nvidia-smi is recorded as an error, never reported as zero usage.

COMMITTING LATER

The old root-level outputs/, assets/ and script/ folders, and this project's
older reference/ copy, were moved to the system Recycle Bin after verifying
all retained files. Nothing was permanently deleted or committed. src/ stays
outside this folder. For a minimal source commit, include
script/, inputs/, opening-project/, requirements.txt, README.txt, .gitignore and
package-manifest.json. renders/ is ignored by this folder's .gitignore because
it contains generated artifacts; the latest video remains on disk.
Use Git LFS for media if that is your repository's policy. Do not copy
a Python virtualenv or runtime model installation into Git.
