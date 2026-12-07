import json
import re
import unittest
from dataclasses import replace
from html import escape, unescape
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from support import ROOT, SAMPLE_GALLERY, SAMPLE_INPUT, SAMPLE_ROW_KINDS, generator, sample_assets, \
    sample_invitation, scratch_input
from image_info import image_size
from calendar_event import event_window_utc


def visible_text(html):
    return " ".join(unescape(re.sub(r"<[^>]+>", "", html)).split())


def address_parts(page):
    """The rendered address paragraph's inner HTML and its `.address-tail` text, or None without a tail."""
    address = re.search(r'<p class="venue-address">(.*?)</p>', page, flags=re.S).group(1)
    tail = re.search(r'<span class="address-tail">(.*?)</span>', address)
    return address, unescape(tail.group(1)) if tail else None


class RenderedPage(unittest.TestCase):
    """Structure and markup, on a fictional invitation that never reads invitation.json."""

    @classmethod
    def setUpClass(cls):
        cls.invitation = sample_invitation()
        cls.assets = sample_assets(cls.invitation)
        cls.page = generator.render(cls.invitation, cls.assets)

    def render(self, invitation=None, **asset_changes):
        invitation = invitation or self.invitation
        return generator.render(invitation, replace(sample_assets(invitation), **asset_changes))

    def test_every_image_has_dimensions(self):
        tags = re.findall(r"<img\b[^>]*>", self.page)
        self.assertGreater(len(tags), len(SAMPLE_GALLERY))
        for tag in tags:
            if "gallery-full-photo" in tag:
                continue
            self.assertRegex(tag, r'\bwidth="\d+"')
            self.assertRegex(tag, r'\bheight="\d+"')

    def test_cover_uses_the_cover_dimensions(self):
        self.assertIn('src="./assets/example-cover.webp" alt="예시 표지 사진" width="796" height="1524" '
                      'fetchpriority="high"', self.page)

    def test_gallery_lists_every_photo_in_order(self):
        links = re.findall(r'<a class="gallery-photo[^"]*" href="([^"]+)"', self.page)
        self.assertEqual(links, ["./" + quote(path) for path, _, _ in SAMPLE_GALLERY])
        self.assertIn('href="./assets/gallery/example%2001.webp"', self.page)

    def test_gallery_photos_have_their_description_or_a_numbered_one(self):
        alts = re.findall(r'<a class="gallery-photo"[^>]*>\s*<img\b[^>]*\balt="([^"]*)"', self.page)
        self.assertEqual(alts, [alt or f"웨딩 사진 {number}" for number, (_, _, alt) in enumerate(SAMPLE_GALLERY, 1)])

    def test_gallery_rows_hold_every_photo_once(self):
        rows = re.findall(r'<div class="gallery-row gallery-row--(\w+)"[^>]*>(.*?)</div>', self.page, flags=re.S)
        self.assertEqual([kind for kind, _ in rows], SAMPLE_ROW_KINDS)
        counts = [row.count('class="gallery-photo"') for _, row in rows]
        self.assertEqual(sum(counts), len(SAMPLE_GALLERY))
        for kind, count in zip((kind for kind, _ in rows), counts):
            self.assertEqual(count, {"3": 3, "2": 2, "wide": 1, "single": 1}[kind])

    def test_viewer_photo_downloads_nothing_at_page_load(self):
        tag = re.search(r'<img class="gallery-full-photo"[^>]*>', self.page).group(0)
        self.assertTrue(re.search(r'\bsrc="([^"]*)"', tag).group(1).startswith("data:"))

    def test_gallery_omitted_without_photos(self):
        page = self.render(gallery=())
        self.assertNotIn('class="section gallery"', page)
        self.assertNotIn("gallery-dialog", page)

    def test_page_shows_every_text_value(self):
        text = visible_text(self.page.split("<body>")[1])
        for field in ("groom_name", "bride_name", "groom_father_name", "groom_mother_name", "bride_father_name",
                      "bride_mother_name", "venue_name", "venue_address", "venue_hall", "venue_floor",
                      "subway", "car", "bus", "parking", "shuttle"):
            with self.subTest(field):
                self.assertIn(" ".join(getattr(self.invitation, field).split()), text)
        self.assertIn('property="og:title" content="예시 신랑 · 예시 신부 결혼합니다"', self.page)
        self.assertIn('property="og:description" content="예시 설명 문구"', self.page)

    def test_draft_marks_the_title_and_asks_not_to_be_indexed(self):
        page = self.render(replace(self.invitation, status="draft"))
        self.assertIn('property="og:title" content="예시 신랑 · 예시 신부 결혼합니다 초안"', page)
        self.assertIn('<meta name="robots" content="noindex">', page)
        self.assertIn('<p class="draft-note">청첩장 초안', page)
        self.assertNotIn('name="robots"', self.page)

    def test_empty_optional_texts_are_left_out(self):
        invitation = replace(self.invitation, subway="", bus="  ", parking="", shuttle="", shuttle_photo=None,
                             groom_father_name="", groom_mother_name="", bride_father_name="", bride_mother_name="",
                             venue_hall="", venue_floor="")
        page = self.render(invitation)
        summaries = re.findall(r'<details class="transport-details"[^>]*>\s*<summary>.*?<span>(.*?)</span>', page, flags=re.S)
        self.assertEqual(summaries, ["자차 이용 시"])
        self.assertNotIn('<div class="family">', page)
        self.assertIn('<p class="event-venue" data-reveal>예시 웨딩홀</p>', page)

    def test_venue_address_reads_the_same_and_keeps_its_last_two_words_together(self):
        address, tail = address_parts(self.page)
        self.assertEqual(unescape(re.sub(r"<[^>]+>", "", address)), self.invitation.venue_address)
        self.assertEqual(tail.split(), self.invitation.venue_address.split()[-2:])

    def test_short_addresses_are_not_split(self):
        for value in ("예시로 12", "예시주소"):
            with self.subTest(value):
                address, tail = address_parts(self.render(replace(self.invitation, venue_address=value)))
                self.assertIsNone(tail)
                self.assertEqual(unescape(address), value)

    def test_page_shows_accounts_and_map_links(self):
        for account in (self.invitation.groom_account, self.invitation.bride_account):
            for part in (account.bank, account.number, account.holder):
                self.assertIn(escape(part), self.page)
        directions = self.invitation.directions
        self.assertIn(escape(directions.naver_place_url), self.page)
        self.assertIn(escape(directions.tmap_place_url), self.page)
        self.assertIn(f'data-latitude="{directions.latitude}" data-longitude="{directions.longitude}"', self.page)

    def test_a_missing_account_leaves_only_the_other_side(self):
        page = self.render(replace(self.invitation, bride_account=None))
        self.assertIn('aria-label="신랑 측 계좌번호 복사"', page)
        self.assertNotIn("신부 측", page)
        self.assertIn("계좌번호를 안내드립니다.", page)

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
        self.assertIn('<meta property="og:image" content="https://usan96.github.io/wedding/assets/example-share.jpg">',
                      self.page)
        self.assertIn('<meta property="og:image:width" content="800">', self.page)
        self.assertIn('<meta property="og:image:height" content="420">', self.page)
        self.assertIn('<meta name="twitter:card" content="summary_large_image">', self.page)

    def test_share_image_falls_back_to_the_cover(self):
        page = self.render(replace(self.invitation, share_photo=None))
        self.assertIn('<meta property="og:image" content="https://usan96.github.io/wedding/assets/example-cover.webp">',
                      page)
        self.assertIn('<meta property="og:image:width" content="796">', page)
        self.assertIn('<meta property="og:image:height" content="1524">', page)

    def test_share_photo_must_be_jpeg_or_png(self):
        with scratch_input(dict(SAMPLE_INPUT, share_photo="assets/cover.webp")), \
                self.assertRaises(generator.InputError) as raised:
            generator.load_invitation()
        self.assertTrue(str(raised.exception).startswith("share_photo — "))
        self.assertIn("JPG 또는 PNG", str(raised.exception))
        for photo in ("assets/share.jpg", "assets/venue-map.png"):
            with self.subTest(photo), scratch_input(dict(SAMPLE_INPUT, share_photo=photo)) as root:
                self.assertEqual(generator.load_invitation().share_photo, root / photo)

    def test_page_links_the_favicon(self):
        self.assertIn('<link rel="icon" href="./assets/favicon.svg" type="image/svg+xml">', self.page)

    def test_cover_shows_no_names_or_venue(self):
        cover = self.page.split('<header class="cover">')[1].split("</header>")[0]
        visible = re.sub(r'<span class="visually-hidden">.*?</span>', "", cover, flags=re.S)
        for value in (self.invitation.groom_name, self.invitation.bride_name, self.invitation.venue_name):
            self.assertNotIn(escape(value), visible)
        self.assertIn('<span class="visually-hidden">예시 신랑 · 예시 신부 </span>', cover)

    def test_every_section_opens_with_an_ink_line_and_label(self):
        self.assertEqual(self.page.count('class="ink-line"'), self.page.count('class="section-label"'))
        labels = re.findall(r'<h2 id="[^"]+" class="section-label"[^>]*>([^<]+)</h2>', self.page)
        self.assertEqual(labels, ["Invitation", "Gallery", "Date", "Location", "마음 전하실 곳"])

    def test_closing_repeats_the_lettering_and_date(self):
        closing = self.page.split('<footer class="closing">')[1]
        self.assertIn('class="closing-mark"', closing)
        self.assertIn("2027. 03. 13", closing)
        self.assertIn("청첩장 공유하기", closing)

    def test_family_lines_read_the_same(self):
        family = self.page.split('<div class="family">')[1].split("</div>")[0]
        text = " ".join(re.sub(r"<[^>]+>", " ", family).split())
        self.assertIn("예시 아버지·예시 어머니의 장남 예시 신랑", text)
        self.assertIn("예시 장인·예시 장모의 장녀 예시 신부", text)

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

    def test_toast_is_the_last_element_of_the_body_and_always_rendered(self):
        # Outside the column: a container-query container would be the toast's containing block on older engines.
        main_end = self.page.index("</main>")
        tag = re.search(r'<p class="toast"[^>]*>', self.page)
        self.assertGreater(tag.start(), main_end)
        self.assertRegex(self.page[main_end:], r'^</main>\s*<p class="toast"[^>]*></p>\s*</body>')
        self.assertNotIn("hidden", tag.group(0))
        self.assertIn('role="status"', tag.group(0))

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
        self.assertEqual(len(tags), len(SAMPLE_GALLERY))
        for tag in tags:
            self.assertIn('fetchpriority="low"', tag)
            self.assertIn('loading="lazy"', tag)

    def test_map_preview_loads_lazily(self):
        tag = re.search(r'<img class="venue-map-image"[^>]*>', self.page).group(0)
        self.assertIn('loading="lazy"', tag)
        self.assertIn('decoding="async"', tag)


