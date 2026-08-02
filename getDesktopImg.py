#!/usr/bin/env python3
"""Create a Windows desktop mosaic from random PhoneTool award icons."""

from __future__ import annotations

import argparse
import ctypes
import io
import math
import random
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence
from urllib.parse import urlparse

from PIL import Image, ImageOps

AWARDS_URL = "https://phonetool.amazon.com/awards"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "phonetool-awards-mosaic.png"
DEFAULT_PROFILE = Path.home() / ".phonetool-awards-mosaic" / "edge-profile"
IMAGE_SELECTOR = ".award-preview-img img"
LAST_PAGE_PATTERN = re.compile(r"[?&]page=(\d+)")


@dataclass(frozen=True)
class AwardIcon:
    name: str
    source_url: str
    image_bytes: bytes


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build and optionally set a desktop mosaic from random PhoneTool awards."
    )
    parser.add_argument("--count", type=positive_int, default=96, help="number of award icons")
    parser.add_argument("--width", type=positive_int, default=None, help="wallpaper width in pixels")
    parser.add_argument("--height", type=positive_int, default=None, help="wallpaper height in pixels")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="PNG output path")
    parser.add_argument(
        "--profile-dir",
        type=Path,
        default=DEFAULT_PROFILE,
        help="persistent Edge profile used for PhoneTool authentication",
    )
    parser.add_argument("--seed", type=int, help="random seed for reproducible selection")
    parser.add_argument(
        "--no-set-wallpaper",
        action="store_true",
        help="create the images without changing the desktop",
    )
    parser.add_argument(
        "--show-browser",
        action="store_true",
        help="keep Edge visible after authentication (useful for troubleshooting)",
    )
    return parser.parse_args(argv)


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return parsed


def create_driver(profile_dir: Path, headless: bool):
    try:
        from selenium import webdriver
        from selenium.webdriver.edge.options import Options
    except ImportError as error:
        raise RuntimeError(
            "Selenium is required. Install dependencies with: "
            "python -m pip install -r requirements.txt"
        ) from error

    profile_dir.mkdir(parents=True, exist_ok=True)
    options = Options()
    options.add_argument(f"--user-data-dir={profile_dir.resolve()}")
    options.add_argument("--window-size=1280,900")
    options.add_argument("--disable-notifications")
    if headless:
        options.add_argument("--headless=new")
    return webdriver.Edge(options=options)


def ensure_authenticated(driver, allow_interactive_login: bool) -> None:
    driver.get(AWARDS_URL)
    if is_awards_page(driver):
        return

    if not allow_interactive_login:
        raise RuntimeError(
            "The saved PhoneTool session has expired. Run with --show-browser "
            "to complete Midway sign-in."
        )

    print("Complete the PhoneTool/Midway sign-in in Edge. Waiting up to 5 minutes...")
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        if is_awards_page(driver):
            return
        time.sleep(1)
    raise RuntimeError("Timed out waiting for PhoneTool authentication.")


def is_awards_page(driver) -> bool:
    return urlparse(driver.current_url).hostname == "phonetool.amazon.com" and bool(
        driver.find_elements("css selector", IMAGE_SELECTOR)
    )


def get_last_page(driver) -> int:
    page_numbers = []
    for link in driver.find_elements("css selector", 'a[href*="page="]'):
        match = LAST_PAGE_PATTERN.search(link.get_attribute("href") or "")
        if match:
            page_numbers.append(int(match.group(1)))
    if not page_numbers:
        raise RuntimeError("Could not determine the PhoneTool awards page count.")
    return max(page_numbers)


def choose_pages(last_page: int, count: int, rng: random.Random) -> list[int]:
    pages_needed = max(1, math.ceil(count / 24) + 2)
    sample_size = min(last_page, pages_needed)
    return rng.sample(range(1, last_page + 1), sample_size)


