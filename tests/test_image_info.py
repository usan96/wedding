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

    def test_applies_little_endian_exif_rotation(self):
        # rotated.jpg stores its EXIF block big-endian ("MM"); many phones, Samsung's among them, write "II".
        jpeg = (FIXTURES / "rotated.jpg").read_bytes()
        start = jpeg.index(b"\xff\xe1")
        end = start + 2 + int.from_bytes(jpeg[start + 2:start + 4], "big")
        self.assertEqual(jpeg[start + 10:start + 14], b"MM\x00*")

        def with_orientation(value):
            entry = (0x0112).to_bytes(2, "little") + (3).to_bytes(2, "little") + (1).to_bytes(4, "little")
            tiff = b"II*\x00" + (8).to_bytes(4, "little") + (1).to_bytes(2, "little")
            tiff += entry + value.to_bytes(2, "little") + b"\x00\x00" + (0).to_bytes(4, "little")
            payload = b"Exif\x00\x00" + tiff
            return jpeg[:start] + b"\xff\xe1" + (len(payload) + 2).to_bytes(2, "big") + payload + jpeg[end:]

        with tempfile.TemporaryDirectory() as folder:
            for orientation, size in ((6, (20, 30)), (8, (20, 30)), (3, (30, 20)), (1, (30, 20))):
                photo = Path(folder) / f"little-endian-{orientation}.jpg"
                photo.write_bytes(with_orientation(orientation))
                with self.subTest(orientation=orientation):
                    self.assertEqual(image_size(photo), size)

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
