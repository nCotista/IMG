"""Object-level regressions from the user's image-2 review, not full ground truth."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2

from lemon_counter import process_lemon_image


ROOT = Path(__file__).resolve().parent
IMAGE2 = "lemon_tree2_6a924be2db8e0.jpg"


class AutomaticReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / "configs.json").read_text())
        cls.params = cls.config["default"] | cls.config["images"][IMAGE2]["params"]
        cls.image = cv2.imread(str(ROOT / IMAGE2))
        # Feedback must not be consulted during inference. Coordinates below are
        # test annotations only; the detector receives just pixels and parameters.
        with patch("builtins.open", side_effect=AssertionError("Inference tried to read a file")):
            cls.result = process_lemon_image(cls.image, cls.params)

    def assert_reference_cases(self, result, transform=lambda x, y: (x, y)):
        labels = result["instance_labels"]
        fruit = []
        for x, y in ((296, 180), (276, 141), (235, 253)):
            xx, yy = transform(x, y)
            fruit.append(int(labels[yy, xx]))
        self.assertTrue(all(label > 0 for label in fruit), "A reference fruit is missing")
        self.assertEqual(len(set(fruit)), 3, "Distinct fruit were merged")
        for x, y in ((368, 160), (113, 262)):
            xx, yy = transform(x, y)
            self.assertEqual(int(labels[yy, xx]), 0, "A reviewed leaf is still counted")

    def test_reference_errors_are_corrected_automatically(self):
        self.assert_reference_cases(self.result)
        self.assertEqual(self.result["count"], 26)
        self.assertEqual([d["label"] for d in self.result["detections"]], list(map(str, range(1, 27))))

    def test_reference_cases_follow_image_translation(self):
        shifted = cv2.copyMakeBorder(self.image, 23, 17, 31, 19, cv2.BORDER_CONSTANT, value=(140, 100, 70))
        result = process_lemon_image(shifted, self.params)
        self.assert_reference_cases(result, lambda x, y: (x+31, y+23))

    def test_reference_cases_follow_horizontal_flip(self):
        result = process_lemon_image(cv2.flip(self.image, 1), self.params)
        self.assert_reference_cases(result, lambda x, y: (self.image.shape[1]-1-x, y))

    def test_retained_automatic_candidates_are_preserved(self):
        baseline = json.loads((ROOT / "output/before_automatic_refinement" / Path(IMAGE2).stem / "metrics.json").read_text())
        for old in baseline["detections"]:
            if old["id"] in (15, 19, 26):
                continue
            # These candidates were not independently verified as fruit; this
            # checks for collateral changes while fixing the reviewed mistakes.
            with self.subTest(old_id=old["id"]):
                self.assertTrue(any(d["bbox"] == old["bbox"] for d in self.result["detections"]))

    def test_other_three_image_counts_do_not_change(self):
        expected = {"lemon_tree1_6a924bd59d867.jpg": 7,
                    "lemon_tree3_6a924bf555b84.jpg": 14,
                    "lemon_tree4_6a924c044eed2.jpg": 166}
        for name, count in expected.items():
            with self.subTest(image=name):
                p = self.config["default"] | self.config["images"][name]["params"]
                self.assertEqual(process_lemon_image(cv2.imread(str(ROOT / name)), p)["count"], count)


if __name__ == "__main__":
    unittest.main()