def collect_icons(driver, count: int, rng: random.Random) -> list[AwardIcon]:
    last_page = get_last_page(driver)
    icons: list[AwardIcon] = []
    seen_urls: set[str] = set()

    for page in choose_pages(last_page, count, rng):
        driver.get(f"{AWARDS_URL}?page={page}")
        elements = driver.find_elements("css selector", IMAGE_SELECTOR)
        rng.shuffle(elements)
        for element in elements:
            source_url = element.get_attribute("src")
            if not source_url or source_url in seen_urls:
                continue
            image_bytes = element.screenshot_as_png
            if not image_bytes:
                continue
            icons.append(
                AwardIcon(
                    name=(element.get_attribute("alt") or "PhoneTool award").strip(),
                    source_url=source_url,
                    image_bytes=image_bytes,
                )
            )
            seen_urls.add(source_url)
            print(f"Downloaded {len(icons)}/{count}: {icons[-1].name}")
            if len(icons) == count:
                return icons

    if len(icons) < count:
        raise RuntimeError(f"Only found {len(icons)} usable award icons; requested {count}.")
    return icons



def get_desktop_size() -> tuple[int, int]:
    if sys.platform != "win32":
        return 1920, 1080
    user32 = ctypes.windll.user32
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def calculate_grid(
    count: int, width: int, height: int, tile_aspect_ratio: float = 4.0
) -> tuple[int, int]:
    columns = max(
        1, math.ceil(math.sqrt(count * width / (height * tile_aspect_ratio)))
    )
    rows = math.ceil(count / columns)
    return columns, rows


def build_mosaic(
    icons: Sequence[AwardIcon], width: int, height: int, background=(20, 24, 32)
) -> Image.Image:
    if not icons:
        raise ValueError("At least one award icon is required.")

    columns, rows = calculate_grid(len(icons), width, height)
    tile_width = math.ceil(width / columns)
    tile_height = math.ceil(height / rows)
    canvas = Image.new("RGB", (width, height), background)

    for index, award in enumerate(icons):
        x = (index % columns) * tile_width
        y = (index // columns) * tile_height
        cell_width = min(tile_width, width - x)
        cell_height = min(tile_height, height - y)
        padding = max(4, min(cell_width, cell_height) // 12)
        with Image.open(io.BytesIO(award.image_bytes)) as source:
            tile = ImageOps.contain(
                source.convert("RGB"),
                (max(1, cell_width - 2 * padding), max(1, cell_height - 2 * padding)),
                method=Image.Resampling.LANCZOS,
            )
        tile_x = x + (cell_width - tile.width) // 2
        tile_y = y + (cell_height - tile.height) // 2
        canvas.paste(tile, (tile_x, tile_y))
    return canvas


def save_wallpaper(image: Image.Image, output_path: Path) -> tuple[Path, Path]:
    output_path = output_path.expanduser().resolve()
    if output_path.suffix.lower() != ".png":
        output_path = output_path.with_suffix(".png")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    bmp_path = output_path.with_suffix(".bmp")
    image.save(output_path)
    image.save(bmp_path, format="BMP")
    return output_path, bmp_path


def set_wallpaper(path: Path) -> None:
    if sys.platform != "win32":
        raise RuntimeError("Setting the wallpaper is supported only on Windows.")
    success = ctypes.windll.user32.SystemParametersInfoW(20, 0, str(path), 3)
    if not success:
        raise ctypes.WinError()


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    rng = random.Random(args.seed)
    width, height = get_desktop_size()
    width = args.width or width
    height = args.height or height

    driver = create_driver(args.profile_dir, headless=not args.show_browser)
    try:
        try:
            ensure_authenticated(driver, allow_interactive_login=args.show_browser)
        except RuntimeError:
            if args.show_browser:
                raise
            driver.quit()
            print("Opening Edge for first-time PhoneTool authentication...")
            driver = create_driver(args.profile_dir, headless=False)
            ensure_authenticated(driver, allow_interactive_login=True)
        icons = collect_icons(driver, args.count, rng)
    finally:
        driver.quit()

    image = build_mosaic(icons, width, height)
    png_path, bmp_path = save_wallpaper(image, args.output)
    if not args.no_set_wallpaper:
        set_wallpaper(bmp_path)
        print(f"Desktop wallpaper set to {bmp_path}")
    print(f"Created {png_path} and {bmp_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        raise SystemExit(1)
