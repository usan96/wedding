import unittest

from support import generator


class GalleryLayout(unittest.TestCase):
    def test_run_row_sizes(self):
        expected = {0: [], 1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [3, 2], 6: [3, 3], 7: [2, 3, 2], 8: [3, 2, 3],
                    9: [3, 3, 3], 10: [3, 2, 2, 3], 11: [3, 3, 2, 3], 12: [3, 3, 3, 3], 13: [3, 2, 3, 2, 3],
                    16: [3, 2, 3, 3, 2, 3]}
        for count, rows in expected.items():
            with self.subTest(count):
                self.assertEqual(generator.run_row_sizes(count), rows)

    def test_landscape_photos_take_a_whole_row(self):
        portrait, landscape = (1067, 1600), (1600, 1067)
        sizes = [portrait] * 8 + [landscape] + [portrait] * 7
        self.assertEqual(generator.gallery_rows(sizes),
                         [[0, 1, 2], [3, 4], [5, 6, 7], [8], [9, 10], [11, 12, 13], [14, 15]])

    def test_gallery_rows_edge_cases(self):
        self.assertEqual(generator.gallery_rows([]), [])
        self.assertEqual(generator.gallery_rows([(1067, 1600)]), [[0]])
        self.assertEqual(generator.gallery_rows([(1600, 1067)] * 3), [[0], [1], [2]])
        self.assertEqual(generator.gallery_rows([(1000, 1000)] * 2), [[0, 1]])   # square counts as portrait


if __name__ == "__main__":
    unittest.main()
