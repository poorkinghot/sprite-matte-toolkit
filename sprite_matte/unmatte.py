"""Chroma-key unmatting, exterior halo removal, and tight sprite cropping."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter


def unmatte_rgba(
    im: Image.Image,
    mode: str = "auto",
    clear_alpha_threshold: float = 0.035,
) -> Image.Image:
    """Reverse magenta or white silhouette matte color along antialiased edges.

    Parameters
    ----------
    im:
        Input Pillow image (converted to RGBA internally).
    mode:
        ``"auto"`` detects magenta chromakey regions automatically (>10% area),
        falling back to exterior white-matte reversal on existing alpha edges.
        Use ``"magenta"`` or ``"white"`` to force a specific path.
    clear_alpha_threshold:
        Alpha values strictly below this ratio (0..1) are zeroed out cleanly.
    """
    if mode not in {"auto", "magenta", "white"}:
        raise ValueError(f"Unsupported unmatte mode: {mode}")

    rgba = np.asarray(im.convert("RGBA")).copy()
    rgb = rgba[:, :, :3].astype(np.float32)
    alpha = rgba[:, :, 3].astype(np.float32) / 255.0
    r, g, b = rgb.transpose(2, 0, 1)

    magenta = (r > 190) & (b > 160) & (g < 100) & ((b - g) > 85)
    use_magenta = mode == "magenta" or (mode == "auto" and float(magenta.mean()) > 0.1)

    if use_magenta:
        bg_mask = Image.fromarray((magenta * 255).astype(np.uint8))
        edge = np.asarray(bg_mask.filter(ImageFilter.MaxFilter(7))) > 0
        spill = np.clip((np.minimum(r, b) - g) / 255.0, 0.0, 1.0)
        key_alpha = 1.0 - spill
        key_alpha[(r > 225) & (b > 225) & (g < 45)] = 0.0
        affected = edge & (b > g + 12) & (r > g + 25)
        alpha[affected] *= key_alpha[affected]
        safe = np.maximum(key_alpha, 0.01)
        for channel_idx, matte_val in enumerate((255.0, 0.0, 255.0)):
            recovered = (rgb[:, :, channel_idx] - (1.0 - key_alpha) * matte_val) / safe
            rgb[:, :, channel_idx][affected] = np.clip(recovered[affected], 0.0, 255.0)
        rgb[:, :, 2][affected] = np.minimum(rgb[:, :, 2][affected], rgb[:, :, 1][affected])
    else:
        clear = Image.fromarray(((alpha < 0.02) * 255).astype(np.uint8))
        edge = np.asarray(clear.filter(ImageFilter.MaxFilter(5))) > 0
        white = edge & (alpha < 0.85) & (rgb.min(axis=2) > 235)
        safe = np.maximum(alpha, 0.01)
        for channel_idx in range(3):
            recovered = (rgb[:, :, channel_idx] - 255.0 * (1.0 - alpha)) / safe
            rgb[:, :, channel_idx][white] = np.clip(recovered[white], 0.0, 255.0)

    alpha[alpha < clear_alpha_threshold] = 0.0
    rgba[:, :, :3] = np.rint(rgb).astype(np.uint8)
    rgba[:, :, 3] = np.rint(alpha * 255.0).astype(np.uint8)
    rgba[rgba[:, :, 3] == 0] = 0
    return Image.fromarray(rgba, "RGBA")


def clean_white_halo(
    im: Image.Image,
    edge_alpha_max: int = 235,
    lum_threshold: float = 215.0,
    zero_alpha_below: int = 12,
) -> Image.Image:
    """Attenuate pale halos on semi-transparent boundary pixels only."""
    arr = np.asarray(im.convert("RGBA")).astype(np.float32)
    alpha = arr[:, :, 3]
    edge = (alpha > 0) & (alpha < edge_alpha_max)
    brightness = (arr[:, :, 0] + arr[:, :, 1] + arr[:, :, 2]) / 3.0
    halo = edge & (brightness > lum_threshold)
    arr[halo, 3] = np.clip(arr[halo, 3] * 0.45, 0.0, 255.0)
    arr[arr[:, :, 3] < zero_alpha_below] = 0.0
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def tight_crop_and_pad(
    im: Image.Image,
    max_dim: int | None = None,
    pad: int = 8,
    alpha_threshold: int = 14,
) -> Image.Image:
    """Crop tightly around non-transparent pixels, optionally scale, and pad."""
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba)
    ys, xs = np.where(arr[:, :, 3] > alpha_threshold)
    if len(xs) == 0 or len(ys) == 0:
        return rgba

    x0 = max(0, int(xs.min()) - 1)
    y0 = max(0, int(ys.min()) - 1)
    x1 = min(arr.shape[1], int(xs.max()) + 2)
    y1 = min(arr.shape[0], int(ys.max()) + 2)
    cropped = rgba.crop((x0, y0, x1, y1))

    if max_dim is not None and max_dim > 0:
        w, h = cropped.size
        scale = min(1.0, max_dim / max(w, h))
        if scale < 1.0:
            cropped = resize_rgba_clean(
                cropped,
                (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            )

    if pad <= 0:
        return cropped
    nw, nh = cropped.size
    canvas = Image.new("RGBA", (nw + pad * 2, nh + pad * 2), (0, 0, 0, 0))
    canvas.paste(cropped, (pad, pad))
    return canvas


def resize_rgba_clean(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Resize RGBA sprites with Lanczos while suppressing low-alpha ringing."""
    out = im.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
    arr = np.asarray(out).copy()
    edge = (arr[:, :, 3] < 100) & (arr[:, :, 2] > arr[:, :, 1])
    arr[:, :, 2][edge] = arr[:, :, 1][edge]
    arr[arr[:, :, 3] < 12] = 0
    return Image.fromarray(arr, "RGBA")
