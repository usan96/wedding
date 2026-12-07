"""Shared paths and example data for the unit tests; puts scripts/ on sys.path.

The example invitation is fictional and built directly from the generator's dataclasses, so structure
and markup tests never depend on the couple's invitation.json.
"""

import contextlib
import json
import shutil
import sys
import tempfile
from dataclasses import replace
from datetime import date, time
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"

if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import generate_invitation as generator  # noqa: E402

PORTRAIT, LANDSCAPE = (1067, 1600), (1600, 1067)
# Five portrait photos, a landscape one, then a single portrait: rows of 3 and 2, a wide row, a single row.
SAMPLE_GALLERY = (
    ("assets/gallery/example 01.webp", PORTRAIT, "예시 사진 하나"),
    ("assets/gallery/example-02.webp", PORTRAIT, ""),
    ("assets/gallery/example-03.webp", PORTRAIT, ""),
    ("assets/gallery/example-04.webp", PORTRAIT, ""),
    ("assets/gallery/example-05.webp", PORTRAIT, ""),
    ("assets/gallery/example-06.webp", LANDSCAPE, "예시 가로 사진"),
    ("assets/gallery/example-07.webp", PORTRAIT, ""),
)
SAMPLE_ROW_KINDS = ["3", "2", "wide", "single"]


def sample_invitation(**changes):
    """A complete, obviously fictional invitation; keyword arguments replace single fields."""
    invitation = generator.Invitation(
        status="confirmed",
        groom_name="예시 신랑",
        bride_name="예시 신부",
        venue_name="예시 웨딩홀",
        venue_address="예시시 예시구 예시로12번길 34",
        venue_hall="예시 홀",
        venue_floor="2층",
        cover_photo_alt="예시 표지 사진",
        date=date(2027, 3, 13),
        time=time(14, 30),
        directions_url="",
        cover_photo=Path("assets/example-cover.webp"),
        gallery_photos=tuple(generator.GalleryPhoto(Path(path), alt) for path, _, alt in SAMPLE_GALLERY),
        directions=generator.Directions(
            37.5, 127.0, Path("assets/example-map.png"),
            "https://map.naver.com/p/entry/place/0000000", "https://tmap.life/00000000", "",
        ),
        groom_father_name="예시 아버지",
        groom_mother_name="예시 어머니",
        bride_father_name="예시 장인",
        bride_mother_name="예시 장모",
        subway="예시 지하철 안내\n둘째 줄",
        car="예시 자차 안내",
        bus="예시 버스 안내",
        parking="예시 주차 안내",
        shuttle="예시 셔틀 안내",
        groom_account=generator.Account("예시은행", "000-0000-0000", "예시 신랑"),
        bride_account=generator.Account("예시은행", "000-0000-0001", "예시 신부"),
        shuttle_photo=Path("assets/example-shuttle.jpg"),
        share_title="예시 신랑 · 예시 신부 결혼합니다",
        share_description="예시 설명 문구",
        share_photo=Path("assets/example-share.jpg"),
    )
    return replace(invitation, **changes)


def sample_assets(invitation=None, **changes):
    """Page assets for `invitation` (the sample by default) with example sizes; no file is read."""
    invitation = invitation or sample_invitation()
    sizes = {path: size for path, size, _ in SAMPLE_GALLERY}
    gallery = tuple(
        generator.GalleryImage(photo, generator.SizedImage(photo.path, *sizes.get(photo.path.as_posix(), PORTRAIT)))
        for photo in invitation.gallery_photos
    )
    assets = generator.PageAssets(
        cover=generator.SizedImage(Path("assets/example-cover.webp"), 796, 1524),
        gallery=gallery,
        venue_map=generator.SizedImage(Path("assets/example-map.png"), 652, 470) if invitation.directions else None,
        shuttle_photo=(
            generator.SizedImage(Path("assets/example-shuttle.jpg"), 1600, 1200) if invitation.shuttle_photo else None
        ),
        share_image=generator.SizedImage(Path("assets/example-share.jpg"), 800, 420) if invitation.share_photo else None,
    )
    return replace(assets, **changes)


@contextlib.contextmanager
def scratch_input(values, photos=("assets/cover.webp", "assets/share.jpg", "assets/venue-map.png")):
    """Point the generator at a temporary repository holding `values` as invitation.json.

    The named photos are made from the test fixtures (JPEG, PNG or WebP by extension), so input
    validation can be exercised without the repository's own invitation or photos.
    """
    fixture = {".jpg": "portrait.jpg", ".jpeg": "portrait.jpg", ".png": "landscape.png", ".webp": "lossy.webp"}
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder).resolve()  # validate_photo compares resolved paths
        (root / "assets/gallery").mkdir(parents=True)
        for photo in photos:
            shutil.copyfile(FIXTURES / fixture[Path(photo).suffix.lower()], root / photo)
        input_file = root / "invitation.json"
        input_file.write_text(json.dumps(values, ensure_ascii=False), encoding="utf-8")
        with mock.patch.multiple(generator, ROOT=root, INPUT_FILE=input_file,
                                 ASSETS_DIR=root / "assets", GALLERY_DIR=root / "assets/gallery"):
            yield root


SAMPLE_INPUT = {
    "status": "draft",
    "groom_name": "예시 신랑",
    "bride_name": "예시 신부",
    "venue_name": "예시 웨딩홀",
    "venue_address": "예시 주소",
    "date": "2027-03-13",
    "time": "14:30",
    "directions_url": "https://example.com/map",
    "cover_photo": "assets/cover.webp",
}
