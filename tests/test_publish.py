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
DIRECTIONS = INVITATION.directions
# The same conditions write_publish_bundle checks before it builds anything.
PUBLISHABLE = INVITATION.status == "confirmed" and DIRECTIONS is not None and bool(
    DIRECTIONS.tmap_place_url or DIRECTIONS.tmap_route_url
)


def build_bundle(add_cleanup):
    """Build the publish bundle into a new temporary folder; return (bundle, standard output)."""
    temporary = tempfile.TemporaryDirectory()
    add_cleanup(temporary.cleanup)
    bundle = Path(temporary.name) / "site"
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        generator.write_publish_bundle(INVITATION, bundle)
    return bundle, output.getvalue()


def shuttle_copy(bundle):
    return bundle / "assets" / f"shuttle-stop{INVITATION.shuttle_photo.suffix.lower()}"


@unittest.skipUnless(PUBLISHABLE, "invitation.json is not ready to publish (draft, or no map or T map link)")
class PublishBundle(unittest.TestCase):
    """The bundle built from the repository's invitation.json; optional parts are checked only when present."""

    @classmethod
    def setUpClass(cls):
        cls.bundle, cls.output = build_bundle(cls.addClassCleanup)
        cls.page = (cls.bundle / "index.html").read_text(encoding="utf-8")

    def test_bundle_inlines_styles(self):
        self.assertIn("<style>", self.page)
        self.assertFalse((self.bundle / "styles.css").exists())
        self.assertNotRegex(self.page, r'<link rel="stylesheet" href="\./styles\.css">')

    def test_bundle_has_the_favicon(self):
        self.assertEqual((self.bundle / "assets/favicon.svg").read_bytes(),
                         (ROOT / "assets/favicon.svg").read_bytes())

    def test_bundle_has_the_share_photo_or_the_cover(self):
        if INVITATION.share_photo is None:
            suffix = INVITATION.cover_photo.suffix.lower()
            self.assertRegex(self.page, rf'<meta property="og:image" content="[^"]*/assets/cover{re.escape(suffix)}">')
            return
        suffix = INVITATION.share_photo.suffix.lower()
        self.assertEqual((self.bundle / f"assets/share{suffix}").read_bytes(), INVITATION.share_photo.read_bytes())
        self.assertRegex(self.page, rf'<meta property="og:image" content="[^"]*/assets/share{re.escape(suffix)}">')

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
        wide = [(number, photo) for number, photo in enumerate(INVITATION.gallery_photos, start=1)
                if image_size(photo.path)[0] > 320]
        if not wide:
            self.skipTest("invitation has no gallery photo wider than 320 pixels")
        number, _ = wide[0]
        thumbnail = self.bundle / f"assets/gallery/{number:03d}-320.webp"
        self.assertTrue(thumbnail.is_file())
        srcsets = re.findall(r'srcset="([^"]+)"', self.page)
        self.assertTrue(any(f"./assets/gallery/{number:03d}-320.webp 320w" in srcset for srcset in srcsets))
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

    @unittest.skipUnless(publish_assets.can_subset(), "fontTools not installed")
    def test_latin_fonts_are_trimmed_to_what_the_page_uses(self):
        for name in ("cormorant-garamond-500.woff2", "cormorant-garamond-500-italic.woff2"):
            with self.subTest(name):
                self.assertLess((self.bundle / "assets/fonts" / name).stat().st_size, 16_000)

    @unittest.skipUnless(publish_assets.can_resize(), "Pillow not installed")
    def test_shuttle_photo_is_resized(self):
        if INVITATION.shuttle_photo is None:
            self.skipTest("invitation has no shuttle_photo")
        photo = self.bundle / "assets/shuttle-stop.webp"
        width, height = image_size(photo)
        source_width = image_size(INVITATION.shuttle_photo)[0]
        self.assertEqual(width, min(source_width, publish_assets.SHUTTLE_PHOTO_WIDTH))
        if source_width > publish_assets.SHUTTLE_PHOTO_WIDTH:
            self.assertLess(photo.stat().st_size, 0.4 * INVITATION.shuttle_photo.stat().st_size)
        self.assertIn(f'src="./assets/shuttle-stop.webp" alt="셔틀 탑승 장소" width="{width}" height="{height}"', self.page)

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
        if INVITATION.shuttle_photo is not None:
            self.assertEqual(shuttle_copy(bundle).read_bytes(), INVITATION.shuttle_photo.read_bytes())
            self.assertFalse((bundle / "assets/shuttle-stop.webp").exists())
        photo_notices = output.count("사진 최적화 건너뜀 — Pillow가 없어 원본 사진을 그대로 넣었습니다.")
        self.assertEqual(photo_notices, 1 if INVITATION.gallery_photos or INVITATION.shuttle_photo else 0)
        self.assertEqual(output.count("폰트 최적화 건너뜀 — fontTools와 brotli가 없어 전체 폰트를 그대로 넣었습니다."), 1)

    def test_optimizer_failure_falls_back(self):
        with mock.patch.object(publish_assets, "can_resize", return_value=True), \
                mock.patch.object(publish_assets, "can_subset", return_value=False), \
                mock.patch.object(publish_assets, "write_thumbnails", side_effect=OSError("broken")), \
                mock.patch.object(publish_assets, "write_resized", side_effect=OSError("broken")):
            bundle, output = build_bundle(self.addCleanup)
        page = (bundle / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("srcset", page)
        if INVITATION.shuttle_photo is not None:
            self.assertEqual(shuttle_copy(bundle).read_bytes(), INVITATION.shuttle_photo.read_bytes())
            self.assertFalse((bundle / "assets/shuttle-stop.webp").exists())
        expected = 1 if INVITATION.gallery_photos or INVITATION.shuttle_photo else 0
        self.assertEqual(output.count("사진 최적화 건너뜀 — 썸네일을 만들지 못해 원본 사진을 그대로 넣었습니다. (broken)"),
                         expected)

    def test_font_failure_falls_back_to_the_whole_font(self):
        def half_written(source, destination, text):
            destination.write_bytes(b"partial subset")
            raise ValueError("broken font")

        with mock.patch.object(publish_assets, "can_resize", return_value=False), \
                mock.patch.object(publish_assets, "can_subset", return_value=True), \
                mock.patch.object(publish_assets, "subset_font", side_effect=half_written) as subset:
            bundle, output = build_bundle(self.addCleanup)
        woff2 = [font for font in generator.INVITATION_FONTS if font.endswith(".woff2")]
        self.assertEqual(subset.call_count, len(woff2))
        for font in generator.INVITATION_FONTS:
            with self.subTest(font):
                self.assertEqual((bundle / generator.FONT_ASSETS / font).read_bytes(),
                                 (ROOT / generator.FONT_ASSETS / font).read_bytes())
        self.assertEqual(output.count("폰트 최적화 건너뜀 — 서브셋을 만들지 못해 전체 폰트를 그대로 넣었습니다. (broken font)"), 1)
        self.assertNotIn("fontTools와 brotli가 없어", output)


if __name__ == "__main__":
    unittest.main()