class LiveInvitation(unittest.TestCase):
    """The page made from the repository's invitation.json shows every value in it.

    Passes for any valid input: draft or confirmed, optional keys missing or empty, any address length.
    """

    @classmethod
    def setUpClass(cls):
        cls.values = json.loads((ROOT / "invitation.json").read_text(encoding="utf-8"))
        cls.invitation = generator.load_invitation()
        cls.assets = generator.preview_assets(cls.invitation)
        cls.page = generator.render(cls.invitation, cls.assets)

    def test_page_shows_every_text_value(self):
        text = visible_text(self.page.split("<body>")[1])
        for field in ("groom_name", "bride_name", "groom_father_name", "groom_mother_name", "bride_father_name",
                      "bride_mother_name", "venue_name", "venue_address", "venue_hall", "venue_floor",
                      "subway", "car", "bus", "parking", "shuttle"):
            value = self.values.get(field, "").strip()
            if value:
                with self.subTest(field):
                    self.assertIn(" ".join(value.split()), text)
        draft = " 초안" if self.invitation.status == "draft" else ""
        for field, suffix in (("share_title", draft), ("share_description", "")):
            value = self.values.get(field, "").strip()
            if value:
                with self.subTest(field):
                    self.assertIn(f'property="og:{field[6:]}" content="{escape(value + suffix)}"', self.page)

    def test_venue_address_reads_the_same(self):
        address, tail = address_parts(self.page)
        value = self.values["venue_address"]
        self.assertEqual(unescape(re.sub(r"<[^>]+>", "", address)), value)
        if len(value.split()) >= 3:
            self.assertEqual(tail.split(), value.split()[-2:])
        else:
            self.assertIsNone(tail)

    def test_page_shows_accounts_and_map_links(self):
        for side in ("groom_account", "bride_account"):
            account = self.values.get(side) or {}
            for part in ("bank", "number", "holder"):
                if account.get(part, "").strip():
                    with self.subTest(f"{side}.{part}"):
                        self.assertIn(escape(account[part].strip()), self.page)
        directions = self.values.get("directions")
        if directions is None:
            self.assertIn(f'href="{escape(self.values["directions_url"])}"', self.page)
            return
        for field in ("naver_place_url", "tmap_place_url"):
            if directions.get(field, "").strip():
                with self.subTest(field):
                    self.assertIn(escape(directions[field]), self.page)
        self.assertIn(f'data-latitude="{float(directions["latitude"])}" '
                      f'data-longitude="{float(directions["longitude"])}"', self.page)

    def test_family_lines_read_the_same(self):
        for father, mother, relation, name in (
            ("groom_father_name", "groom_mother_name", "장남", "groom_name"),
            ("bride_father_name", "bride_mother_name", "장녀", "bride_name"),
        ):
            parents = "·".join(v.strip() for v in (self.values.get(father, ""), self.values.get(mother, "")) if v.strip())
            if parents:
                with self.subTest(relation):
                    family = self.page.split('<div class="family">')[1].split("</div>")[0]
                    text = " ".join(re.sub(r"<[^>]+>", " ", family).split())
                    self.assertIn(f"{parents}의 {relation} {self.values[name]}", text)

    def test_gallery_lists_every_photo_in_order(self):
        links = re.findall(r'<a class="gallery-photo[^"]*" href="([^"]+)"', self.page)
        self.assertEqual(links, ["./" + quote(photo.path.relative_to(ROOT).as_posix())
                                 for photo in self.invitation.gallery_photos])
        if "gallery_order" in self.values:
            self.assertEqual(links, ["./" + quote(path) for path in self.values["gallery_order"]])

    def test_cover_dimensions_match_the_file(self):
        width, height = image_size(self.invitation.cover_photo)
        self.assertIn(f'width="{width}" height="{height}" fetchpriority="high"', self.page)

    def test_share_image_matches_its_file(self):
        photo = self.invitation.share_photo or self.invitation.cover_photo
        width, height = image_size(photo)
        url = quote(photo.relative_to(ROOT).as_posix())
        self.assertRegex(self.page, rf'<meta property="og:image" content="[^"]*/{re.escape(url)}">')
        self.assertIn(f'<meta property="og:image:width" content="{width}">', self.page)
        self.assertIn(f'<meta property="og:image:height" content="{height}">', self.page)


if __name__ == "__main__":
    unittest.main()
