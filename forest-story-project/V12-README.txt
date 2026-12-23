V12 - SELF-CONTAINED FOREST VIDEO PROJECT

WATCH
  delivery/video-compatible.mp4

The compatible copy uses standard H.264 High, yuv420p and AAC for downloaded
playback. Face correction, timing and animation are retained; video is encoded
at CRF 18, with a small quality tradeoff. Audio is copied without re-encoding.
delivery/video.mp4 is the lossless master and may require VLC for playback.
After rebuilding the master, export a compatible copy with:
  python3 script/export_compatible_video.py --source rebuilt-delivery/video.mp4 --output rebuilt-delivery/video-compatible.mp4

This is the same 97.041667-second, 1920x1080, 24-fps story as V11, rebuilt
from inputs inside this folder. Only the prior screen-left cheek correction
is applied. Dialogue, timing, scenes, eyes, mouth, birds, water, breeze,
characters and subtitles are unchanged. Synthetic preview voices retained.
Lossless H.264 preserves video pixels; the finished file is relatively large.

KEEP THIS ENTIRE V12 FOLDER
  script/           Renderers and package-relative rebuild command.
  inputs/           Opening video, artwork, audio, fonts/licenses, lip-sync cues,
                    and the two new scenes' script, diagrams and timing.
  opening-project/  Editable original opening configuration and prepared assets.
  sources/          Minimal retained V9 and V10 inputs required by the pipeline.
  delivery/         New finished full video, correction patch, subtitles and logs.
  requirements.txt  Pillow dependency.
  package-manifest.json  Relative file paths, sizes and SHA-256 checksums.

No files in the older sibling V9, V10 or V11 render folders are read.
Once V12 is verified and backed up, those older sibling render folders can
be deleted. Do not delete sources/ inside V12: these are required inputs,
not disposable previews. Nothing is automatically deleted by these scripts.

REBUILD THE FINISHED VIDEO
From this folder, choose an output folder that does not already exist:
  python3 script/rebuild_v12.py --output rebuilt-delivery

On the current machine:
  /home/azureuser/code/common-virtual-env/bin/python script/rebuild_v12.py --output rebuilt-delivery

Needs Python with Pillow from requirements.txt, FFmpeg with libass and FFprobe.
No Blender, network, voice model or Rhubarb is needed for the retained story.
The folder can be moved together; operational paths resolve within V12.
Absolute paths in historic manifests are provenance, not input dependencies.

REBUILD EARLIER STAGES AFTER EDITING
  python3 script/create_complete_forest_story.py --output rebuilt-base
  python3 script/append_two_forest_scenes.py --source rebuilt-base --output rebuilt-two-scenes
  python3 script/correct_face_side.py --source rebuilt-two-scenes --clean-image rebuilt-base/images/opening-last-frame.png --output rebuilt-corrected

Existing retained WAVs and cues are used. If dialogue is changed, new speech,
timing, mixes and matching lip-sync cues must be supplied. Optional --prepare
and --realign need local Piper/Rhubarb/model installations, not bundled here.
Rebuilding the original opening from editable Blender layers additionally
requires the repository's src/ renderer, Blender and its runtime dependencies.
The complete-story pipeline instead uses the packaged inputs/opening.mp4.
