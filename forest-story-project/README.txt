FOREST STORY - SELF-CONTAINED EDITABLE PROJECT

Viaan is the older brother in blue; Yuvaan is the younger brother in orange.
The voices are synthetic preview performances.

LATEST SELF-CONTAINED PACKAGE: V12

LATEST CONSISTENT-INSET VIDEO: V13
  renders/forest-brothers-consistent-insets-v13/video.mp4

V13 uses the same 282x192 framed rectangles for the new leaf and roots lessons
as the earlier insets, with edge-to-edge image content. The new leaves inset
begins at 69.125 seconds; head reactions start 0.35 seconds after each inset.
Roots are placed at (520,800), 150 pixels lower than V12. The boys gently
lower their heads toward it. Earlier subtitle punctuation is rebuilt, and the
screen-left cheek correction and compatible H.264 High encoding are retained.

Reproduce from retained V12 inputs into a new output folder:
  python3 script/create_consistent_v13.py --output renders/another-consistent-video

  renders/forest-brothers-self-contained-v12/delivery/video-compatible.mp4

For downloaded playback, use videos/video-compatible.mp4. It retains the face
correction with standard H.264 High video and copied AAC audio. The lossless
video.mp4 master uses High 4:4:4 Predictive, unsupported by some players.
Re-export without replacing the master:
  python3 script/export_compatible_video.py --source videos/video.mp4 --output videos/another-compatible.mp4

Keep the entire forest-brothers-self-contained-v12 folder. It includes all
editable retained inputs, minimal source media, scripts and its own README.
Its video frames and audio match V11; an independent rebuild was verified
without accessing older V9, V10 or V11 render folders.

Those three older sibling render folders are now safe to delete after backing
up V12. Do not delete V12's internal sources/, inputs/ or opening-project/.
No older folders have been deleted automatically.

Rebuild using only V12:
  python3 renders/forest-brothers-self-contained-v12/script/rebuild_v12.py --output renders/forest-brothers-self-contained-v12/rebuilt-delivery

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

TWO-SCENE EXTENSION

New full video:
  renders/forest-brothers-two-scenes-v10-final/video.mp4

This adds sunlight-and-leaves and water-from-roots lessons after V9. V9's
encoded video frames are copied unchanged, not overwritten or re-rendered.
The approved forest, boys, tree face, names and subtitle styling are retained.
Water, flying birds and leaf breeze continue using the original global time;
only isolated teaching insets dissolve between the two new scenes.

Rebuild into a new output folder:
  python3 script/append_two_forest_scenes.py --output renders/another-extension

inputs/part2/ retains local preview WAVs, lip-sync cues, cropped diagrams and
the two-scene script/timing manifest. Rebuilding needs V9's retained render
and the packaged inputs, Pillow, FFmpeg and FFprobe. No voice model is needed.
The optional --prepare generates new inputs using local Piper and Rhubarb,
and refuses to replace an existing inputs folder. Use --inputs to select a
new folder. New speech uses the retained Lessac model family; historic
continuation pitch parameters were not preserved, so timbre needs listening
approval. New sentence subtitle timing is estimated within measured WAVs.

FACE-SIDE CORRECTION

Latest face-corrected full video:
  renders/forest-brothers-face-side-v11/video.mp4

Only a feathered screen-left cheek/bark region is restored from the original
artwork, including the original gradual face reveal. V10 remains untouched.
Eyes, mouth animation, audio, scene timing, birds, water, breeze, characters
and subtitles are retained. Lossless H.264 makes this file larger than V10.

Rebuild into a new output folder:
  python3 script/correct_face_side.py --output renders/another-face-correction

Keep the V10 render, V9's images/opening-last-frame.png and inputs/opening.mp4
for reproduction. The correction mask, patch video and provenance manifest
are retained alongside the new video.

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
