"""Command-line interface for sprite-matte-toolkit."""

from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image

from .components import extract_subjects
from .unmatte import clean_white_halo, tight_crop_and_pad, unmatte_rgba


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sprite-matte",
        description="Clean chroma/white matte fringes and slice sprites without fixed grid cuts.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_unmatte = sub.add_parser("unmatte", help="Remove magenta or white matte fringes from an image")
    p_unmatte.add_argument("input", type=Path, help="Source image path")
    p_unmatte.add_argument("output", type=Path, help="Output RGBA PNG path")
    p_unmatte.add_argument("--mode", choices=["auto", "magenta", "white"], default="auto")
    p_unmatte.add_argument("--halo-cleanup", action="store_true", help="Also run exterior white halo attenuation")
    p_unmatte.add_argument("--max-dim", type=int, default=None, help="Optional max pixel dimension after cropping")
    p_unmatte.add_argument("--pad", type=int, default=8, help="Transparent padding in pixels")

    p_split = sub.add_parser("split", help="Extract subjects left-to-right using connected components")
    p_split.add_argument("input", type=Path, help="Source sprite sheet PNG path")
    p_split.add_argument("out_dir", type=Path, help="Directory where subject_XX.png frames are written")
    p_split.add_argument("--min-area", type=int, default=200, help="Minimum area for primary subjects")
    p_split.add_argument("--pad", type=int, default=4, help="Padding around each extracted sprite")

    p_crop = sub.add_parser("crop", help="Tightly crop an RGBA image around its visible alpha bounds")
    p_crop.add_argument("input", type=Path)
    p_crop.add_argument("output", type=Path)
    p_crop.add_argument("--max-dim", type=int, default=None)
    p_crop.add_argument("--pad", type=int, default=8)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "unmatte":
        im = Image.open(args.input)
        cleaned = unmatte_rgba(im, mode=args.mode)
        if args.halo_cleanup:
            cleaned = clean_white_halo(cleaned)
        if args.max_dim is not None or args.pad > 0:
            cleaned = tight_crop_and_pad(cleaned, max_dim=args.max_dim, pad=args.pad)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        cleaned.save(args.output)
        return 0

    if args.command == "split":
        im = Image.open(args.input)
        subjects = extract_subjects(im, min_subject_area=args.min_area, pad=args.pad)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for idx, (frame, _box) in enumerate(subjects):
            frame.save(args.out_dir / f"frame_{idx:02d}.png")
        return 0

    if args.command == "crop":
        im = Image.open(args.input)
        cropped = tight_crop_and_pad(im, max_dim=args.max_dim, pad=args.pad)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        cropped.save(args.output)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
