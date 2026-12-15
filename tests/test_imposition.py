import unittest

from core.calculator import calculate_adjustment
from core.imposition import BindingMode, impose_booklet, page_label
from core.page_manager import parse_blank_positions


class TestImposition(unittest.TestCase):
    def test_calculate_adjustment_multiple_of_four(self):
        result = calculate_adjustment(22)
        self.assertEqual(result["original_pages"], 22)
        self.assertEqual(result["blank_pages"], 2)
        self.assertEqual(result["total_pages"], 24)
        self.assertEqual(result["sheets"], 6)
        self.assertEqual(result["blank_page_numbers"], [23, 24])

    def test_parse_blank_positions(self):
        self.assertEqual(parse_blank_positions("5, 12"), [5, 12])
        self.assertEqual(parse_blank_positions(""), [])

    def test_saddle_stitch_cover_lock(self):
        data = impose_booklet(
            page_count=8,
            binding_mode=BindingMode.SADDLE_STITCH,
            cover_lock=True,
        )
        self.assertEqual(data["total_pages"], 8)
        self.assertEqual(len(data["sheets"]), 2)
        self.assertEqual(data["sheets"][0]["front"], [8, 1])

    def test_perfect_bound_separate_cover(self):
        data = impose_booklet(
            page_count=22,
            binding_mode=BindingMode.PERFECT_BOUND,
            signature_size=8,
            separate_cover=True,
            spine_thickness_mm=3.5,
        )
        self.assertIsNotNone(data.get("cover"))
        self.assertEqual(data["cover"]["spine_mm"], 3.5)
        self.assertGreater(len(data["sheets"]), 0)
        signatures = {sh.get("signature") for sh in data["sheets"]}
        self.assertGreaterEqual(len(signatures), 2)

    def test_page_label(self):
        self.assertEqual(page_label(1), "1")
        self.assertEqual(page_label("BLANK"), "BLANK")


if __name__ == "__main__":
    unittest.main()
