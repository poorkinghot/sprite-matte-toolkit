# sprite-matte-toolkit

Lightweight Python + FFmpeg CLI toolkit for 2D game developers and AI sprite/video workflows.

## Capabilities

- **Chroma & Halo Unmatting (`unmatte`)**: Reverses magenta chromakey bleed or exterior white mattes along antialiased sprite silhouettes without washing out interior opaque tones.
- **Run-Length Connected-Component Slicing (`split`)**: Extracts floating subjects left-to-right without assuming fixed uniform grid cuts, with optional nearest-subject merging for small detached strokes or particles.
- **Tight Alpha Cropping & Clean Resize (`crop`)**: Finds exact alpha bounds, applies padding, and suppresses Lanczos low-alpha ringing.
- **Game Engine Cutscene Converter (`scripts/video-to-ogv.ps1`)**: Parameterized PowerShell wrapper around `ffmpeg` (`libtheora` + `libvorbis`) for `.ogv` playback in engines such as Godot.

## Installation

```bash
pip install -e .
```

Dependencies: Python 3.10+, `numpy`, `Pillow` (plus `ffmpeg` on `PATH` if using `video-to-ogv.ps1`).

## CLI Examples

```bash
# Remove magenta chromakey matte and pad by 8px
sprite-matte unmatte raw_sheet.png clean_sheet.png --mode auto --halo-cleanup --pad 8

# Slice multi-subject sheets cleanly without grid alignment assumptions
sprite-matte split clean_sheet.png out_frames/ --min-area 200 --pad 4

# Tight crop and cap max dimension to 360px
sprite-matte crop sprite.png sprite_cropped.png --max-dim 360 --pad 8
```

PowerShell OGV helper:

```powershell
.\scripts\video-to-ogv.ps1 -InputVideo .\intro.mp4 -OutputFile .\intro.ogv
```

## Tests

```bash
python -m unittest discover -s tests
```

## License

MIT
