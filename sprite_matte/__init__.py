"""Sprite matte cleanup and connected-component slicing utilities."""

from .unmatte import clean_white_halo, resize_rgba_clean, tight_crop_and_pad, unmatte_rgba
from .components import extract_subjects, find_connected_components

__all__ = [
    "clean_white_halo",
    "extract_subjects",
    "find_connected_components",
    "resize_rgba_clean",
    "tight_crop_and_pad",
    "unmatte_rgba",
]
