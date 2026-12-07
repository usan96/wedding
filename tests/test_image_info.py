# Fixtures were made once with Pillow (uv run --no-project --with pillow python ...), outside the repository.
import tempfile
import unittest
from pathlib import Path

from support import FIXTURES, ROOT
from image_info import image_size


class ImageSize(unittest.TestCase):
    def test_reads_each_supported_format(self):
        expected = {
            "portrait.jpg": (20, 30), "progressive.jpg": (20, 30), "landscape.png": (30, 20),
            "lossy.webp": (20, 30), "lossless.webp": (30, 20), "alpha.webp": (20, 30),
        }
        for name, size in expected.items():
            with self.subTest(name):
                self.assertEqual(image_size(FIXTURES / name), size)

    def test_applies_jpeg_exif_rotation(self):
        self.assertEqual(image_size(FIXTURES / "rotated.jpg"), (20, 30))

    def test_rejects_files_it_cannot_read(self):
        with self.assertRaises(ValueError):
            image_size(FIXTURES / "not-an-image.jpg")
        with tempfile.TemporaryDirectory() as folder:
            cut = Path(folder) / "cut.jpg"
            cut.write_bytes((FIXTURES / "portrait.jpg").read_bytes()[:10])
            with self.assertRaises(ValueError):
                image_size(cut)

    def test_matches_the_repository_photos(self):
        self.assertEqual(image_size(ROOT / "assets/cover-title.webp"), (1104, 480))
        self.assertEqual(image_size(ROOT / "assets/paper-texture.png"), (192, 192))


if __name__ == "__main__":
    unittest.main()
