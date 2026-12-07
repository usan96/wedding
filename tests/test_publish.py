import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import ROOT, generator
import publish_assets
from image_info import image_size

INVITATION = generator.load_invitation()


def build_bundle(add_cleanup):
    """Build the publish bundle into a new temporary folder; return (bundle, standard output)."""
    temporary = tempfile.TemporaryDirectory()
    add_cleanup(temporary.cleanup)
    bundle = Path(temporary.name) / "site"
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        generator.write_publish_bundle(INVITATION, bundle)
    return bundle, output.getvalue()


@unittest.skipUnless(INVITATION.status == "confirmed", "invitation is not confirmed")
class PublishBundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle, cls.output = build_bundle(cls.addClassCleanup)
        cls.page = (cls.bundle / "index.html").read_text(encoding="utf-8")

    def test_bundle_inlines_styles(self):
        self.assertIn("<style>", self.page)
        self.assertFalse((self.bundle / "styles.css").exists())
        self.assertNotRegex(self.page, r'<link rel="stylesheet" href="\./styles\.css">')

    def test_bundle_has_share_photo_and_favicon(self):
        self.assertEqual((self.bundle / "assets/share.jpg").read_bytes(), INVITATION.share_photo.read_bytes())
        self.assertEqual((self.bundle / "assets/favicon.svg").read_bytes(),
                         (ROOT / "assets/favicon.svg").read_bytes())
        self.assertRegex(self.page, r'<meta property="og:image" content="[^"]*/assets/share\.jpg">')

    def test_bundle_has_a_calendar_file(self):
        text = (self.bundle / "wedding.ics").read_text(encoding="utf-8").replace("\r\n ", "")
        self.assertIn(f"SUMMARY:{INVITATION.groom_name} ♥ {INVITATION.bride_name}", text)

    def test_bundle_keeps_full_gallery_photos(self):
        for number, photo in enumerate(INVITATION.gallery_photos, start=1):
            copy = self.bundle / "assets/gallery" / f"{number:03d}{photo.path.suffix.lower()}"
            with self.subTest(photo.path.name):
                self.assertEqual(copy.read_bytes(), photo.path.read_bytes())

    def test_bundle_has_every_invitation_font(self):
        for name in ("gowun-batang.woff2", "cormorant-garamond-500.woff2",
                     "cormorant-garamond-500-italic.woff2", "gowun-batang-OFL.txt",
                     "cormorant-garamond-OFL.txt"):
            with self.subTest(name):
                self.assertIn(name, generator.INVITATION_FONTS)
        for font in generator.INVITATION_FONTS:
            with self.subTest(font):
                self.assertTrue((self.bundle / generator.FONT_ASSETS / font).is_file())

    @unittest.skipUnless(publish_assets.can_resize(), "Pillow not installed")
    def test_thumbnails_written_and_referenced(self):
        thumbnail = self.bundle / "assets/gallery/001-320.webp"
        self.assertTrue(thumbnail.is_file())
        srcsets = re.findall(r'srcset="([^"]+)"', self.page)
        self.assertTrue(any("./assets/gallery/001-320.webp 320w" in srcset for srcset in srcsets))
        self.assertEqual(image_size(thumbnail)[0], 320)

    @unittest.skipUnless(publish_assets.can_subset(), "fontTools not installed")
    def test_fonts_are_subset_and_cover_the_page(self):
        from fontTools.ttLib import TTFont

        source_size = (ROOT / generator.FONT_ASSETS / "gowun-dodum.woff2").stat().st_size
        bundle_size = (self.bundle / generator.FONT_ASSETS / "gowun-dodum.woff2").stat().st_size
        self.assertLess(bundle_size, source_size * 0.25)

        text = self.page + (self.bundle / "invitation.js").read_text(encoding="utf-8")
        for font in generator.INVITATION_FONTS:
            if not font.endswith(".woff2"):
                continue
            source_map = TTFont(ROOT / generator.FONT_ASSETS / font).getBestCmap()
            bundle_map = TTFont(self.bundle / generator.FONT_ASSETS / font).getBestCmap()
            missing = sorted({ch for ch in text if ord(ch) in source_map and ord(ch) not in bundle_map})
            with self.subTest(font):
                self.assertEqual(missing, [])

    def test_bundle_without_optimizers(self):
        with mock.patch.object(publish_assets, "can_resize", return_value=False), \
                mock.patch.object(publish_assets, "can_subset", return_value=False):
            bundle, output = build_bundle(self.addCleanup)
        page = (bundle / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("-320.webp", page)
        self.assertEqual(list((bundle / "assets/gallery").glob("*-320.webp")), [])
        self.assertNotIn("srcset", page)
        for font in generator.INVITATION_FONTS:
            with self.subTest(font):
                self.assertEqual((bundle / generator.FONT_ASSETS / font).read_bytes(),
                                 (ROOT / generator.FONT_ASSETS / font).read_bytes())
        self.assertIn("사진 최적화 건너뜀 — Pillow가 없어 원본 사진을 그대로 넣었습니다.", output)
        self.assertIn("폰트 최적화 건너뜀 — fontTools와 brotli가 없어 전체 폰트를 그대로 넣었습니다.", output)

    def test_optimizer_failure_falls_back(self):
        with mock.patch.object(publish_assets, "can_resize", return_value=True), \
                mock.patch.object(publish_assets, "can_subset", return_value=False), \
                mock.patch.object(publish_assets, "write_thumbnails", side_effect=OSError("broken")):
            bundle, output = build_bundle(self.addCleanup)
        page = (bundle / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("srcset", page)
        self.assertEqual(output.count("사진 최적화 건너뜀 — 썸네일을 만들지 못해 원본 사진을 그대로 넣었습니다. (broken)"), 1)


if __name__ == "__main__":
    unittest.main()
