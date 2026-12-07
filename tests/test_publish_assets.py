import tempfile
import unittest
from pathlib import Path

from support import FIXTURES
import publish_assets
from image_info import image_size


@unittest.skipUnless(publish_assets.can_resize(), "Pillow not installed")
class PublishAssets(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

    def test_thumbnails_are_upright_and_never_upscaled(self):
        from PIL import Image

        source = self.folder / "rotated.jpg"
        exif = Image.Exif()
        exif[0x0112] = 6
        Image.new("RGB", (1500, 1000), (120, 140, 160)).save(source, exif=exif)
        made = publish_assets.write_thumbnails(source, self.folder, "001")
        self.assertEqual([width for _, width in made], [400, 640, 960])
        for path, width in made:
            self.assertEqual(path, self.folder / f"001-{width}.webp")
            self.assertEqual(image_size(path), (width, round(width * 1.5)))

    def test_small_source_gets_no_thumbnail(self):
        self.assertEqual(publish_assets.write_thumbnails(FIXTURES / "portrait.jpg", self.folder, "x"), [])

    def test_average_color_of_a_flat_image(self):
        from PIL import Image

        source = self.folder / "flat.png"
        Image.new("RGB", (40, 40), (200, 100, 50)).save(source)
        self.assertEqual(publish_assets.average_color(source), "#c86432")


if __name__ == "__main__":
    unittest.main()
