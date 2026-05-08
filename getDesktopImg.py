#!/usr/bin/env python3
# This script downloads a random xkcd comic, renders the title and alt-text,
# saves the composite image locally, converts it to BMP, and sets it as the
# Windows desktop background.
# by Kris Templin
# Updated for Python 3 compatibility, improved error handling, and deprecated method fixes

import urllib.request
import urllib.error
# pip install Pillow
from PIL import Image, ImageFont, ImageDraw
# pip install lxml
from lxml import etree, html
import os, sys
import textwrap
import ctypes

url = 'https://c.xkcd.com/random/comic/'
imgPath = os.path.abspath(os.path.dirname(sys.argv[0])) + '\\'
comic_page = None

# get the comic and save it as png
def getImage(imgPath):
    global comic_page
    try:
        if comic_page is None:
            comic_page = html.fromstring(urllib.request.urlopen(url).read())
        img = comic_page.xpath('//div[@id="comic"]/img/@src')
        if not img:
            raise ValueError("Comic image not found on page.")
        img = img[0]
        if not img.startswith('http'):
            img = 'https:' + img  # Handle URLs that are returned without a scheme
        urllib.request.urlretrieve(img, imgPath + 'todaysXkcd.png')
    except (urllib.error.URLError, ValueError) as e:
        print(f"Error fetching image: {e}")
        sys.exit(1)

def getMouseOverText():
    global comic_page
    try:
        if comic_page is None:
            comic_page = html.fromstring(urllib.request.urlopen(url).read())
        mText = comic_page.xpath('//div[@id="comic"]/img/@title')
        if not mText:
            return "No mouseover text available."
        return mText[0]
    except urllib.error.URLError as e:
        print(f"Error fetching mouseover text: {e}")
        return "Error loading text."

def getHeader():
    global comic_page
    try:
        if comic_page is None:
            comic_page = html.fromstring(urllib.request.urlopen(url).read())
        header = comic_page.xpath('//div[@id="ctitle"]/text()')
        if not header:
            return "XKCD Comic"
        return header[0]
    except urllib.error.URLError as e:
        print(f"Error fetching header: {e}")
        return "XKCD Comic"

def headerToImage(text, imgPath, fileName):
    fontPath = imgPath + "std.ttf"
    if not os.path.exists(fontPath):
        fontPath = "arial.ttf"  # Windows system font fallback
    try:
        font = ImageFont.truetype(fontPath, 25)
    except OSError:
        font = ImageFont.load_default()
    bbox = font.getbbox("S")
    textW = bbox[2] - bbox[0]
    textH = bbox[3] - bbox[1]
    xkcd = Image.open(imgPath + fileName)	
    xwidth, xheight = xkcd.size
    img = Image.new("RGBA", (xwidth, 768), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    margin = offset = 3
    for line in textwrap.wrap(text, width=int(xwidth / textW) - 1):
        draw.text((margin, offset), line, font=font, fill=(0, 0, 0))
        bbox = font.getbbox(line)
        offset += bbox[3] - bbox[1]
    img = img.crop((0, 0, xwidth, offset + textH))
    return img

def textToImage(imgPath, fileName):
    text = getMouseOverText()
    fontPath = imgPath + "FreeMono.ttf"
    if not os.path.exists(fontPath):
        fontPath = "cour.ttf"  # Windows system font fallback
    try:
        font = ImageFont.truetype(fontPath, 14)
    except OSError:
        font = ImageFont.load_default()
    bbox = font.getbbox("S")
    textW = bbox[2] - bbox[0]
    textH = bbox[3] - bbox[1]
    xkcd = Image.open(imgPath + fileName)	
    xwidth, xheight = xkcd.size
    img = Image.new("RGBA", (xwidth, 588), (190, 190, 190))
    draw = ImageDraw.Draw(img)
    margin = offset = 5
    for line in textwrap.wrap(text, width=int(xwidth / textW) - 6):
        draw.text((margin, offset), line, font=font, fill=(0, 0, 0))
        bbox = font.getbbox(line)
        offset += bbox[3] - bbox[1]
    img = img.crop((0, 0, xwidth, offset + textH))
    return img

def stitchImagesTogether(xkcdImgName, imgPath):
    sideMargin = 20
    headerImg = headerToImage(getHeader(), imgPath, xkcdImgName)
    textImg = textToImage(imgPath, xkcdImgName)
    xImg = Image.open(imgPath + xkcdImgName)
    xw, xh = xImg.size
    tw, th = textImg.size
    hw, hh = headerImg.size
    img = Image.new("RGBA", (xw + sideMargin * 2, xh + th + hh + 2 * sideMargin), (255, 255, 255))
    img.paste(headerImg, (sideMargin, sideMargin))
    img.paste(xImg, (sideMargin, hh))
    img.paste(textImg, (sideMargin, xh + hh + 8))
    img.save(imgPath + xkcdImgName)

def runAll():
    getImage(imgPath)
    stitchImagesTogether('todaysXkcd.png', imgPath)

def convertToBMP(imagePath):
    file_in = imagePath
    print(file_in)
    img = Image.open(file_in)
    file_out = imgPath + "todaysXkcd.bmp"  # Save the wallpaper as BMP for Windows desktop support
    channel_count = len(img.split())
    print(channel_count)  # number of image channels; 4 means RGBA
    if channel_count == 4:
        # BMP does not support RGBA mode in this context, so convert to RGB first
        r, g, b, a = img.split()
        img = Image.merge("RGB", (r, g, b))
        img.save(file_out)
    else:
        img.save(file_out)

print(imgPath)
runAll()
convertToBMP(imgPath + "todaysXkcd.png")
# set the comic as background
SPI_SETDESKWALLPAPER = 20 
totalPath = imgPath + "todaysXkcd.bmp"
ctypes.windll.user32.SystemParametersInfoA(SPI_SETDESKWALLPAPER, 0, totalPath.encode('utf-8'), 0)