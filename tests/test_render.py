import json
import re
import unittest
from html import escape
from pathlib import Path
from urllib.parse import quote

from support import ROOT, generator
from image_info import image_size


class RenderedPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values = json.loads((ROOT / "invitation.json").read_text(encoding="utf-8"))
        cls.invitation = generator.load_invitation()
        cls.assets = generator.preview_assets(cls.invitation)
        cls.page = generator.render(cls.invitation, cls.assets)

    def test_every_image_has_dimensions(self):
        for tag in re.findall(r"<img\b[^>]*>", self.page):
            if "gallery-full-photo" in tag:
                continue
            self.assertRegex(tag, r'\bwidth="\d+"')
            self.assertRegex(tag, r'\bheight="\d+"')

    def test_cover_dimensions_match_the_file(self):
        width, height = image_size(ROOT / self.values["cover_photo"])
        self.assertIn(f'width="{width}" height="{height}" fetchpriority="high"', self.page)

    def test_gallery_lists_every_photo_in_order(self):
        links = re.findall(r'<a class="gallery-photo[^"]*" href="([^"]+)"', self.page)
        self.assertEqual(links, ["./" + quote(path) for path in self.values["gallery_order"]])

    def test_page_shows_every_text_value(self):
        fields = ("groom_name", "bride_name", "groom_father_name", "groom_mother_name", "bride_father_name",
                  "bride_mother_name", "venue_name", "venue_address", "venue_hall", "venue_floor",
                  "subway", "car", "bus", "parking", "shuttle", "share_title", "share_description")
        for field in fields:
            value = self.values.get(field, "").strip()
            if value:
                with self.subTest(field):
                    self.assertIn(escape(value), self.page)

    def test_page_shows_accounts_and_map_links(self):
        for side in ("groom_account", "bride_account"):
            for part in ("bank", "number", "holder"):
                self.assertIn(escape(self.values[side][part]), self.page)
        directions = self.values["directions"]
        self.assertIn(escape(directions["naver_place_url"]), self.page)
        self.assertIn(escape(directions["tmap_place_url"]), self.page)
        self.assertIn(f'data-latitude="{directions["latitude"]}" data-longitude="{directions["longitude"]}"', self.page)

    def test_thumbnails_become_srcset(self):
        image = generator.GalleryImage(
            generator.GalleryPhoto(Path("x.webp"), ""),
            generator.SizedImage(Path("assets/gallery/001.webp"), 1067, 1600),
            ((Path("assets/gallery/001-400.webp"), 400), (Path("assets/gallery/001-640.webp"), 640)),
            "#d8d2cc",
        )
        html = generator.render_gallery([image])
        self.assertIn('src="./assets/gallery/001-400.webp"', html)
        self.assertIn('srcset="./assets/gallery/001-400.webp 400w, ./assets/gallery/001-640.webp 640w, '
                      './assets/gallery/001.webp 1067w"', html)
        self.assertIn('style="background-color: #d8d2cc"', html)

    def test_head_does_not_load_leaflet(self):
        head = self.page.split("</head>")[0]
        self.assertNotIn("leaflet", head)

    def test_map_names_its_leaflet_files(self):
        self.assertIn('data-leaflet-css="./vendor/leaflet/leaflet.css"', self.page)
        self.assertIn('data-leaflet-js="./vendor/leaflet/leaflet.js"', self.page)


if __name__ == "__main__":
    unittest.main()
