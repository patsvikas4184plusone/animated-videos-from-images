# Photosynthesis visual preview

`preview-illustrated/visual-only.mp4` is the latest silent draft. It keeps the
original dialogue timing and forest scene, with thin-framed crops from the
leaf-kitchen, roots, and oxygen illustrations. The matching `inset-*.png`
images are retained in the same folder.

`preview-focused/visual-only.mp4` is the earlier isolated-leaf draft.

`preview-voiced/voiced-preview.mp4` is a standalone preview with offline
eSpeak NG voices, a closer teaching inset, and upward head reactions. The tree
mouth responds to the volume of its speech, not phonemes; visual transitions
are approximate. The boys do not have individually articulated mouths.
The synthetic voices differ from the original Piper performances. Recordings,
phoneme-aligned lip-sync, and timing refinement are still needed for delivery.

`preview/silent-preview.mp4` retains the earlier silent 45-second visual draft.

`overlay-sprites.png` contains the generated overlay artwork. The individual
PNG crops and the forest base frame are in `preview/`. The crops are still
images; their motion is created by the preview renderer.

The four teaching diagrams are copied from the
[part 2 assets](https://github.com/patsvikas4184plusone/animated-images/tree/main/forest-image-10-year-widescreen/assets-for-video-creation-part2)
at commit `1325aa821e30f1033d4a6ef31e52f56b96979f2d`. The forest base
frame comes from `videos/video-compatible.mp4`. The generated sprites are
derived visually from those diagrams.

To render another voiced preview, install `requirements.txt`, FFmpeg and
eSpeak NG, then run from the project directory:

```sh
python3 animation-video3/create_part3_visual_preview.py --output animation-video3/another-preview
```

Add `--silent` to reuse the retained preview timing and produce a video
without audio or requiring eSpeak NG. The output directory must not already exist.
For voiced renders, individual generated WAVs,
the combined dialogue, extracted sprites, and a timing manifest are retained
alongside the video.
