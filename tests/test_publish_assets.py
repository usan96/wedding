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
        self.assertEqual([width for _, width in made], [320, 480, 720, 960])
        for path, width in made:
            self.assertEqual(path, self.folder / f"001-{width}.webp")
            self.assertEqual(image_size(path), (width, round(width * 1.5)))

    def test_thumbnails_keep_the_colour_profile(self):
        from PIL import Image, ImageCms

        source = self.folder / "profiled.jpg"
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        Image.new("RGB", (1200, 1600), (120, 140, 160)).save(source, icc_profile=profile)
        made = publish_assets.write_thumbnails(source, self.folder, "001")
        self.assertTrue(made)
        for path, _ in made:
            with self.subTest(path.name), Image.open(path) as thumbnail:
                self.assertTrue(thumbnail.info.get("icc_profile"))

    def test_thumbnails_of_a_non_rgb_source_drop_its_profile(self):
        from PIL import Image, ImageCms

        source = self.folder / "grey.jpg"
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        Image.new("L", (1200, 1600), 128).save(source, icc_profile=profile)
        with Image.open(source) as saved:
            self.assertEqual(saved.mode, "L")
            self.assertTrue(saved.info.get("icc_profile"))
        made = publish_assets.write_thumbnails(source, self.folder, "002")
        self.assertTrue(made)
        for path, _ in made:
            with self.subTest(path.name), Image.open(path) as thumbnail:
                self.assertFalse(thumbnail.info.get("icc_profile"))

    def test_small_source_gets_no_thumbnail(self):
        self.assertEqual(publish_assets.write_thumbnails(FIXTURES / "portrait.jpg", self.folder, "x"), [])

    def test_average_color_of_a_flat_image(self):
        from PIL import Image

        source = self.folder / "flat.png"
        Image.new("RGB", (40, 40), (200, 100, 50)).save(source)
        self.assertEqual(publish_assets.average_color(source), "#c86432")


    def test_write_resized_limits_the_width_and_keeps_the_ratio(self):
        from PIL import Image

        source = self.folder / "wide.jpg"
        Image.new("RGB", (1500, 1000), (120, 140, 160)).save(source)
        self.assertEqual(publish_assets.write_resized(source, self.folder / "out.webp", 1200), (1200, 800))
        self.assertEqual(image_size(self.folder / "out.webp"), (1200, 800))

    def test_write_resized_never_upscales(self):
        from PIL import Image

        source = self.folder / "small.png"
        Image.new("RGB", (600, 400), (120, 140, 160)).save(source)
        self.assertEqual(publish_assets.write_resized(source, self.folder / "small.webp", 1200), (600, 400))
        self.assertEqual(image_size(self.folder / "small.webp"), (600, 400))

    def test_write_resized_is_upright(self):
        from PIL import Image

        source = self.folder / "turned.jpg"
        exif = Image.Exif()
        exif[0x0112] = 6
        Image.new("RGB", (1500, 1000), (120, 140, 160)).save(source, exif=exif)
        self.assertEqual(publish_assets.write_resized(source, self.folder / "turned.webp", 1200), (1000, 1500))
        self.assertEqual(image_size(self.folder / "turned.webp"), (1000, 1500))

if __name__ == "__main__":
    unittest.main()
