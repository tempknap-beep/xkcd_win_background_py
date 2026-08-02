import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from getDesktopImg import (
    AwardIcon,
    build_mosaic,
    calculate_grid,
    choose_pages,
    save_wallpaper,
)


def image_bytes(color, size=(120, 30)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


class MosaicTests(unittest.TestCase):
    def test_calculate_grid_accounts_for_award_icon_aspect_ratio(self):
        self.assertEqual((2, 4), calculate_grid(8, 1920, 1080))
        self.assertEqual((2, 2), calculate_grid(4, 800, 450))

    def test_choose_pages_is_unique_and_in_range(self):
        import random

        pages = choose_pages(100, 48, random.Random(7))

        self.assertEqual(len(pages), len(set(pages)))
        self.assertTrue(all(1 <= page <= 100 for page in pages))

    def test_build_mosaic_fills_requested_dimensions(self):
        icons = [
            AwardIcon("red", "https://example/red", image_bytes("red")),
            AwardIcon("blue", "https://example/blue", image_bytes("blue")),
        ]

        mosaic = build_mosaic(icons, 400, 200)

        self.assertEqual((400, 200), mosaic.size)
        self.assertEqual("RGB", mosaic.mode)
        self.assertEqual((255, 0, 0), mosaic.getpixel((100, 50)))
        self.assertEqual((0, 0, 255), mosaic.getpixel((100, 150)))
        self.assertEqual((20, 24, 32), mosaic.getpixel((10, 10)))

    def test_save_wallpaper_writes_png_and_bmp(self):
        with TemporaryDirectory() as directory:
            png_path, bmp_path = save_wallpaper(
                Image.new("RGB", (10, 10), "black"), Path(directory) / "wallpaper.png"
            )

            self.assertTrue(png_path.is_file())
            self.assertTrue(bmp_path.is_file())
            with Image.open(bmp_path) as image:
                self.assertEqual("BMP", image.format)


if __name__ == "__main__":
    unittest.main()
