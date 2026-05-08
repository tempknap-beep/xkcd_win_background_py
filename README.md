Random XKCD Desktop
===================

A small Python script that downloads a random xkcd comic, adds the comic title and hover text, converts the result to BMP, and sets it as the Windows desktop background.

## Features

- fetches a random xkcd comic from `https://c.xkcd.com/random/comic/`
- renders the comic title and alt-text as image text
- converts the generated image to BMP for Windows wallpaper support
- updates the desktop background automatically on execution

## Requirements

- Python 3
- Pillow
- lxml

## Installation

1. Install Python 3 if it is not already installed.
2. Install dependencies:

```powershell
python -m pip install Pillow lxml
```

## Usage

Run the script from the Windows folder:

```powershell
python getDesktopImg.py
```

The script saves output files in the same folder as the script:

- `todaysXkcd.png`
- `todaysXkcd.bmp`

It then sets `todaysXkcd.bmp` as the current Windows desktop wallpaper.

## Notes

- The script uses a random xkcd comic endpoint, so each run should show a different strip.
- If a font file is not present in the script directory, the script falls back to standard Windows fonts.

## Author

Kris Templin

## Original source

Forked and updated from the original [xkcdDesktop script](https://github.com/simenandresen/xkcdDesktop) by simenandresen.
