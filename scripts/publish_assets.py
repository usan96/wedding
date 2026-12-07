"""Optional publish-time optimizers for photos and fonts.

Pillow, fontTools and brotli are imported inside the functions so the generator
keeps working with only the standard library; check can_resize() and
can_subset() before calling the optimizers.
"""

from __future__ import annotations

from pathlib import Path

THUMBNAIL_WIDTHS = (320, 480, 720, 960)
WEBP_QUALITY = 78
SHUTTLE_PHOTO_WIDTH = 1200
RESIZED_QUALITY = 80
EXTRA_LAYOUT_FEATURES = ("lnum", "tnum")  # lining and tabular numerals for dates and the countdown
ASCII_PRINTABLE = range(0x20, 0x7F)


def can_resize() -> bool:
    """Return True when Pillow is importable."""
    try:
        import PIL.Image  # noqa: F401
    except ImportError:
        return False
    return True


def can_subset() -> bool:
    """Return True when fontTools and brotli (needed for WOFF2) are importable."""
    try:
        import brotli  # noqa: F401
        import fontTools.subset  # noqa: F401
    except ImportError:
        return False
    return True


def write_thumbnails(source: Path, folder: Path, stem: str) -> list[tuple[Path, int]]:
    """Write <folder>/<stem>-<width>.webp for each width narrower than the upright source.

    An RGB(A) source's ICC colour profile is kept, so wide-gamut photos look the same as the full photo;
    other modes are converted to RGB, which their profile would no longer describe, so it is dropped.
    Returns (path, width) pairs in ascending width order.
    """
    from PIL import Image

    made = []
    with Image.open(source) as original:
        upright, profile = _upright(original)
        width, height = upright.size
        for target in sorted(THUMBNAIL_WIDTHS):
            if target >= width:
                continue
            resized = upright.resize((target, round(height * target / width)), Image.Resampling.LANCZOS)
            path = Path(folder) / f"{stem}-{target}.webp"
            resized.save(path, "WEBP", quality=WEBP_QUALITY, icc_profile=profile)
            made.append((path, target))
    return made


def write_resized(source: Path, destination: Path, max_width: int) -> tuple[int, int]:
    """Write an upright WebP no wider than max_width (never upscaled); return its (width, height).

    The ICC colour profile is kept for RGB(A) sources, as in write_thumbnails.
    """
    from PIL import Image

    with Image.open(source) as original:
        upright, profile = _upright(original)
        width, height = upright.size
        if width > max_width:
            upright = upright.resize((max_width, round(height * max_width / width)), Image.Resampling.LANCZOS)
        upright.save(destination, "WEBP", quality=RESIZED_QUALITY, icc_profile=profile)
        return upright.size


def _upright(original):
    """Return the image turned by its EXIF orientation as RGB(A), and the ICC profile worth keeping."""
    from PIL import ImageOps

    profile = original.info.get("icc_profile") if original.mode in {"RGB", "RGBA"} else None
    upright = ImageOps.exif_transpose(original)
    has_alpha = upright.mode in {"RGBA", "LA", "PA"} or (
        upright.mode == "P" and "transparency" in upright.info
    )
    return upright.convert("RGBA" if has_alpha else "RGB"), profile


def average_color(source: Path) -> str:
    """Return the average colour of the image as "#rrggbb"."""
    from PIL import Image

    with Image.open(source) as image:
        image.draft("RGB", (256, 256))
        pixel = image.convert("RGB").resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
    return "#{:02x}{:02x}{:02x}".format(*pixel)


def subset_font(source: Path, destination: Path, text: str) -> None:
    """Write a WOFF2 subset with the glyphs for `text` plus printable ASCII.

    Keeps fontTools' default layout features (including its script-specific ones, which Hangul needs)
    plus lining and tabular numerals.
    Characters the source font lacks are skipped. Raises ValueError when the
    written font misses a character the source font maps.
    """
    from fontTools import subset
    from fontTools.ttLib import TTFont

    wanted = {ord(ch) for ch in text} | set(ASCII_PRINTABLE)
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = [*options.layout_features, *EXTRA_LAYOUT_FEATURES]
    options.ignore_missing_unicodes = True
    font = subset.load_font(str(source), options)
    try:
        source_map = font.getBestCmap() or {}
        expected = wanted & source_map.keys()
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=wanted)
        subsetter.subset(font)
        subset.save_font(font, str(destination), options)
    finally:
        font.close()

    with TTFont(destination) as result:
        result_map = result.getBestCmap() or {}
    missing = sorted(expected - result_map.keys())
    if missing:
        listed = " ".join(f"U+{code:04X}" for code in missing[:10])
        raise ValueError(f"{Path(source).name}: subset is missing {len(missing)} characters ({listed})")
