# PhoneTool Awards Mosaic

A Windows Python utility that selects random award icons from Amazon PhoneTool, combines them into a monitor-sized mosaic, and sets the result as the desktop wallpaper.

This repository is a fork of [`tempknap-beep/xkcd_win_background_py`](https://github.com/tempknap-beep/xkcd_win_background_py). It retains the original project's Pillow-based image generation and Windows wallpaper behavior, replacing the XKCD source with authenticated PhoneTool award icons.

## Features

- samples random pages from all PhoneTool awards instead of only the first page
- avoids duplicate award-image URLs in a mosaic
- uses a dedicated persistent Microsoft Edge profile for PhoneTool/Midway authentication
- sizes the mosaic to the primary monitor by default
- writes both PNG and BMP output
- can create output without changing the current wallpaper
- supports deterministic selection with `--seed`

## Requirements

- Windows 10 or 11
- Python 3.10 or newer
- Microsoft Edge
- access to [`https://phonetool.amazon.com/awards`](https://phonetool.amazon.com/awards)

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## First run and authentication

PhoneTool does not permit anonymous downloads. The script uses Selenium and a dedicated Edge profile at `%USERPROFILE%\.phonetool-awards-mosaic\edge-profile`; it does not store credentials in this repository.

Run the script normally:

```powershell
python getDesktopImg.py
```

If the saved session is missing or expired, Edge opens visibly. Complete the normal Midway sign-in. The script resumes after the awards page loads, and subsequent runs reuse that profile until the session expires.

To force a visible browser while troubleshooting:

```powershell
python getDesktopImg.py --show-browser
```

## Usage

Create a 96-icon mosaic and set it as the wallpaper:

```powershell
python getDesktopImg.py
```

Create an image without changing the wallpaper:

```powershell
python getDesktopImg.py --count 48 --no-set-wallpaper
```

Specify dimensions, output, and a repeatable random seed:

```powershell
python getDesktopImg.py --width 2560 --height 1440 --count 120 --seed 42 --output "$HOME\Pictures\awards.png"
```

Show every option:

```powershell
python getDesktopImg.py --help
```

Outputs default to the repository directory:

- `phonetool-awards-mosaic.png`
- `phonetool-awards-mosaic.bmp`

## Windows Task Scheduler

Authenticate once interactively before scheduling the script. Configure the task to run only when the user is logged on, because Edge and the desktop wallpaper API require the interactive user session. Use the virtual environment's `python.exe` as the program and the absolute path to `getDesktopImg.py` as the first argument.

## Testing

```powershell
python -m unittest discover -s tests -v
```

Tests create synthetic images and do not access PhoneTool or modify the wallpaper.
