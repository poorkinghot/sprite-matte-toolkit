"""Run-length connected components and non-grid sprite extraction."""

from __future__ import annotations

import numpy as np
from PIL import Image


def find_connected_components(mask: np.ndarray, min_area: int = 3) -> list[dict]:
    """Extract connected components using horizontal run-length union-find.

    Returns components sorted descending by pixel area, each containing:
    ``area``, ``box`` ``(x0, y0, x1, y1)``, and raw ``runs`` ``(y, x0, x1)``.
    """
    parent: list[int] = []
    rows: list[tuple[int, int, int, int]] = []

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    prev: list[tuple[int, int, int]] = []
    for y, row in enumerate(mask.astype(bool)):
        changes = np.diff(np.r_[False, row, False].astype(np.int8))
        spans = list(zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)))
        current: list[tuple[int, int, int]] = []
        j = 0
        for x0, x1 in spans:
            label = len(parent)
            parent.append(label)
            while j < len(prev) and prev[j][1] < x0:
                j += 1
            k = j
            while k < len(prev) and prev[k][0] <= x1:
                parent[find(prev[k][2])] = find(label)
                k += 1
            current.append((int(x0), int(x1), label))
            rows.append((y, int(x0), int(x1), label))
        prev = current

    groups: dict[int, list[tuple[int, int, int]]] = {}
    for y, x0, x1, label in rows:
        groups.setdefault(find(label), []).append((y, x0, x1))

    result = []
    for runs in groups.values():
        area = sum(x1 - x0 for _, x0, x1 in runs)
        if area >= min_area:
            box = (
                min(v[1] for v in runs),
                min(v[0] for v in runs),
                max(v[2] for v in runs),
                max(v[0] for v in runs) + 1,
            )
            result.append({"area": int(area), "box": box, "runs": runs})
    return sorted(result, key=lambda item: item["area"], reverse=True)


def extract_subjects(
    im: Image.Image,
    min_subject_area: int = 200,
    merge_detached: bool = True,
    pad: int = 4,
) -> list[tuple[Image.Image, tuple[int, int, int, int]]]:
    """Slice subjects from a sprite sheet left-to-right without fixed grid cuts.

    Small detached particles (such as stray strokes or sparks) can optionally be
    merged into the closest primary subject bounding box.
    """
    rgba = im.convert("RGBA")
    arr = np.asarray(rgba)
    mask = arr[:, :, 3] > 0
    comps = find_connected_components(mask, min_area=3)
    primary = [comp for comp in comps if comp["area"] >= min_subject_area]
    if not primary:
        return []

    primary.sort(key=lambda comp: comp["box"][0])
    assigned = [list(comp["runs"]) for comp in primary]

    if merge_detached:
        small_parts = [comp for comp in comps if comp["area"] < min_subject_area]
        for part in small_parts:
            x0, y0, x1, y1 = part["box"]
            cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0

            def dist_sq(idx: int) -> float:
                left, top, right, bottom = primary[idx]["box"]
                dx = max(left - cx, 0.0, cx - right)
                dy = max(top - cy, 0.0, cy - bottom)
                return dx * dx + dy * dy

            target_idx = min(range(len(primary)), key=dist_sq)
            assigned[target_idx].extend(part["runs"])

    outputs: list[tuple[Image.Image, tuple[int, int, int, int]]] = []
    for runs in assigned:
        bx0 = min(v[1] for v in runs)
        by0 = min(v[0] for v in runs)
        bx1 = max(v[2] for v in runs)
        by1 = max(v[0] for v in runs) + 1
        out_w = (bx1 - bx0) + pad * 2
        out_h = (by1 - by0) + pad * 2
        canvas = np.zeros((out_h, out_w, 4), dtype=np.uint8)
        for y, l, r in runs:
            canvas[y - by0 + pad, (l - bx0 + pad) : (r - bx0 + pad)] = arr[y, l:r]
        outputs.append((Image.fromarray(canvas, "RGBA"), (bx0, by0, bx1, by1)))
    return outputs
