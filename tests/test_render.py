import json
import re
import tempfile
import unittest
from dataclasses import replace
from html import escape, unescape
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, quote, urlsplit

from support import ROOT, generator
from image_info import image_size
from calendar_event import event_window_utc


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

    def test_gallery_rows_hold_every_photo_once(self):
        rows = re.findall(r'<div class="gallery-row gallery-row--(\w+)"[^>]*>(.*?)</div>', self.page, flags=re.S)
        counts = [row.count('class="gallery-photo"') for _, row in rows]
        self.assertEqual(sum(counts), len(self.values["gallery_order"]))
        for kind, count in zip((kind for kind, _ in rows), counts):
            self.assertEqual(count, {"3": 3, "2": 2, "wide": 1, "single": 1}[kind])

    def test_viewer_photo_downloads_nothing_at_page_load(self):
        tag = re.search(r'<img class="gallery-full-photo"[^>]*>', self.page).group(0)
        self.assertTrue(re.search(r'\bsrc="([^"]*)"', tag).group(1).startswith("data:"))

    def test_gallery_omitted_without_photos(self):
        page = generator.render(self.invitation, replace(self.assets, gallery=()))
        self.assertNotIn('class="section gallery"', page)

    @staticmethod
    def visible_text(html):
        return " ".join(unescape(re.sub(r"<[^>]+>", "", html)).split())

    def test_page_shows_every_text_value(self):
        fields = ("groom_name", "bride_name", "groom_father_name", "groom_mother_name", "bride_father_name",
                  "bride_mother_name", "venue_name", "venue_address", "venue_hall", "venue_floor",
                  "subway", "car", "bus", "parking", "shuttle")
        text = self.visible_text(self.page.split("<body>")[1])
        for field in fields:
            value = self.values.get(field, "").strip()
            if value:
                with self.subTest(field):
                    self.assertIn(" ".join(value.split()), text)
        for field in ("share_title", "share_description"):
            value = self.values.get(field, "").strip()
            if value:
                with self.subTest(field):
                    self.assertIn(f'property="og:{field[6:]}" content="{escape(value)}"', self.page)

    def test_venue_address_reads_the_same_and_keeps_its_last_two_words_together(self):
        address = re.search(r'<p class="venue-address">(.*?)</p>', self.page, flags=re.S).group(1)
        self.assertEqual(unescape(re.sub(r"<[^>]+>", "", address)), self.values["venue_address"])
        tail = re.search(r'<span class="address-tail">(.*?)</span>', address).group(1)
        self.assertEqual(unescape(tail).split(), self.values["venue_address"].split()[-2:])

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

    def test_share_image_is_the_dedicated_photo(self):
        width, height = image_size(ROOT / self.values["share_photo"])
        self.assertRegex(self.page, r'<meta property="og:image" content="[^"]*/assets/share\.jpg">')
        self.assertIn(f'<meta property="og:image:width" content="{width}">', self.page)
        self.assertIn(f'<meta property="og:image:height" content="{height}">', self.page)
        self.assertIn('<meta name="twitter:card" content="summary_large_image">', self.page)

    def test_share_image_falls_back_to_the_cover(self):
        page = generator.render(replace(self.invitation, share_photo=None), replace(self.assets, share_image=None))
        self.assertRegex(page, r'<meta property="og:image" content="[^"]*/assets/cover\.webp">')

    def test_share_photo_must_be_jpeg_or_png(self):
        values = dict(self.values, share_photo=self.values["cover_photo"])
        with tempfile.TemporaryDirectory() as folder:
            input_file = Path(folder) / "invitation.json"
            input_file.write_text(json.dumps(values, ensure_ascii=False), encoding="utf-8")
            with mock.patch.object(generator, "INPUT_FILE", input_file), \
                    self.assertRaises(generator.InputError) as raised:
                generator.load_invitation()
        self.assertTrue(str(raised.exception).startswith("share_photo — "))
        self.assertIn("JPG 또는 PNG", str(raised.exception))

    def test_page_links_the_favicon(self):
        self.assertIn('<link rel="icon" href="./assets/favicon.svg" type="image/svg+xml">', self.page)

    def test_cover_shows_no_names_or_venue(self):
        cover = self.page.split('<header class="cover">')[1].split("</header>")[0]
        visible = re.sub(r'<span class="visually-hidden">.*?</span>', "", cover, flags=re.S)
        for field in ("groom_name", "bride_name", "venue_name"):
            self.assertNotIn(escape(self.values[field]), visible)

    def test_every_section_opens_with_an_ink_line_and_label(self):
        self.assertEqual(self.page.count('class="ink-line"'), self.page.count('class="section-label"'))
        labels = re.findall(r'<h2 id="[^"]+" class="section-label"[^>]*>([^<]+)</h2>', self.page)
        self.assertEqual(labels, ["Invitation", "Gallery", "Date", "Location", "마음 전하실 곳"])

    def test_closing_repeats_the_lettering_and_date(self):
        closing = self.page.split('<footer class="closing">')[1]
        self.assertIn('class="closing-mark"', closing)
        self.assertIn(f"{self.invitation.date:%Y. %m. %d}", closing)
        self.assertIn("청첩장 공유하기", closing)

    def test_family_lines_read_the_same(self):
        family = self.page.split('<div class="family">')[1].split("</div>")[0]
        text = " ".join(re.sub(r"<[^>]+>", " ", family).split())
        self.assertIn(f'{self.values["groom_father_name"]}·{self.values["groom_mother_name"]}의 장남 {self.values["groom_name"]}', text)

    def test_transport_summaries_have_an_icon_and_label(self):
        summaries = re.findall(r'<details class="transport-details"[^>]*>\s*<summary>(.*?)</summary>', self.page, flags=re.S)
        self.assertEqual([re.sub(r"<svg.*?</svg>", "", s, flags=re.S) for s in summaries],
                         [f"<span>{label}</span>" for label in ("지하철 이용 시", "자차 이용 시", "버스 이용 시", "셔틀버스", "주차 안내")])
        for summary in summaries:
            self.assertIn("<svg", summary)

    def test_account_copy_buttons_keep_their_labels(self):
        self.assertIn('aria-label="신랑 측 계좌번호 복사"', self.page)
        self.assertIn('aria-label="신부 측 계좌번호 복사"', self.page)

    def test_page_has_one_toast(self):
        self.assertEqual(self.page.count('class="toast"'), 1)

    def test_page_offers_to_add_the_wedding_to_a_calendar(self):
        self.assertEqual(self.page.count('<details class="calendar-add"'), 1)
        self.assertIn('href="./wedding.ics"', self.page)
        google = re.search(r'<a href="(https://calendar\.google\.com/[^"]+)"', self.page).group(1)
        start, end = event_window_utc(self.invitation.date, self.invitation.time)
        self.assertEqual(parse_qs(urlsplit(unescape(google)).query)["dates"],
                         [f"{start:%Y%m%dT%H%M%SZ}/{end:%Y%m%dT%H%M%SZ}"])


    def test_head_preloads_the_cover_lettering(self):
        head = self.page.split("</head>")[0]
        self.assertRegex(head, r'<link rel="preload" as="image" href="\./assets/cover-title[^"]*\.webp" fetchpriority="high">')

    def test_gallery_thumbnails_yield_to_the_first_view(self):
        tags = re.findall(r'<a class="gallery-photo"[^>]*>\s*(<img\b[^>]*>)', self.page)
        self.assertEqual(len(tags), len(self.values["gallery_order"]))
        for tag in tags:
            self.assertIn('fetchpriority="low"', tag)
            self.assertIn('loading="lazy"', tag)

    def test_map_preview_loads_lazily(self):
        tag = re.search(r'<img class="venue-map-image"[^>]*>', self.page).group(0)
        self.assertIn('loading="lazy"', tag)
        self.assertIn('decoding="async"', tag)

if __name__ == "__main__":
    unittest.main()
