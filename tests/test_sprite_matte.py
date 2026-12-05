import unittest
import numpy as np
from PIL import Image

from sprite_matte.components import extract_subjects, find_connected_components
from sprite_matte.unmatte import clean_white_halo, tight_crop_and_pad, unmatte_rgba


class SpriteMatteTests(unittest.TestCase):
    def test_magenta_chromakey_preserves_interior_and_keys_edge(self):
        arr = np.zeros((40, 40, 4), dtype=np.uint8)
        arr[:, :] = (255, 0, 255, 255)  # pure magenta background (>10% area)
        arr[10:30, 10:30] = (230, 180, 175, 255)  # opaque interior warm patch
        arr[10, 10:30] = (210, 80, 210, 255)  # magenta-tinted rim pixel
        out = unmatte_rgba(Image.fromarray(arr, "RGBA"), mode="auto")
        res = np.asarray(out)
        self.assertEqual(int(res[0, 0, 3]), 0)
        self.assertEqual(int(res[20, 20, 3]), 255)
        self.assertEqual(tuple(res[20, 20, :3]), (230, 180, 175))
        self.assertLessEqual(int(res[10, 15, 2]), int(res[10, 15, 1]))

    def test_white_halo_attenuates_only_bright_semi_transparent_rim(self):
        arr = np.zeros((20, 20, 4), dtype=np.uint8)
        arr[5:15, 5:15] = (250, 250, 250, 255)  # opaque bright interior stays intact
        arr[4, 5:15] = (245, 245, 245, 120)     # semi-transparent halo rim
        out = clean_white_halo(Image.fromarray(arr, "RGBA"))
        res = np.asarray(out)
        self.assertEqual(int(res[10, 10, 3]), 255)
        self.assertLess(int(res[4, 8, 3]), 120)

    def test_connected_components_and_detached_particle_merge(self):
        arr = np.zeros((60, 100, 4), dtype=np.uint8)
        arr[10:35, 10:35] = (40, 200, 120, 255)  # left subject (area 625)
        arr[12:15, 38:41] = (40, 200, 120, 255)  # small detached particle near left (area 9)
        arr[10:35, 65:90] = (90, 120, 240, 255)  # right subject (area 625)
        comps = find_connected_components(arr[:, :, 3] > 0)
        self.assertEqual(len(comps), 3)

        subjects = extract_subjects(Image.fromarray(arr, "RGBA"), min_subject_area=200, merge_detached=True, pad=0)
        self.assertEqual(len(subjects), 2)
        _left_img, left_box = subjects[0]
        _right_img, right_box = subjects[1]
        self.assertEqual(left_box, (10, 10, 41, 35))
        self.assertEqual(right_box, (65, 10, 90, 35))

    def test_tight_crop_and_pad(self):
        arr = np.zeros((50, 50, 4), dtype=np.uint8)
        arr[15:25, 20:30] = (255, 120, 60, 255)
        cropped = tight_crop_and_pad(Image.fromarray(arr, "RGBA"), pad=4)
        self.assertEqual(cropped.size, (20, 20))


if __name__ == "__main__":
    unittest.main()
