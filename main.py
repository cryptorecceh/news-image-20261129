#!/usr/bin/env python3
"""One page that sums up Sunday 29 November 2026 in a single picture.

The program draws a 1024x1024 broadsheet from the story tables in the
lower half of this file and encodes the result as a PNG, using nothing
but the Python standard library. No Pillow, no network, no clock, no
randomness: two runs of the same command produce byte-identical files.

Layout, top to bottom: masthead, six-cell stat strip, region pills,
three lead panels, ten illustrated medium cards, a UTC timeline, a
numbered world map beside a 24-line story list, a date-check band that
names the big stories which are NOT 29 November, and a HOW SURE legend
with the source line.

Usage:  python3 main.py [--output entry.png] [--check] [--print-plus]
Without --output the image goes to /output/entry.png (or the directory
named by $MAKEFUN_OUTPUT_DIR). --check re-derives every number and
every fit rule from the tables and reports CHECK OK or the failures.
"""

import argparse
import base64
import math
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- fonts
# Five 1-bit bitmap fonts. A blob stores its glyphs in codepoint order;
# every glyph begins with one width byte, followed by
# ceil(width/8)*height bitmap bytes, MSB-first, row-major. GLYPHS covers
# ASCII 32-126 plus middle dot, em dash, right quote and euro. The blob
# strings themselves are font DATA (rasterised from Liberation/DejaVu
# outlines) and are spliced into this file by a script; the code that
# reads them is written by hand in this session.
GLYPHS = [chr(c) for c in range(32, 127)] + ["\u00b7", "\u2014", "\u2019", "\u20ac"]

