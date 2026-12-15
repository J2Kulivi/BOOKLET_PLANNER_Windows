import unittest
from core.calculator import calculate_adjustment
from core.imposition import impose_saddle_stitch

class TestBooklet(unittest.TestCase):
    def test_adjustment_22(self):
        result = calculate_adjustment(22)
        self.assertEqual(result["blank_pages"], 2)
        self.assertEqual(result["total_pages"], 24)
        self.assertEqual(result["sheets"], 6)

    def test_four_pages(self):
        result = impose_saddle_stitch(4)
        self.assertEqual(result["sheets"][0]["front"], [4, 1])
        self.assertEqual(result["sheets"][0]["back"], [2, 3])

    def test_twenty_two_pages(self):
        result = impose_saddle_stitch(22)
        self.assertEqual(result["total_pages"], 24)
        self.assertEqual(result["sheets"][0]["front"], ["BRANCA 24", 1])
        self.assertEqual(result["sheets"][0]["back"], [2, "BRANCA 23"])
        self.assertEqual(result["sheets"][-1]["front"], [14, 11])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            calculate_adjustment(0)

if __name__ == "__main__":
    unittest.main()