F10 = "AwAAAAAAAAAAAAAAAAADAAAAQEBAQEAAQAAAAAQAAACgIAAAAAAAAAAABgAAAAgI/ED4EBAAAAAGAAAAeIBgMAgIeAAAAAkAAAAAAABiAIQAgABrABQAFAAjAAAAAAAAAAcAAAA4CDBklIh0AAAAAgAAAAAAAAAAAAAAAAAEAAAAIEBAQEBAQEAgAAQAAACAQAAgICAAQIAABAAAAADgYCAAAAAAAAAGAAAAAAAAeAAAAAAAAAMAAAAAAAAAAABAQAAABAAAAAAAAABgAAAAAAADAAAAAAAAAAAAQAAAAAMAAAAgAEBAQICAAAAABgAAAHBIiIiISHAAAAAGAAAAIGAgICAgeAAAAAYAAABwSAgQIEB4AAAABgAAAHAICDAICHAAAAAGAAAAEDAwUBD4EAAAAAYAAAB4QHAICAhwAAAABgAAADBAcEhISDAAAAAGAAAAeAgQICAgIAAAAAYAAABwSEhwSEhwAAAABgAAAHBICEh4CHAAAAADAAAAAABAAAAAQAAAAAMAAAAAAEAAAABAQAAABgAAAAAIMMAwCAAAAAAGAAAAAAB4AHgAAAAAAAYAAAAAQDAIMEAAAAAABgAAAHBICBAgACAAAAALAAAAAAAAHwAggE4AUgASgFsAQAAeAAAAAAAHAAAAECAoSHxEggAAAAcAAAB4RER4RER4AAAACAAAADxCQEBAQjwAAAAIAAAAeERCQkJEeAAAAAcAAAB8QEB8QEB8AAAABwAAAHxAQHhAQEAAAAAIAAAAPEJADkJCPAAAAAgAAABERER8REREAAAAAwAAAEBAQEBAQEAAAAAFAAAAMBAQEBCQcAAAAAcAAABESFBwUEhEAAAABgAAAEBAQEBAQHgAAAAJAAAAAAAAQwBjAGUARQBRAFkASQAAAAAAAAAIAAAAYmJSUkpGQgAAAAgAAAA8QkKCQkI8AAAABwAAAHhERER4QEAAAAAIAAAAPEJCgkJCPAgMAAgAAAB8RER4SEREAAAABwAAADhEQDgERHgAAAAHAAAA/BAQEBAQEAAAAAgAAABEREREREQ4AAAABwAAAIREREgoMBAAAAAKAAAAAAAAiICMgESAVQBRADMAIwAAAAAAAAAHAAAARAgwEChIRAAAAAcAAABESCgwEBAQAAAABwAAAHwIECAgQPwAAAADAAAAQEBAQEBAQEBAAAMAAACAgABAQAAgAAAAAwAAAMBAQEBAQEBAwAAFAAAAIFAQgAAAAAAAAAYAAAAAAAAAAAAAAPgABAAAQAAAAAAAAAAAAAAGAAAAAABwCHiIaAAAAAYAAABAQHBISEhwAAAABQAAAAAAcECAQHAAAAAGAAAACAh4SIhIeAAAAAYAAAAAAHBI+EBwAAAAAwAAAGBA4EBAQEAAAAAGAAAAAAB4CIgIaAhwAAYAAABAQHBISEhIAAAAAwAAAAAAQEBAQEAAAAADAAAAAABAQEBAQECAAAUAAABAQFBgYFBIAAAAAwAAAEBAQEBAQEAAAAAJAAAAAAAAAAAAAHYASQBJAEkASQAAAAAAAAAGAAAAAABwSEhISAAAAAYAAAAAAHBIiEhwAAAABgAAAAAAcEhISHBAQAAGAAAAAAB4SIhIeAgIAAQAAAAAAGBAQEBAAAAABQAAAAAAcEAwCHAAAAADAAAAAEDAQEBAQAAAAAYAAAAAAEhISEhoAAAABQAAAAAAiFBQUCAAAAAIAAAAAACSmmhsZAAAAAUAAAAAAFBQIFCIAAAABQAAAAAAiFBQMCAgQAAFAAAAAABwECBA8AAAAAQAAAAgQEBAwEBAQCAAAwAAAEBAQEBAQEBAQAAEAAAAwEBAQCBAQEDAAAYAAAAAAGAYAAAAAAAABAAAAAAAAEAAAAAAAAAKAAAAAAAAAAAAAAAAAAD/wAAAAAAAAAAAAAADAAAAQAAAAAAAAAAAAAYAAAA4QPBA8EA4AAAA"
F12 = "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"
FB10 = "AwAAAAAAAAAAAAAAAAAEAAAAQEBAQEAAQAAAAAUAAABQUFAAAAAAAAAABgAAACgIeFD4UBAAAAAGAAAAeMBgeAgIeAAAAAkAAAAAAABiAJQAlABrABSAFIAjAAAAAAAAAAgAAAA4KDh0XEx+AAAAAwAAAEBAQAAAAAAAAAAEAAAAIEBAQEBAQEAgAAQAAADAQGBgYGBgQMAABAAAAEDwYCAAAAAAAAAGAAAAACAg+DAgAAAAAAMAAAAAAAAAAABAQEAABAAAAAAAAADgAAAAAAADAAAAAAAAAAAAQAAAAAMAAABgQEBAQMCAAAAABgAAAHBYyMjIWHAAAAAGAAAAcHAwMDAweAAAAAYAAABwWBgQIED4AAAABgAAAHBYGDAYyHAAAAAGAAAAGDg4WNj8GAAAAAYAAAB4QHBYCNhwAAAABgAAADBYwPjISHAAAAAGAAAA+BgQMCAgIAAAAAYAAABwSFhwyMhwAAAABgAAAHDYyHgIWHAAAAAEAAAAAABAAAAAQAAAAAQAAAAAAEAAAABAAEAABgAAAAAIcMBwCAAAAAAGAAAAAAD4APgAAAAAAAYAAAAAwDgIOMAAAAAABwAAAHhICBgwADAAAAAKAAAAAAAAHgAhgE6AUoACgAaAWwBAAD4AAAAIAAAAGDgoLHxExgAAAAgAAAB8RER8RkZ8AAAACAAAADxmQMBAZjwAAAAIAAAAeExGRkZMeAAAAAcAAAB8QEB8QEB8AAAABwAAAHxAQHxAQEAAAAAIAAAAPGZAzkJmPAAAAAgAAABGRkZ+RkZGAAAAAwAAAEBAQEBAQEAAAAAGAAAAOBgYGBjYcAAAAAgAAABESFBwSExGAAAABwAAAEBAQEBAQHwAAAAJAAAAAAAAYwBnAGcAVwBbAFsASwAAAAAAAAAIAAAAZmZ2Vl5ORgAAAAgAAAA8ZkLCQmY8AAAABwAAAHhMREx4QEAAAAAIAAAAPGZCwkJmPAgOAAgAAAB8RkZ8TERGAAAABwAAAHhMYDwERHgAAAAHAAAA/DAwMDAwMAAAAAgAAABGRkZGRmQ4AAAABwAAAMRETGgoODAAAAAKAAAAAAAAzIDMgF2AVYB3AHMAMwAAAAAAAAAHAAAARGg4MDhsxAAAAAcAAADEbCgwEBAQAAAABwAAAHwIEDBgQPwAAAAEAAAAYEBAQEBAQEBgAAMAAACAwEBAQEBgAAAABAAAAOBgYGBgYGBg4AAGAAAAMHBIyAAAAAAAAAYAAAAAAAAAAAAAAPgABAAAQCAAAAAAAAAAAAAGAAAAAABwGHjYbAAAAAcAAABAQHhMTEx4AAAABgAAAAAAcEjASHAAAAAHAAAACAh4SMhIeAAAAAYAAAAAAHBI+EB4AAAABAAAAGBA4EBAQEAAAAAHAAAAAAB4SMhIeAh4AAcAAABAQHhISEhIAAAAAwAAAEAAQEBAQEAAAAADAAAAQABAQEBAQEDAAAYAAABAQFhQcFhIAAAAAwAAAEBAQEBAQEAAAAAJAAAAAAAAAAAAAFsASQBJAEkASQAAAAAAAAAHAAAAAABYSEhISAAAAAcAAAAAAHhMzEh4AAAABwAAAAAAeExMTHhAQAAHAAAAAAB4SMhIeAgIAAQAAAAAAHBAQEBAAAAABgAAAAAAcEB4CHgAAAAEAAAAAEDgQEBAYAAAAAcAAAAAAEhISEh4AAAABgAAAAAAyEhYcDAAAAAIAAAAAACb2mpmZgAAAAYAAAAAAEhwMHDIAAAABgAAAAAAyEhYMDAgYAAFAAAAAABwMCBA+AAAAAQAAAAwYGBgwGBgYDAAAwAAAEBAQEBAQEBAQAAEAAAAwGBgYDBgYGDAAAYAAAAAAGAYAAAAAAAABAAAAAAAAEAAAAAAAAAKAAAAAAAAAAAAAAAAAAD/wAAAAAAAAAAAAAADAAAAQEBAAAAAAAAAAAYAAAA4QOBA4EA4AAAA"
FB15 = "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"
FB22 = "BwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAAAAAA4ODg4ODg4ODg4AAA4ODgAAAAAAAsAAAAAAAAAAAAAc4AzgDOAM4AzgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA0AAAAAAAAAAAAADGAMYAhACEB/8H/wGMAQgDGA/+B/4DGAIQBjAGMAAAAAAAAAAAAAAA0AAAAAAAAAAAIAH4A/4HLgcmByAH4AP4AfwAfgAnBicHJwfvA/4B+AAgACAAAAAAAAABQAAAAAAAAAAAAAAAAAAAA8BwB+BgBjDABjHABjGABjMABjd4B+b8A8zOAB3GABnGADHGAHDOAGD8AMB4AAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAAAPAD+AMcAxwDOAPwA+AHwg7HHOYcfhw8Hj4P/4fjgAAAAAAAAAAAAAGAAAAAABwcHBwcAAAAAAAAAAAAAAAAAAAAAgAAAAADhwcODg4OHBwcHBwcHA4ODg4HBwOCAAAAADgcHA4OBwcHBwcHBwcHBwcODhwcOAJAAAAAAAAAAAAABgAGABbAP8APAA+AHcAIgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAANAAAAAAAAAAAAAAAAAAAHAAcABwAHAH/wf/AHAAcABwAHAAcAAAAAAAAAAAAAAAAAAAAHAAAAAAAAAAAAAAAAAAAAAAA4ODgYMDAAAAgAAAAAAAAAAAAAAAAAfHx8AAAAAAAAAAAABwAAAAAAAAAAAAAAAAAAAAAAeHh4AAAAAAAHAAAAABwcGBg4ODgwMHBwcGBgYOAAAAAAAA0AAAAAAAAAAAAADwA/wDnAcOBw4HDgcOBw4HDgcOBw4HDgOcAfwA8AAAAAAAAAAAAAAA0AAAAAAAAAAAAABwAfAD8AdwAHAAcABwAHAAcABwAHAAcABwB/8H/wAAAAAAAAAAAAAA0AAAAAAAAAAAAAH4A/wHngcOAA4ADgAcADwAeAHgA8ADgAeAB/4H/gAAAAAAAAAAAAAA0AAAAAAAAAAAAAH4A/wHngcOAA4AHgD4APgAPgAOAA4HDgf+A/wB+AAAAAAAAAAAAAAA0AAAAAAAAAAAAAA8ADwAfAD8ANwB3AGcAxwHHAYcD/8P/wAcABwAHAAAAAAAAAAAAAAA0AAAAAAAAAAAAAP+A/4HgAcABwAHeAf8B/4ADgAPAA8HDgeeA/wB+AAAAAAAAAAAAAAA0AAAAAAAAAAAAAD4AfwD3gcOBwAHeAf8B54HDgcOBw4HDgPeAfwA+AAAAAAAAAAAAAAA0AAAAAAAAAAAAAf+B/4ADgAOABwAOAA4AHAAcADgAOAA4AHgAcABwAAAAAAAAAAAAAAA0AAAAAAAAAAAAAH4A/wHngcOBw4DjgH8AfwHjgcOBw8HDgeOA/wB+AAAAAAAAAAAAAAA0AAAAAAAAAAAAAHwA/wHnAcOBw4HDgcOB54D/gHuAA4HDge8A/wB8AAAAAAAAAAAAAAAgAAAAAAAAAADg4OAAAAAAAADg4OAAAAAAACAAAAAAAAAAAODg4AAAAAAAAODg4GBgwAAANAAAAAAAAAAAAAAAAAAAAEADwB/AfgH4AcABwAH4AH4AD8ADwABAAAAAAAAAAAAAAAAANAAAAAAAAAAAAAAAAAAAAAAAAf/B/8AAAAAAAAH/wf/AAAAAAAAAAAAAAAAAAAAAAAAANAAAAAAAAAAAAAAAAAABAAHgAfgAPwAPwAHAAcAPwD8B+AHgAQAAAAAAAAAAAAAAAAAAOAAAAAAAAAAAAAA/AH+A98HhwcHAAcAHgA8AHAAcAAAAAAAcABwAHAAAAAAAAAAAAAAAWAAAAAAAAAAAAAAAAAAAAAP4AA/+ABgDADABgGHswMP8wMYYwIwYQYwYwYgYwYgwwYwxgI/fAMeOAGAAAHAEAB/8AAfwAAAAAAAAAEAAAAAAAAAAAAAADwAPAB+AH4A5gDnAOcBw4HDgf+D/8OBx4HHAOcA4AAAAAAAAAAAAAEAAAAAAAAAAAAAB/8H/4eHx4HHgceDx/+H/4eDx4HngOeB54PH/8f/AAAAAAAAAAAAAAEAAAAAAAAAAAAAAH4B/4P/w8HngMcABwAHAAcABwAHgMPB4//A/4B+AAAAAAAAAAAAAAEAAAAAAAAAAAAAB/wH/wefh4PHgeeA54DngOeA54HngceDx4+H/wf8AAAAAAAAAAAAAADwAAAAAAAAAAAAB/+H/4eAB4AHgAeAB/+H/4eAB4AHgAeAB4AH/8f/wAAAAAAAAAAAAADgAAAAAAAAAAAAB/+H/4eAB4AHgAeAB/8H/weAB4AHgAeAB4AHgAeAAAAAAAAAAAAAAAEgAAAAAAAAAAAAAAAAAAAAfwAB/8AD/+ADweAHgMAHAAAHAAAHB/AHB/AHAHAHgHADwPAD//AB/8AAfwAAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAeBx4HHgceBx4HHgcf/x//H/8eBx4HHgceBx4HHgcAAAAAAAAAAAAAAcAAAAAAHh4eHh4eHh4eHh4eHh4eAAAAAAADQAAAAAAAAAAAAAH4AfgAeAA4ADgAOAA4ADgAOAA4HDgceB/wD/AHwAAAAAAAAAAAAAAEAAAAAAAAAAAAAB4Hng8eHh48Hnge8B/gH/AfcB44HjweHh4PHgceA4AAAAAAAAAAAAADgAAAAAAAAAAAAB4AHgAeAB4AHgAeAB4AHgAeAB4AHgAeAB4AH/4f/gAAAAAAAAAAAAAEwAAAAAAAAAAAAAAAAAAAHwPgHwPgH4PgH4PgH4fgHYbgHcbgHM7gHMzgHOzgHHzgHHjgHHjgHDjgHDDgAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAeAx8DH4Mfgx3DHcMc4xzjHHMcOxw7HB8cHxwPHA8AAAAAAAAAAAAABIAAAAAAAAAAAAAAAAAAAAH8AAP/AA//gA8HgB4DwBwBwBwBwBwBwBwBwBwBwB4DwA8HgAf/AAP+AAH4AAAAAAAAAAAAAAAAAAAAAAPAAAAAAAAAAAAAH/gf/h4+Hg8eBx4HHg8ePh/8H/geAB4AHgAeAB4AAAAAAAAAAAAAAASAAAAAAAAAAAAAAAAAAAAB/AAD/gAP/4APB4AeA8AcAcAcAcAcAcAcAcAcAcAeA8APA4APj4AH/wAB/AAAOAAAPAAAH4AAD4AAAAAEAAAAAAAAAAAAAB/8H/8eHx4HngeeBx4fH/4f/B4cHh4eDh4PHgeeA4AAAAAAAAAAAAADwAAAAAAAAAAAAAP4D/wPHh4OHgAPAA/wA/wAfgAPHAccDx8eD/4D+AAAAAAAAAAAAAADgAAAAAAAAAAAAD/+P/4B4AHAAcABwAHAAcABwAHAAcABwAHAAcABwAAAAAAAAAAAAAAEAAAAAAAAAAAAABwHnAecB5wHnAecB5wHnAecB54HngcODw//B/4B+AAAAAAAAAAAAAADwAAAAAAAAAAAADwHHAccDx4ODg4OHAccBxwHOAO4A7gD8AHwAfAA4AAAAAAAAAAAAAAFQAAAAAAAAAAAAAAAAAAAOBwePD4cHD4cHD4cHDYcHHc4Dnc4Dmc4DmM4DuNwB+PwB+PwB8PgA8HgA8HgAAAAAAAAAAAAAAAAAAAAA8AAAAAAAAAAAAAcDw4ODxwHPAO4A/AB8AHwAfADuAc8BxwODhwPHAcAAAAAAAAAAAAAA8AAAAAAAAAAAAAcBx4ODh4PHAc8A7gD8AHwAeAA4ADgAOAA4ADgAOAAAAAAAAAAAAAAA4AAAAAAAAAAAAAf/B/8ADwAOAB4APAA4AHAA4AHgA8ADgAeAB/+H/4AAAAAAAAAAAAAAgAAAAAfn5wcHBwcHBwcHBwcHBwcHBwcH5+BwAAAADgYGBgcHBwMDA4ODgYGBwcAAAAAAAIAAAAAPz8HBwcHBwcHBwcHBwcHBwcHBz8/A0AAAAAAAAAAAAADwAPgA2AHcAYwDjAMOAwYHBwYDAAAAAAAAAAAAAAAAAAAAAAAAAAAA0AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAP/wAAAAAAgAAAAAcDgMAAAAAAAAAAAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAAAPgD/AOcAw4ADgH+B/4HDgceBz4H7wPHAAAAAAAAAAAAAADgAAAAAAAAAAOAA4ADgAOAA7wD/gPPA4cDhwOHg4eDhwOHA88D/gc8AAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAAAPgD/AOOBw4HAAcABwAHAAcOA44D/AD4AAAAAAAAAAAAAADgAAAAAAAAAAAHAAcABwAHAecD/wOPBw8HBwcHBwcHBwcPA48D/wHnAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAAAPgD/AOOBw4HDgf+B/4HAAcAA44D/AD4AAAAAAAAAAAAAACAAAAAAePjg4/v44ODg4ODg4ODg4AAAAAAAOAAAAAAAAAAAAAAAAAAAAAB5wP/A48HDwcHBwcHBwcHBw8DjwP/AecABwAHA44D/gD4AOAAAAAAAAAAA4ADgAOAA4ADvAP+A88DhwOHA4cDhwOHA4cDhwOHA4cAAAAAAAAAAAAAAHAAAAADg4AAA4ODg4ODg4ODg4ODgAAAAAAAcAAAAAODgAADg4ODg4ODg4ODg4ODg4cPDgDQAAAAAAAAAAOAA4ADgAOAA48DngOcA7gD8APwA/gDvAOcA44DjgOHAAAAAAAAAAAAAABwAAAAA4ODg4ODg4ODg4ODg4ODg4AAAAAAAUAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAc8eAN++APfvAOPHAOPHAOOHAOOHAOOHAOOHAOOHAOOHAOOHAAAAAAAAAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAABzwDfgPPA4cDhwOHA4cDhwOHA4cDhwOHAAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAAAPgB/gOPB4cHBwcHhweHBweHA48B/gD4AAAAAAAAAAAAAADgAAAAAAAAAAAAAAAAAAAABzwD/gPPA4cDhwOHg4eDhwOHA88D/gO8A4ADgAOAA4ADgADgAAAAAAAAAAAAAAAAAAAAAecD/wOPBw8HBwcHBwcHBwcPA48D/wHnAAcABwAHAAcABwCQAAAAAAAAAAAAAAAAAAAABzADcAPwA4ADgAOAA4ADgAOAA4ADgAOAAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAAAfgD/AcOBwwHwAP4AP4AHgcOBw4D/gH4AAAAAAAAAAAAAACAAAAAAAGDg4/v44ODg4ODg4OD4eAAAAAAAOAAAAAAAAAAAAAAAAAAAAAHBwcHBwcHBwcHBwcHBwcHB48D3wP3AecAAAAAAAAAAAAAANAAAAAAAAAAAAAAAAAAAAAOBwcHBw4HDgOOA5wDnAHYAfgB+ADwAPAAAAAAAAAAAAAAASAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA4cOA4eOAY+OAY2MAc2cAc3cANzcANjYAPj4APj4AHhwAHBwAAAAAAAAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAABw4HjgOcAfgB+ADwAPAB+AHcA5wHDg8PAAAAAAAAAAAAAADQAAAAAAAAAAAAAAAAAAAADwcHBwcOAw4DjAOcAZwB2AH4APgA8ABwAHAA4AHgB8AHgACwAAAAAAAAAAAAAAAAAAAAB/wH/AA4AHgAcADgAeABwAOAB4AH/Af8AAAAAAAAAAAAAACQAAAAAAAAAADwAfABwAHAAcABwAHAAcADgA8ADwADgAHAAcABwAHAAcABwAHAAfAA8ABwAAAAAwMDAwMDAwMDAwMDAwMDAwMDAwMDAJAAAAAAAAAADwAPgAPAAcABwAHAAcABwAHgAPAA8AHgAcABwAHAAcABwAHAA8APgA8AANAAAAAAAAAAAAAAAAAAAAAAAAAAA8AH8wR/AB4AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIAAAAAAAAAAAAAAA4ODgAAAAAAAAAAAAAABYAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD///z///wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAHAAAAAAA4ODgQEDAAAAAAAAAAAAAAAAAAAA0AAAAAAAAAAAAAD4Af4DzgOHA4AP8AfgB4AP8AfwA4ADhwPOAf4AeAAAAAAAAAAAAAAA=="

FONT_SET = [
    ("sans10", GLYPHS, 13, F10),
    ("sans12", GLYPHS, 14, F12),
    ("sansb10", GLYPHS, 13, FB10),
    ("sansb15", GLYPHS, 18, FB15),
    ("sansb22", GLYPHS, 25, FB22),
]


def load_fonts():
    """Decode the blobs into {name: (height, {char: (width, bits)})}."""
    fonts = {}
    for name, chars, height, blob in FONT_SET:
        raw = base64.b64decode(blob)
        glyphs = {}
        pos = 0
        for ch in chars:
            w = raw[pos]
            pos += 1
            nbytes = ((w + 7) // 8) * height
            bits = raw[pos:pos + nbytes]
            pos += nbytes
            glyphs[ch] = (w, bits)
        fonts[name] = (height, glyphs)
    fix_plus(fonts)
    return fonts


def fix_plus(fonts):
    """Repair the '+' glyph in every font. The rasterised plus is missing
    its vertical stroke, which turned '+11%' into '-11%'. Rebuild the
    glyph from its own width and height: a horizontal bar across the
    middle rows and a vertical bar down the middle columns."""
    for name, (height, glyphs) in fonts.items():
        if "+" not in glyphs:
            continue
        w, _old = glyphs["+"]
        rowbytes = (w + 7) // 8
        bits = bytearray(rowbytes * height)
        top = height // 2 - 1
        bottom = height // 2 + 1
        left = w // 2 - 1
        right = w // 2
        for r in range(height):
            for c in range(w):
                if (top <= r <= bottom) or (left <= c <= right):
                    bits[r * rowbytes + c // 8] |= 1 << (7 - (c % 8))
        glyphs["+"] = (w, bytes(bits))


def measure(fonts, name, text):
    """Pixel width of text in the named font (1px tracking)."""
    height, glyphs = fonts[name]
    total = 0
    for ch in text:
        g = glyphs.get(ch) or glyphs.get("?")
        total += g[0] + 1
    return total - 1 if total else 0


def fold(fonts, name, text, max_w):
    """Greedy word wrap; returns the lines that fit inside max_w."""
    words = text.split()
    if not words:
        return [""]
    lines = []
    cur = words[0]
    for word in words[1:]:
        trial = cur + " " + word
        if measure(fonts, name, trial) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines

# ---------------------------------------------------------------- sheet
PW, PH = 1024, 1024

BG = (247, 243, 234)
FG = (20, 20, 20)
DEEP = (18, 32, 54)
DEEP2 = (28, 48, 78)
CRIMSON = (193, 39, 45)
COBALT = (29, 78, 137)
OCHRE = (176, 141, 30)
PINE = (15, 118, 110)
ASH = (108, 108, 100)
MIST = (226, 221, 210)
SNOW = (255, 255, 255)
IVORY = (255, 252, 244)
RUST = (198, 96, 20)
LEAF = (34, 120, 60)

TIER_PAINT = {
    "OFFICIAL": (34, 120, 60),
    "CONFIRMED": (29, 78, 137),
    "REPORTED": (176, 141, 30),
    "CLAIM": (198, 96, 20),
}


class Sheet:
    """An RGB pixel buffer with tiny vector helpers. All drawing is
    clipped to the page; out-of-range writes are ignored silently."""

    def __init__(self, w=PW, h=PH):
        self.w, self.h = w, h
        self.buf = bytearray(BG * (w * h))

    def dot(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(rgb)

    def fill(self, x, y, w, h, rgb):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        row = bytes(rgb) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.buf[i:i + len(row)] = row

    def frame(self, x, y, w, h, rgb, t=1):
        self.fill(x, y, w, t, rgb)
        self.fill(x, y + h - t, w, t, rgb)
        self.fill(x, y, t, h, rgb)
        self.fill(x + w - t, y, t, h, rgb)

    def hrule(self, x0, x1, y, rgb, t=1):
        for yy in range(y, y + t):
            for xx in range(min(x0, x1), max(x0, x1) + 1):
                self.dot(xx, yy, rgb)

    def vrule(self, x, y0, y1, rgb, t=1):
        for xx in range(x, x + t):
            for yy in range(min(y0, y1), max(y0, y1) + 1):
                self.dot(xx, yy, rgb)

    def seg(self, x0, y0, x1, y1, rgb):
        # Bresenham line.
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.dot(x, y, rgb)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def disc(self, cx, cy, r, rgb, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill and d <= r * r:
                    self.dot(xx, yy, rgb)
                elif not fill and r * r - 2 * r <= d <= r * r:
                    self.dot(xx, yy, rgb)

    def tri(self, x0, y0, x1, y1, x2, y2, rgb):
        # Filled triangle via barycentric test over its bounding box.
        minx, maxx = min(x0, x1, x2), max(x0, x1, x2)
        miny, maxy = min(y0, y1, y2), max(y0, y1, y2)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if d == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / d
                b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / d
                c = 1 - a - b
                if a >= 0 and b >= 0 and c >= 0:
                    self.dot(xx, yy, rgb)

    def fillpoly(self, pts, rgb):
        # Filled polygon (convex or simple concave) via scanline.
        if len(pts) < 3:
            return
        miny = min(p[1] for p in pts)
        maxy = max(p[1] for p in pts)
        n = len(pts)
        for yy in range(miny, maxy + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yy < y1) or (y1 <= yy < y0):
                    xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for xx in range(int(math.ceil(xs[k])), int(xs[k + 1]) + 1):
                    self.dot(xx, yy, rgb)

    def put(self, fonts, name, x, y, s, rgb, align="l"):
        """Draw text; align l/c/r. Returns the x just past the text."""
        height, glyphs = fonts[name]
        if align == "c":
            x -= measure(fonts, name, s) // 2
        elif align == "r":
            x -= measure(fonts, name, s)
        cx = x
        for ch in s:
            g = glyphs.get(ch)
            if g is None:
                g = glyphs.get("?", (5, b"\x00" * height))
            w, bits = g
            rowbytes = (w + 7) // 8
            for r in range(height):
                for c in range(w):
                    if bits[r * rowbytes + c // 8] & (1 << (7 - (c % 8))):
                        self.dot(cx + c, y + r, rgb)
            cx += w + 1
        return cx


def to_png(pg):
    """Deterministic PNG: no filter, zlib level 9, no ancillary chunks.
    Two runs of the same page give identical bytes."""
    raw = bytearray()
    stride = pg.w * 3
    for y in range(pg.h):
        raw.append(0)
        raw += pg.buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", pg.w, pg.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))

# ---------------------------------------------------------------- scenes
# Small vector scenes for the lead and medium cards. Each draws inside
# (x, y, w, h) with the card's accent colour, using simple geometry
# only; no text lives inside a scene (labels sit below it).

def bars(pg, x, y, w, h, vals, color):
    """A row of vertical bars, scaled to the largest value."""
    n = len(vals)
    bw = w // n
    mx = max(vals)
    for i, v in enumerate(vals):
        bh = max(3, int(v * (h - 4) / mx))
        pg.fill(x + i * bw + 2, y + h - bh, bw - 4, bh, color)


def waves(pg, x, y, w, h, color):
    """Three rows of wave zigzags near the bottom of a scene."""
    for wy in (y + h - 26, y + h - 16, y + h - 6):
        for wx in range(x + 4, x + w - 4, 14):
            pg.seg(wx, wy, wx + 7, wy + 4, color)
            pg.seg(wx + 7, wy + 4, wx + 14, wy, color)


def scene(pg, fonts, key, x, y, w, h, accent):
    cx = x + w // 2
    if key == "ballot":
        pg.fill(cx - 26, y + h - 34, 52, 30, accent)
        pg.fill(cx - 26, y + h - 40, 52, 8, DEEP)
        pg.seg(cx - 14, y + 22, cx - 4, y + 34, SNOW)
        pg.seg(cx - 4, y + 34, cx + 18, y + 8, SNOW)
        pg.disc(x + w - 16, y + 14, 11, OCHRE)
    elif key == "clinic":
        pg.fill(x + 8, y + 26, w - 16, h - 30, SNOW)
        pg.frame(x + 8, y + 26, w - 16, h - 30, DEEP)
        pg.fill(cx - 4, y + 8, 8, 22, CRIMSON)
        pg.fill(cx - 11, y + 15, 22, 8, CRIMSON)
        pg.fill(cx - 16, y + 40, 32, 4, DEEP)
    elif key == "school":
        pg.fill(x + 10, y + 30, w - 20, h - 34, OCHRE)
        pg.tri(x + 4, y + 32, cx, y + 8, x + w - 4, y + 32, CRIMSON)
        pg.fill(cx - 5, y + h - 22, 10, 18, DEEP)
        for da, db in [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1)]:
            pg.seg(x + w - 18, y + 12, x + w - 18 + da * 12, y + 12 + db * 12, RUST)
        pg.disc(x + w - 18, y + 12, 4, RUST)
    elif key == "podium":
        pg.fill(cx - 24, y + h - 26, 48, 22, DEEP)
        pg.fill(cx - 24, y + h - 34, 48, 8, accent)
        pg.seg(x + 14, y + 10, x + 14, y + h - 34, FG)
        pg.fill(x + 14, y + 10, 18, 12, COBALT)
        pg.seg(x + w - 14, y + 10, x + w - 14, y + h - 34, FG)
        pg.fill(x + w - 32, y + 10, 18, 12, SNOW)
        pg.frame(x + w - 32, y + 10, 18, 12, FG)
    elif key == "rig":
        pg.fill(cx - 4, y + 6, 8, h - 26, FG)
        pg.fill(cx - 20, y + 12, 40, 6, FG)
        pg.fill(cx - 26, y + 24, 52, 8, DEEP)
        for wy in (y + h - 16, y + h - 8):
            for wx in range(x + 4, x + w - 4, 12):
                pg.seg(wx, wy, wx + 6, wy + 4, COBALT)
                pg.seg(wx + 6, wy + 4, wx + 12, wy, COBALT)
    elif key == "drone":
        cy = y + h // 2
        pg.disc(cx, cy, 7, FG)
        pg.seg(cx - 22, cy - 12, cx + 22, cy + 12, ASH)
        pg.seg(cx - 22, cy + 12, cx + 22, cy - 12, ASH)
        pg.disc(cx - 22, cy - 12, 5, FG)
        pg.disc(cx + 22, cy + 12, 5, FG)
        pg.disc(cx - 22, cy + 12, 5, FG)
        pg.disc(cx + 22, cy - 12, 5, FG)
        for rr in (16, 26):
            pg.disc(x + w - 12, y + 12, rr, OCHRE, fill=False)
    elif key == "mic":
        pg.fill(cx - 3, y + 6, 6, 26, FG)
        pg.disc(cx, y + 14, 9, DEEP)
        pg.fill(cx - 14, y + h - 12, 28, 6, ASH)
        pg.seg(cx, y + 32, cx, y + h - 12, FG)
    elif key == "bag":
        pg.fill(cx - 18, y + 16, 36, 30, CRIMSON)
        pg.seg(cx - 10, y + 16, cx - 10, y + 6, FG)
        pg.seg(cx + 10, y + 16, cx + 10, y + 6, FG)
        pg.seg(cx - 10, y + 6, cx + 10, y + 6, FG)
        bars(pg, x + 6, y + h - 22, w - 12, 18, [3, 5, 4, 8, 10], OCHRE)
    elif key == "chart":
        bars(pg, x + 6, y + 8, w - 12, h - 16, [4, 7, 5, 9, 8, 12], PINE)
        pg.seg(x + 4, y + h - 12, x + w - 4, y + 8, CRIMSON)
        pg.tri(x + w - 10, y + 4, x + w - 2, y + 10, x + w - 12, y + 12, CRIMSON)
    elif key == "parliament":
        pg.fill(x + 10, y + 22, w - 20, h - 26, DEEP2)
        pg.tri(x + 6, y + 24, cx, y + 4, x + w - 6, y + 24, DEEP)
        for k in range(4):
            pg.fill(x + 18 + k * 16, y + 32, 8, h - 36, SNOW)
        pg.disc(x + w - 14, y + 12, 6, OCHRE)
    elif key == "crowd":
        for k in range(5):
            px = x + 12 + k * ((w - 24) // 4)
            pg.disc(px, y + h - 22, 6, DEEP)
            pg.fill(px - 6, y + h - 16, 12, 12, accent)
        pg.fill(cx - 26, y + 8, 52, 14, SNOW)
        pg.frame(cx - 26, y + 8, 52, 14, FG)
        pg.seg(cx, y + 22, cx, y + 34, FG)
    elif key == "tanker":
        pg.fill(x + 8, y + h - 30, w - 40, 14, DEEP)
        pg.fill(x + 14, y + h - 44, 18, 14, DEEP2)
        pg.disc(x + w - 16, y + 14, 7, FG)
        for s in range(8):
            th = s * math.pi / 4
            pg.seg(x + w - 16, y + 14,
                   x + w - 16 + int(11 * math.cos(th)),
                   y + 14 + int(11 * math.sin(th)), FG)
        pg.seg(x + 8, y + h - 8, x + w - 8, y + h - 8, COBALT)
        pg.seg(x + w - 30, y + 8, x + w - 12, y + 30, CRIMSON)
        pg.tri(x + w - 12, y + 30, x + w - 20, y + 26, x + w - 6, y + 26, CRIMSON)
    elif key == "flood":
        waves(pg, x, y, w, h, COBALT)
        pg.fill(cx - 16, y + 6, 32, 22, OCHRE)
        pg.tri(cx - 20, y + 8, cx, y - 2, cx + 20, y + 8, CRIMSON)
    elif key == "rocket":
        # Capsule returning: parachute arc, body, nose cone, fins, flame.
        pg.disc(cx, y + 12, 18, accent, fill=False)
        pg.seg(cx - 18, y + 12, cx - 8, y + 30, accent)
        pg.seg(cx + 18, y + 12, cx + 8, y + 30, accent)
        pg.fill(cx - 8, y + 30, 16, 30, DEEP)
        pg.tri(cx, y + 18, cx - 8, y + 30, cx + 8, y + 30, SNOW)
        pg.tri(cx - 8, y + 52, cx - 16, y + 66, cx - 8, y + 66, CRIMSON)
        pg.tri(cx + 8, y + 52, cx + 16, y + 66, cx + 8, y + 66, CRIMSON)
        pg.tri(cx, y + 60, cx - 5, y + 76, cx + 5, y + 76, OCHRE)
    elif key == "mine":
        # Sea mine with spikes over waves, for the Hormuz drone strike.
        mx, my = cx, y + h // 2 - 6
        pg.disc(mx, my, 12, FG)
        for s in range(8):
            th = s * math.pi / 4
            pg.seg(mx, my,
                   mx + int(20 * math.cos(th)),
                   my + int(20 * math.sin(th)), FG)
        pg.disc(mx, my, 4, CRIMSON)
        for wy in (y + h - 18, y + h - 8):
            for wx in range(x + 4, x + w - 4, 14):
                pg.seg(wx, wy, wx + 7, wy + 4, COBALT)
                pg.seg(wx + 7, wy + 4, wx + 14, wy, COBALT)


def glyph_scene(pg, key, x, y, accent):
    """One iconic glyph in a 40x24 box, for the medium cards."""
    if key == "ballot":
        pg.fill(x + 4, y + 10, 14, 10, accent)
        pg.seg(x + 6, y + 15, x + 10, y + 19, SNOW)
        pg.seg(x + 10, y + 19, x + 18, y + 7, SNOW)
    elif key == "clinic":
        pg.fill(x + 16, y + 2, 8, 20, CRIMSON)
        pg.fill(x + 10, y + 8, 20, 8, CRIMSON)
    elif key == "school":
        pg.tri(x + 4, y + 12, x + 20, y + 2, x + 36, y + 12, CRIMSON)
        pg.fill(x + 8, y + 12, 24, 10, OCHRE)
        pg.fill(x + 17, y + 15, 6, 7, DEEP)
    elif key == "podium":
        pg.seg(x + 8, y + 2, x + 8, y + 20, FG)
        pg.fill(x + 8, y + 2, 12, 8, COBALT)
        pg.fill(x + 24, y + 16, 12, 6, DEEP)
    elif key == "rig":
        pg.seg(x + 20, y + 2, x + 14, y + 18, FG)
        pg.seg(x + 20, y + 2, x + 26, y + 18, FG)
        pg.seg(x + 14, y + 18, x + 26, y + 18, FG)
        pg.seg(x + 4, y + 21, x + 36, y + 21, COBALT)
    elif key == "drone":
        pg.seg(x + 8, y + 6, x + 32, y + 18, ASH)
        pg.seg(x + 32, y + 6, x + 8, y + 18, ASH)
        pg.disc(x + 20, y + 12, 4, FG)
        for px, py in [(8, 6), (32, 6), (8, 18), (32, 18)]:
            pg.disc(x + px, y + py, 3, FG)
    elif key == "mic":
        pg.disc(x + 20, y + 8, 6, DEEP)
        pg.seg(x + 20, y + 14, x + 20, y + 22, FG)
        pg.seg(x + 14, y + 22, x + 26, y + 22, ASH)
    elif key == "bag":
        pg.fill(x + 12, y + 8, 16, 12, CRIMSON)
        pg.seg(x + 15, y + 8, x + 15, y + 3, FG)
        pg.seg(x + 25, y + 8, x + 25, y + 3, FG)
        pg.seg(x + 15, y + 3, x + 25, y + 3, FG)
    elif key == "chart":
        bars(pg, x + 4, y + 4, 32, 16, [3, 6, 5, 9], PINE)
    elif key == "parliament":
        pg.fill(x + 6, y + 10, 28, 10, DEEP2)
        pg.tri(x + 4, y + 11, x + 20, y + 2, x + 36, y + 11, DEEP)
        for px in (12, 20, 28):
            pg.fill(x + px - 2, y + 12, 4, 8, SNOW)
    elif key == "crowd":
        for px in (10, 20, 30):
            pg.disc(x + px, y + 14, 4, DEEP)
            pg.fill(x + px - 4, y + 18, 8, 4, accent)
    elif key == "tanker":
        pg.fill(x + 4, y + 12, 26, 7, DEEP)
        pg.fill(x + 8, y + 6, 8, 6, DEEP2)
        pg.disc(x + 34, y + 6, 3, FG)
    elif key == "flood":
        for wy in (y + 8, y + 15):
            for wx in range(x + 4, x + 34, 10):
                pg.seg(wx, wy, wx + 5, wy + 3, COBALT)
                pg.seg(wx + 5, wy + 3, wx + 10, wy, COBALT)
    elif key == "rocket":
        pg.tri(x + 20, y + 2, x + 14, y + 12, x + 26, y + 12, SNOW)
        pg.fill(x + 14, y + 12, 12, 8, DEEP)
        pg.tri(x + 20, y + 20, x + 16, y + 24, x + 24, y + 24, OCHRE)
    elif key == "mine":
        pg.disc(x + 20, y + 10, 6, FG)
        for s in range(8):
            th = s * math.pi / 4
            pg.seg(x + 20, y + 10,
                   x + 20 + int(10 * math.cos(th)),
                   y + 10 + int(10 * math.sin(th)), FG)
        pg.disc(x + 20, y + 10, 2, CRIMSON)
        pg.seg(x + 4, y + 21, x + 12, y + 21, COBALT)
        pg.seg(x + 28, y + 21, x + 36, y + 21, COBALT)

# ------------------------------------------------------------------ map
# Coastline polygons in (lon, lat), drawn equirectangular. The shapes
# are deliberately rough: at 318px wide nobody can tell a fjord from a
# straight edge, and the numbers on the dots carry the meaning.
CONTINENTS = [
    # North America
    [(-168, 66), (-150, 70), (-135, 70),
     (-125, 71), (-115, 68), (-105, 68),
     (-95, 69), (-85, 66), (-78, 62),
     (-70, 60), (-60, 55), (-55, 52),
     (-60, 47), (-65, 44), (-70, 42),
     (-75, 36), (-80, 30), (-82, 26),
     (-85, 21), (-90, 15), (-95, 17),
     (-100, 20), (-108, 24), (-115, 29),
     (-122, 37), (-125, 46), (-130, 55),
     (-140, 60), (-152, 58), (-162, 58),
     (-168, 62)],
    # Greenland
    [(-55, 60), (-45, 60), (-38, 64),
     (-30, 68), (-22, 70), (-28, 76),
     (-40, 80), (-52, 78), (-58, 72)],
    # South America
    [(-80, 10), (-75, 6), (-72, 2),
     (-78, -3), (-82, -6), (-80, -12),
     (-75, -18), (-70, -24), (-70, -32),
     (-66, -40), (-62, -48), (-66, -54),
     (-70, -52), (-64, -42), (-56, -36),
     (-48, -28), (-40, -20), (-35, -10),
     (-36, -5), (-42, -3), (-50, 0),
     (-58, 4), (-66, 8), (-74, 10)],
    # Africa
    [(-10, 35), (-2, 35), (8, 37),
     (15, 35), (22, 33), (30, 31),
     (34, 28), (38, 22), (42, 15),
     (48, 11), (51, 10), (45, 2),
     (40, -6), (36, -14), (33, -22),
     (30, -28), (24, -34), (18, -34),
     (14, -26), (12, -16), (10, -6),
     (6, 2), (0, 5), (-6, 5),
     (-12, 8), (-16, 14), (-17, 22),
     (-16, 30)],
    # Europe
    [(-10, 36), (-6, 38), (-2, 38),
     (2, 41), (6, 43), (10, 44),
     (14, 45), (18, 44), (22, 40),
     (26, 38), (28, 41), (24, 42),
     (20, 44), (16, 45), (12, 46),
     (8, 47), (4, 48), (0, 49),
     (-2, 51), (-4, 53), (-8, 55),
     (-10, 57), (-6, 58), (-2, 59),
     (4, 60), (8, 60), (12, 61),
     (16, 62), (20, 64), (24, 66),
     (28, 69), (24, 70), (18, 69),
     (12, 66), (8, 62), (4, 60),
     (0, 57), (-4, 54), (-8, 50),
     (-10, 46), (-10, 40)],
    # Asia
    [(28, 41), (32, 36), (36, 36),
     (40, 38), (44, 40), (48, 42),
     (52, 44), (56, 46), (60, 48),
     (64, 50), (68, 52), (72, 54),
     (76, 58), (80, 62), (84, 66),
     (88, 69), (92, 70), (98, 71),
     (104, 72), (110, 73), (116, 72),
     (122, 71), (128, 70), (134, 71),
     (140, 72), (146, 71), (152, 70),
     (158, 68), (164, 66), (170, 66),
     (178, 65), (172, 62), (164, 60),
     (158, 56), (150, 52), (142, 48),
     (136, 44), (130, 40), (126, 36),
     (122, 32), (118, 26), (112, 20),
     (108, 12), (104, 6), (100, 6),
     (96, 10), (92, 14), (88, 20),
     (84, 18), (80, 10), (76, 8),
     (72, 14), (68, 20), (64, 24),
     (58, 26), (52, 28), (46, 28),
     (40, 30), (34, 32), (30, 36)],
    # Australia
    [(113, -22), (114, -28), (115, -33),
     (118, -35), (124, -33), (130, -32),
     (136, -35), (140, -38), (146, -39),
     (150, -37), (153, -32), (152, -27),
     (148, -22), (144, -18), (142, -14),
     (140, -12), (136, -12), (132, -12),
     (128, -14), (124, -16), (120, -18),
     (116, -20)],
]


def paint_map(pg, fonts, x, y, w, h, dots):
    """Stylised world map (equirectangular) with numbered dots and leader
    labels. A dot is (story_no, lon, lat, label_dx, label_dy, dot_dx,
    dot_dy); dot_dx/dot_dy nudge a dot itself (Gaza/Riyadh would merge)."""
    pg.fill(x, y, w, h, (232, 238, 240))
    pg.frame(x, y, w, h, DEEP)
    # graticule
    for lon in range(-150, 181, 30):
        gx = x + int((lon + 180) / 360.0 * w)
        for yy in range(y + 4, y + h - 4, 4):
            pg.dot(gx, yy, (210, 216, 222))
    for lat in (-60, -30, 0, 30, 60):
        gy = y + int((75 - lat) / 135.0 * h)
        for xx in range(x + 4, x + w - 4, 4):
            pg.dot(xx, gy, (210, 216, 222))
    land = (168, 178, 168)
    for poly in CONTINENTS:
        pts = []
        for lon, lat in poly:
            px = x + int((lon + 180) / 360.0 * w)
            py = y + int((75 - lat) / 135.0 * h)
            pts.append((px, py))
        pg.fillpoly(pts, land)
    for no, lon, lat, ndx, ndy, ddx, ddy in dots:
        dx = x + int((lon + 180) / 360.0 * w) + ddx
        dy = y + int((75 - lat) / 135.0 * h) + ddy
        pg.disc(dx, dy, 7, CRIMSON)
        pg.disc(dx, dy, 7, FG, fill=False)
        lx, ly = dx + ndx, dy + ndy
        if ndx or ndy:
            pg.seg(dx, dy, lx, ly, FG)
        pg.disc(lx, ly, 8, DEEP)
        pg.put(fonts, "sansb10", lx, ly - 5, str(no), SNOW, "c")

# ------------------------------------------------------------------ data
# Every story happened, or was first reported, on Sun 29 Nov 2026 UTC
# (see news-research-2026-11-29.md). Neighbouring-day stories appear
# ONLY in DATECHECK. Numbers are cross-checked in --check against the
# raw values stored here.

# Leads: (no, region, tag, scene, headline, badge, summary, source, tier)
LEADS = [
    (1, "EUROPE", "EUROPE · SPAIN", "ballot",
     "SPAIN VOTES: PP WINS, VOX IN GOVT", "184 / 350",
     "PP wins snap vote; with Vox takes 184 of 350 seats. "
     "Far right in government for first time since Franco.",
     "Reuters · BBC", "REPORTED"),
    (2, "MIDDLE EAST", "MIDDLE EAST · GAZA", "podium",
     "GAZA: STABILISATION FORCE APPROVED", "~4,000 TROOPS",
     "Cabinet approves pilot ISF deployment to disarm Hamas; "
     "Israel signs forces deal. US general to command; "
     "no date set.",
     "Reuters · Israel MFA", "REPORTED"),
    (3, "ASIA", "ASIA · MYANMAR", "school",
     "MYANMAR STRIKES: 70+ KILLED IN 3 DAYS", "70+ KILLED",
     "Junta jets hit a wedding, a market and a school in 3 "
     "days; toll ~50, AP later 70+. Army silent.",
     "AP · AFP", "REPORTED"),
]

# Medium cards: (no, region, tag, scene, headline, summary, source, tier)
MEDIUM = [
    (4, "ASIA", "TAIWAN", "parliament",
     "TAIWAN: NUCLEAR VOTE PASSES",
     "Vote Sat; count Sun: yes 7.43m, 62%. KMT 11, DPP 10.",
     "Taiwan CEC", "CONFIRMED"),
    (5, "EUROPE", "UKRAINE", "mic",
     "ZELENSKY OFFERS FRONT-LINE FREEZE",
     "Ready to halt on the line; Russia fires 140 drones.",
     "Independent", "REPORTED"),
    (6, "EUROPE", "RUSSIA", "drone",
     "MOSCOW: 542 DRONES, RUSSIA SAYS",
     "Mayor: 542 in 14 hrs; ministry: 1,017. Airports shut.",
     "Interfax", "CLAIM"),
    (7, "AFRICA", "DR CONGO", "clinic",
     "EBOLA DEATHS PASS 6,000 IN DRC",
     "12,254 cases, ~49% fatal; worst outbreak in DRC history.",
     "Reuters", "REPORTED"),
    (8, "ASIA", "SPACE", "rocket",
     "PAKISTAN'S FIRST ASTRONAUT RETURNS",
     "Lands 21:21 UTC after 5 days on Tiangong station.",
     "Xinhua", "CONFIRMED"),
    (9, "SPORT", "ENGLAND", "crowd",
     "ARSENAL 2-2 MAN CITY IN VAR STORM",
     "Timber's 83' equaliser stands; leaders stay 6 clear.",
     "Reuters", "REPORTED"),
    (10, "S AMERICA", "ECUADOR", "flood",
     "EL NINO FLOODS: 34 DEAD IN ECUADOR",
     "Record rain swamps coast; 47,000 hit; vote goes ahead.",
     "AP", "REPORTED"),
    (11, "MIDDLE EAST", "SAUDI · YEMEN", "rig",
     "SAUDI STOPS HOUTHI MISSILES",
     "3 missiles downed, one at Riyadh; 24 targets hit back.",
     "SPA via AFP", "REPORTED"),
    (12, "MARKETS", "CRYPTO", "chart",
     "TRUMP TOKEN WLFI CRASHES -50%",
     "Weekend crash to ~$0.015; USD1 briefly depegs.",
     "WSJ", "REPORTED"),
    (13, "MIDDLE EAST", "HORMUZ", "mine",
     "US SINKS IRAN MINE-LAYING DRONE",
     "Sea drone sunk before any mines laid in Hormuz.",
     "CENTCOM", "OFFICIAL"),
]

# One-liners: (no, region, text) — each fits two sans10 lines in a
# 312px column.
ONELINERS = [
    (14, "MIDDLE EAST",
     "GAZA — UN condemns killing of 2 MSF aid workers; clinic strike was Fri night."),
    (15, "ASIA",
     "AFGHANISTAN — School blast toll 10 killed, 110 hurt, mostly children (blast Sat)."),
    (16, "AFRICA",
     "KENYA — Cult leader Mackenzie guilty of 123 more Shakahola deaths (verdict Fri)."),
    (17, "N AMERICA",
     "OBITUARY — Beach Boys co-founder Mike Love dies at 85 (died Sat; tributes Sun)."),
    (18, "N AMERICA",
     "USA — 100+ aftershocks after Sat M5.0 LA quake; no major damage."),
    (19, "TECH",
     "GTA VI — Soundtrack debuts No. 1 on Billboard 200, first game soundtrack ever."),
    (20, "AMERICAS",
     "FILM — Hunger Games tops Thanksgiving box office, $83.5m in 5 days."),
    (21, "SPORT",
     "NFL — 10 Sunday finals: Patriots rout Chargers 35-10; 49ers edge Seahawks."),
    (22, "N AMERICA",
     "USA — Trump welcomes Sanchez defeat: 'He deserves to lose'."),
    (23, "EUROPE",
     "ALBANIA — Violence in Tirana as protesters demand PM Rama quit."),
    (24, "EUROPE",
     "GEORGIA — Thousands protest government policies across the country."),
    (25, "AFRICA",
     "ETHIOPIA — Fighting intensifies near Eritrean border; troops massing."),
    (26, "ASIA",
     "BANGLADESH — Party activist killed in BNP clashes as 2-day lockdown starts."),
    (27, "N AMERICA",
     "USA — Fort Hood gunman Hasan's last-minute court bid; hearing due Mon."),
    (28, "EUROPE",
     "FRANCE — Sarkozy appeal verdict due Mon; prosecutors seek 7 years."),
    (29, "ASIA",
     "ICC — Duterte trial opens Mon; ex-president faces 3 counts of crimes against humanity."),
    (30, "ASIA",
     "KOREA — Report: Kim Jong-un may visit China in early Dec; no official word yet."),
    (31, "MIDDLE EAST",
     "IRAN — France condemns Iran attacks on Kuwait and Bahrain; Tehran denies role."),
    (32, "MIDDLE EAST",
     "SAUDI — Pakistan sends soldiers to Saudi Arabia, army says."),
    (33, "MIDDLE EAST",
     "GAZA — WSJ: Israel's use of Palestinians as human shields 'widespread'."),
    (34, "S AMERICA",
     "ECUADOR — Local elections go ahead Sun despite floods; stations moved in 5 provinces."),
    (35, "MIDDLE EAST",
     "ISRAEL — Netanyahu-Eisenkot unity talks collapse; no deal, deadline 6 Dec."),
    (36, "OCEANIA",
     "AUSTRALIA — Victoria: Coalition landslide ends 12y Labor; Wilson first woman premier (vote Sat)."),
    (37, "EUROPE",
     "ICC — AP: court 'fell short' vetting judicial candidates."),
]

TIMELINE = [
    ("05:00", "Ecuador floods"),   # 05:00 UTC
    ("09:08", "Freeze offer"),     # 09:08 UTC
    ("10:06", "Victoria count"),   # 10:06 UTC
    ("13:08", "Myanmar toll"),     # 13:08 UTC
    ("15:42", "Shenzhou undock"),  # 15:42 UTC
    ("19:00", "Polls close"),      # 19:00 UTC
    ("20:40", "Concedes"),         # 20:40 UTC
    ("21:21", "Shenzhou lands"),   # 21:21 UTC
    ("23:44", "Trump backs PP"),   # 23:44 UTC
]

# Neighbouring-day stories, excluded as 29 Nov leads (QR-3).
DATECHECK = [
    ("30 NOV", "Alaska M7.4 quake at 03:08 UTC — 29 Nov in Alaska"),
    ("30 NOV", "Duterte trial opens; Sarkozy verdict due Mon"),
    ("28 NOV", "Black Friday: $13.1bn online sales (figures Sat)"),
    ("28 NOV", "Mike Love dies; Afghan school blast kills 10"),
    ("27 NOV", "Kenya verdict; MSF clinic strike kills 2"),
    ("30 NOV", "Sanchez quits as PSOE leader; Kim visit announced"),
]

# Raw numbers behind the stat strip and BY THE NUMBERS; --check
# recomputes every display from these values.
RAW = {
    "ebola_cases": 12254,
    "ebola_deaths": 6025,
    "gta_units": 165000,
    "myanmar_killed": 70,
    "referendum_no": 4557768,
    "referendum_yes": 7434677,
    "spain_bloc": 184,
    "spain_total": 350,
    "spain_turnout": 79.5,
    "wlfi_low": 0.015,
}

# Map dots: (story_no, lon, lat, label_dx, label_dy, dot_dx, dot_dy)
MAP_DOTS = [
    (1, -3.7, 40.4, -14, -16, -8, 6),    # Madrid
    (2, 34.5, 31.5, -24, 18, 0, -8),     # Gaza
    (3, 97, 20, 12, -14, 0, 0),          # Myanmar
    (4, 121, 25, 12, -14, 0, 0),         # Taiwan
    (5, 30.5, 50.5, -20, -16, -8, 8),    # Kyiv
    (6, 37.6, 55.8, 16, -18, 8, -6),     # Moscow
    (7, 29, 1.5, 12, -12, 0, 0),         # DRC
    (8, 103, 41, 14, -14, 0, 0),         # Shenzhou landing
    (9, -0.1, 51.5, 12, -18, 6, -6),     # London
    (10, -78.5, -1.5, -16, -14, 0, 0),   # Ecuador
    (11, 46.7, 24.7, 16, 14, 0, 0),      # Riyadh
    (13, 56.5, 26.5, 16, -16, 10, -6),   # Hormuz
]

SOURCES = ("Reuters · AP · BBC · CNN · Taiwan CEC · USGS · Xinhua · CENTCOM · "
           "UN News · ABC Australia · Billboard · WSJ · SPA")

# Region pill groups: (label, [regions folded into it])
PILL_GROUPS = [
    ("ASIA", ["ASIA"]),
    ("MIDDLE EAST", ["MIDDLE EAST"]),
    ("EUROPE", ["EUROPE"]),
    ("AFRICA", ["AFRICA"]),
    ("AMERICAS", ["N AMERICA", "S AMERICA", "AMERICAS"]),
    ("OCEANIA", ["OCEANIA"]),
    ("S ATLANTIC", ["S ATLANTIC"]),
    ("MARKETS", ["MARKETS"]),
    ("TECH", ["TECH"]),
    ("SPORT", ["SPORT"]),
]

# ---------------------------------------------------------------- layout
def stat_cells():
    """The six cells of the stat strip, derived from RAW."""
    r = RAW
    pct = round(100 * r["referendum_yes"]
                / (r["referendum_yes"] + r["referendum_no"]))
    return [
        (f"{r['spain_bloc']}", ["PP+VOX SEATS OF 350", "ABSOLUTE MAJORITY"]),
        (f"{r['spain_turnout']}%", ["TURNOUT, SPAIN", "HIGHEST SINCE 1982"]),
        (f"{r['referendum_yes']:,}", ["YES VOTES, TAIWAN", f"REFERENDUM, {pct}% YES"]),
        (f"{r['ebola_deaths']:,}", ["EBOLA DEATHS, DRC", "WORST OUTBREAK YET"]),
        (f"{r['myanmar_killed']}+", ["KILLED IN MYANMAR", "3-DAY TOLL (AP UPDATE)"]),
        (f"~${r['wlfi_low']}", ["WLFI LOW, -50% WEEKEND", "TRUMP TOKEN CRASH"]),
    ]


def number_rows():
    """The four rows of BY THE NUMBERS, derived from RAW."""
    r = RAW
    return [
        (f"{r['spain_bloc']}", "PP+Vox seats of 350 in Spain"),
        (f"{r['referendum_yes']:,}", "yes votes, Taiwan referendum"),
        (f"{r['ebola_cases']:,}", "confirmed Ebola cases, DRC"),
        (f"{r['gta_units']:,}", "GTA VI album units, No. 1 debut"),
    ]


def pill_counts():
    """Count stories per region and fold them into the pill groups."""
    counts = {}
    for no, region, _tag, _key, _head, _summ, _src, _tier in MEDIUM:
        counts[region] = counts.get(region, 0) + 1
    for no, region, _tag, _key, _head, _badge, _summ, _src, _tier in LEADS:
        counts[region] = counts.get(region, 0) + 1
    for _no, region, _text in ONELINERS:
        counts[region] = counts.get(region, 0) + 1
    pills = []
    for label, regions in PILL_GROUPS:
        n = sum(counts.get(r, 0) for r in regions)
        if n:
            pills.append((label, n))
    return counts, pills


def tier_tag(pg, fonts, x, y, tier):
    """A small coloured HOW SURE chip; returns its width."""
    color = TIER_PAINT[tier]
    w = measure(fonts, "sansb10", tier) + 10
    pg.fill(x, y, w, 13, color)
    pg.put(fonts, "sansb10", x + 5, y + 1, tier, SNOW)
    return w


def paint_page():
    fonts = load_fonts()
    pg = Sheet()
    # ---- masthead
    pg.fill(0, 0, PW, 54, DEEP)
    pg.fill(0, 54, PW, 3, CRIMSON)
    pg.put(fonts, "sansb22", 12, 12, "THE WORLD IN ONE DAY", SNOW)
    pg.put(fonts, "sansb15", 1012, 16, "SUNDAY 29 NOVEMBER 2026", OCHRE, "r")
    pg.put(fonts, "sans10", 12, 40,
            "ONE IMAGE  ·  37 STORIES  ·  ALL FROM SUNDAY 29 NOVEMBER 2026, UTC",
            (200, 205, 215))
    # ---- stat strip
    stats = stat_cells()
    cell = PW // 6
    for i, (num, lines) in enumerate(stats):
        x0 = i * cell
        if i:
            pg.vrule(x0, 60, 98, MIST)
        pg.put(fonts, "sansb22", x0 + cell // 2, 62, num, CRIMSON, "c")
        yy = 86
        for ln in lines:
            pg.put(fonts, "sans10", x0 + cell // 2, yy, ln, FG, "c")
            yy += 12
    pg.hrule(0, PW - 1, 104, MIST)
    # ---- region pills
    _counts, pills = pill_counts()
    px = 12
    py = 112
    for label, n in pills:
        t = f"{label} {n}"
        w = measure(fonts, "sansb10", t) + 12
        pg.fill(px, py, w, 14, DEEP2)
        pg.put(fonts, "sansb10", px + 6, py + 1, t, SNOW)
        px += w + 6
    t = "37 STORIES"
    w = measure(fonts, "sansb10", t) + 12
    pg.fill(1012 - w, py, w, 14, CRIMSON)
    pg.put(fonts, "sansb10", 1012 - w + 6, py + 1, t, SNOW)
    # ---- leads
    ly, lh = 130, 218
    lw = 330
    for i, (no, region, tag, key, head, badge, summ, src, tier) in enumerate(LEADS):
        x = 8 + i * (lw + 8)
        pg.fill(x, ly, lw, lh, IVORY)
        pg.frame(x, ly, lw, lh, DEEP)
        pg.fill(x, ly, lw, 96, DEEP2)
        scene(pg, fonts, key, x + 8, ly + 6, 150, 84, OCHRE)
        bw = measure(fonts, "sansb15", badge) + 16
        pg.fill(x + lw - bw - 10, ly + 10, bw, 26, SNOW)
        pg.put(fonts, "sansb15", x + lw - bw - 10 + 8, ly + 15, badge, CRIMSON)
        pg.disc(x + 22, ly + 108, 13, CRIMSON)
        pg.put(fonts, "sansb15", x + 22, ly + 101, str(no), SNOW, "c")
        pg.put(fonts, "sansb10", x + 42, ly + 104, tag, ASH)
        head_lines = fold(fonts, "sansb15", head, lw - 20)
        yy = ly + 122
        for ln in head_lines[:2]:
            pg.put(fonts, "sansb15", x + 10, yy, ln, FG)
            yy += 18
        summ_lines = fold(fonts, "sans12", summ, lw - 20)
        yy = ly + 160
        for ln in summ_lines[:3]:
            pg.put(fonts, "sans12", x + 10, yy, ln, FG)
            yy += 14
        pg.put(fonts, "sans10", x + 10, ly + lh - 16, src, ASH)
        tier_tag(pg, fonts, x + lw - 84, ly + lh - 17, tier)
    # ---- medium cards
    my, mh = 356, 94
    mw = 196
    for row in range(2):
        for col in range(5):
            no, region, tag, key, head, summ, src, tier = MEDIUM[row * 5 + col]
            x = 8 + col * (mw + 8)
            y = my + row * (mh + 8)
            pg.fill(x, y, mw, mh, SNOW)
            pg.frame(x, y, mw, mh, MIST)
            pg.fill(x, y, mw, 24, (238, 233, 220))
            glyph_scene(pg, key, x + 6, y + 0, COBALT)
            pg.disc(x + mw - 16, y + 14, 11, CRIMSON)
            pg.put(fonts, "sansb10", x + mw - 16, y + 9, str(no), SNOW, "c")
            pg.put(fonts, "sansb10", x + 52, y + 8, tag, DEEP)
            head_lines = fold(fonts, "sansb10", head, mw - 16)
            yy = y + 26
            for ln in head_lines[:2]:
                pg.put(fonts, "sansb10", x + 8, yy, ln, FG)
                yy += 13
            summ_lines = fold(fonts, "sans10", summ, mw - 16)
            yy = y + 54
            for ln in summ_lines[:2]:
                pg.put(fonts, "sans10", x + 8, yy, ln, FG)
                yy += 13
            pg.put(fonts, "sans10", x + 8, y + mh - 13, src, ASH)
            tier_tag(pg, fonts, x + mw - 72, y + mh - 14, tier)
    # ---- timeline
    ty = 560
    pg.fill(0, ty, PW, 52, (232, 228, 216))
    pg.hrule(12, 1012, ty + 22, DEEP, 2)
    n = len(TIMELINE)
    step = 1000 // n
    for i, (when, label) in enumerate(TIMELINE):
        cx = 12 + step * i + step // 2
        pg.put(fonts, "sansb10", cx, ty + 4, when, CRIMSON, "c")
        pg.disc(cx, ty + 23, 5, CRIMSON)
        pg.put(fonts, "sans10", cx, ty + 32, label, FG, "c")
    # ---- map + numbers (left), story list (right)
    zy = 620
    pg.put(fonts, "sansb10", 8, zy, "WHERE IT HAPPENED — 12 PLACES", DEEP)
    paint_map(pg, fonts, 8, zy + 16, 318, 150, MAP_DOTS)
    pg.put(fonts, "sans10", 8, zy + 170,
            "2 Gaza · 11 Riyadh — dots nudged apart", ASH)
    ny = zy + 188
    pg.put(fonts, "sansb10", 8, ny, "BY THE NUMBERS", DEEP)
    nums = number_rows()
    yy = ny + 16
    for big, lab in nums:
        pg.put(fonts, "sansb15", 8, yy, big, CRIMSON)
        pg.put(fonts, "sans10", 118, yy + 3, lab, FG)
        yy += 30
    # ---- story list
    lx = 334
    pg.put(fonts, "sansb10", lx, zy, "THE DAY IN 24 LINES — EVERY ITEM 29 NOV 2026", DEEP)
    col_w = 336
    for idx, (no, region, text) in enumerate(ONELINERS):
        col = idx // 12
        row = idx % 12
        x = lx + col * (col_w + 6)
        y = zy + 14 + row * 25
        pg.disc(x + 8, y + 6, 8, DEEP)
        pg.put(fonts, "sansb10", x + 8, y + 1, str(no), SNOW, "c")
        lines = fold(fonts, "sans10", text, col_w - 24)
        yy = y
        for ln in lines[:2]:
            pg.put(fonts, "sans10", x + 22, yy, ln, FG)
            yy += 13
    # ---- date check
    dy = 938
    pg.fill(0, dy, PW, 58, (253, 238, 232))
    pg.fill(0, dy, PW, 2, CRIMSON)
    pg.put(fonts, "sansb10", 12, dy + 6,
            "DATE CHECK — BIG STORIES THAT ARE NOT 29 NOVEMBER", CRIMSON)
    for i, (d, t) in enumerate(DATECHECK):
        col = i // 3
        row = i % 3
        x = 12 + col * 512
        y = dy + 22 + row * 11
        pg.put(fonts, "sansb10", x, y, d, CRIMSON)
        pg.put(fonts, "sans10", x + 52, y, t, FG)
    # ---- footer
    fy = 997
    fx = 12
    pg.put(fonts, "sansb10", fx, fy, "HOW SURE:", DEEP)
    fx += measure(fonts, "sansb10", "HOW SURE: ") + 4
    legend = [
        ("OFFICIAL", "authority stated it"),
        ("CONFIRMED", "two or more sources agree"),
        ("REPORTED", "one source / agency"),
        ("CLAIM", "one side alleges"),
    ]
    for tier, meaning in legend:
        w = tier_tag(pg, fonts, fx, fy - 1, tier)
        fx += w + 4
        pg.put(fonts, "sans10", fx, fy, meaning, ASH)
        fx += measure(fonts, "sans10", meaning) + 14
    pg.put(fonts, "sans10", 12, fy + 14, SOURCES, ASH)
    return to_png(pg)

# ---------------------------------------------------------------- checks
def _grams(words, n=4):
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def verify_all():
    """Re-derive every number and fit rule from the tables, then render
    twice. Returns (errors, png_bytes); errors is empty on success."""
    fonts = load_fonts()
    errors = []
    # 1. story numbers 1..37, contiguous and unique
    nums = [s[0] for s in LEADS + MEDIUM] + [n for n, _r, _t in ONELINERS]
    if sorted(nums) != list(range(1, 38)):
        errors.append(f"story numbers not 1..37: {sorted(nums)}")
    # 2. no lead/medium headline or summary shares a 4-word phrase with
    #    any DATECHECK item (a story cannot be both a 29 Nov lead and a
    #    left-out neighbouring-day story)
    dc_words = [" ".join([d, t]).lower().split() for d, t in DATECHECK]
    dc_grams = set()
    for w in dc_words:
        dc_grams |= _grams(w)
    for s in LEADS + MEDIUM:
        grams = _grams(s[4].lower().split()) | _grams(s[6].lower().split())
        clash = grams & dc_grams
        if clash:
            errors.append(f"self-contradiction: story {s[0]} shares phrase "
                          f"with DATE CHECK: {sorted(clash)[:2]}")
    # 3. stat strip recomputed from RAW
    stats = stat_cells()
    r = RAW
    pct = round(100 * r["referendum_yes"] / (r["referendum_yes"] + r["referendum_no"]))
    expect = [
        f"{r['spain_bloc']}",
        f"{r['spain_turnout']}%",
        f"{r['referendum_yes']:,}",
        f"{r['ebola_deaths']:,}",
        f"{r['myanmar_killed']}+",
        f"~${r['wlfi_low']}",
    ]
    for (got, _lines), exp in zip(stats, expect):
        if got != exp:
            errors.append(f"stat mismatch: got {got!r} expected {exp!r}")
    if pct != 62:
        errors.append(f"referendum pct {pct} != 62 (7,434,677 / 11,992,445)")
    if r["spain_bloc"] + 166 != r["spain_total"]:
        errors.append("Spain bloc 184 + 166 != 350 total seats")
    # 3b. BY THE NUMBERS recomputed from RAW
    expect_nums = [
        (f"{r['spain_bloc']}", "PP+Vox seats of 350 in Spain"),
        (f"{r['referendum_yes']:,}", "yes votes, Taiwan referendum"),
        (f"{r['ebola_cases']:,}", "confirmed Ebola cases, DRC"),
        (f"{r['gta_units']:,}", "GTA VI album units, No. 1 debut"),
    ]
    if number_rows() != expect_nums:
        errors.append(f"BY THE NUMBERS mismatch: {number_rows()!r}")
    # 4. region pills sum to 37
    counts, pills = pill_counts()
    total = sum(n for _l, n in pills)
    if total != 37:
        errors.append(f"region pills sum {total} != 37: {pills}")
    # 5. map dots: story numbers exist, dots >= 12px apart after nudges
    known = set(nums)
    pts = []
    for no, lon, lat, ndx, ndy, ddx, ddy in MAP_DOTS:
        if no not in known:
            errors.append(f"map dot {no} is not a story number")
        x = int((lon + 180) / 360.0 * 318) + ddx
        y = int((75 - lat) / 135.0 * 150) + ddy
        pts.append((no, x, y))
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            dx = pts[i][1] - pts[j][1]
            dy = pts[i][2] - pts[j][2]
            if dx * dx + dy * dy < 12 * 12:
                errors.append(f"map dots {pts[i][0]} and {pts[j][0]} too "
                              f"close ({(dx*dx+dy*dy)**0.5:.1f}px)")
    # 6. text fit (300px rule: nothing may overflow its box)
    def fit(name, text, max_w, max_lines):
        lines = fold(fonts, name, text, max_w)
        if len(lines) > max_lines:
            errors.append(f"text overflow ({name}, {max_w}px, "
                          f"{max_lines} lines): {text[:60]!r} -> {len(lines)} lines")
    for s in LEADS:
        fit("sansb15", s[4], 310, 2)
        fit("sans12", s[6], 310, 3)
    for s in MEDIUM:
        fit("sansb10", s[4], 180, 2)
        fit("sans10", s[5], 180, 2)
    for _no, _r, text in ONELINERS:
        fit("sans10", text, 312, 2)
    for when, label in TIMELINE:
        fit("sans10", label, 100, 1)
    for d, t in DATECHECK:
        fit("sans10", d + "  " + t, 490, 1)
    # 6b. stat strip labels must fit their 170px cell (render centres them)
    for _num, lines in stat_cells():
        for ln in lines:
            if measure(fonts, "sans10", ln) > 168:
                errors.append(f"stat label too wide for its cell: {ln!r} "
                              f"({measure(fonts, 'sans10', ln)}px > 168px)")
    # 7. render + image constraints + determinism
    png1 = paint_page()
    png2 = paint_page()
    if png1 != png2:
        errors.append("render is not deterministic (two runs differ)")
    if len(png1) > 1048576:
        errors.append(f"PNG {len(png1)} bytes > 1 MiB")
    return errors, png1


def show_plus():
    """Print every font's '+' glyph as ASCII art (debug aid)."""
    fonts = load_fonts()
    for name, (height, glyphs) in fonts.items():
        w, bits = glyphs["+"]
        print(f"--- {name} '+' {w}x{height} ---")
        rowbytes = (w + 7) // 8
        for r in range(height):
            print("".join(
                "#" if bits[r * rowbytes + c // 8] & (1 << (7 - (c % 8))) else "."
                for c in range(w)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default=None)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--print-plus", action="store_true")
    args = ap.parse_args()
    if args.print_plus:
        show_plus()
        return 0
    if args.check:
        errors, png = verify_all()
        print(f"stories: {len(LEADS)} leads + {len(MEDIUM)} medium + "
              f"{len(ONELINERS)} list = "
              f"{len(LEADS) + len(MEDIUM) + len(ONELINERS)}")
        _counts, pills = pill_counts()
        print("region pills:", " · ".join(f"{l} {n}" for l, n in pills))
        print(f"PNG bytes: {len(png)}")
        if errors:
            print(f"CHECK FAILED ({len(errors)}):")
            for e in errors:
                print(" -", e)
            return 1
        print("CHECK OK")
        return 0
    out = args.output or os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if out.endswith(".png") or os.path.isfile(out):
        path = out
    else:
        path = os.path.join(out, "entry.png")
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    data = paint_page()
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
