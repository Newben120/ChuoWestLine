"""Pictures shared by the stations: name signs, guide signs, train boards, timetables, notices, floor tiles, vending machines.

Every function takes an Atlas (lib/atlas.py) and adds pictures to it; the names are in the docstrings. Layouts follow photographs
of 2012-2023 (research/notes/stations_west.md, chapter 1). Advertisements and brands are invented.
"""
import json
import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

from lib import kit
from lib.atlas import FONTS, SCALE, box, font, text

INK = (28, 28, 30)
ORANGE = (240, 106, 28)                                                  # band of the name signs
MARK = (232, 82, 40)                                                     # JR mark on the signs
SKY = (45, 140, 205)
BROWN = (52, 44, 40)
YELLOW = (250, 178, 18)


# ---- helpers ----------------------------------------------------------------------------------------------------------

def fit(d, xy, string, kind, size, fill, anchor='mm', width=None, spacing=0.0):
    """Text that gets smaller when it would be wider than `width`."""
    if width:
        w = font(kind, size * SCALE).getlength(string) / SCALE + spacing * size * (len(string) - 1)
        size *= min(1, width / w)
    text(d, xy, string, kind, size, fill, anchor, spacing)


def upright(d, x, y, string, kind, size, fill, step=1.08):
    """Letters one below the other; y is the top."""
    for i, c in enumerate(string):
        text(d, (x, y + size * (0.5 + i * step)), c, kind, size, fill)


def frame(d, x0, y0, x1, y1, fill, wide=2):
    d.rectangle([v * SCALE for v in (x0, y0, x1, y1)], outline=fill, width=round(wide * SCALE))


def jr(d, x, y, high, fill=MARK):
    """JR mark, exact outline: one width of stroke, the J and the bowl of the R share two radii (as in the drawings of the 211 series).
    x, y: upper left corner; its width is 414/232 of `high`."""
    ro, ri, cy = 75.5, 19.5, 232 - 75.5

    def arc(cx, cy, r, a0, a1):
        return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / 40)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / 40))) for k in range(41)]
    bx = 414 - ro
    j = [(0, 91), (56, 91), *arc(56 + ri, cy, ri, 180, 90), *arc(161 - ri, cy, ri, 90, 0), (161, 0), (217, 0), *arc(217 - ro, cy, ro, 0, 90), *arc(ro, cy, ro, 90, 180)]
    r = [(161, 0), *arc(bx, ro, ro, -90, 90), (346, 2 * ro), (410, 232), (340, 232), (243, 95), *arc(bx, ro, ri, 90, -90), (161, 56)]
    k = high / 232
    for q in (j, r):
        d.polygon([((x + a * k) * SCALE, (y + b * k) * SCALE) for a, b in q], fill=fill)


_led = {}


def led(d, x, y, string, colour, dot, high=16, dim=None):
    """Text in lamps: `dot` pixels from lamp to lamp, `high` lamps tall. @returns width in pixels"""
    key = (string, high)
    if key not in _led:
        f = ImageFont.truetype('/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf', high)
        w = max(1, round(f.getlength(string)))
        im = Image.new('L', (w, high), 0)
        ImageDraw.Draw(im).text((0, high / 2), string, font=f, fill=255, anchor='lm')
        _led[key] = im
    im = _led[key]
    r = dot * 0.46 * SCALE
    for j in range(im.height):
        for i in range(im.width):
            if im.getpixel((i, j)) > 110:
                cx, cy = (x + (i + 0.5) * dot) * SCALE, (y + (j + 0.5) * dot) * SCALE
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour)
    return im.width * dot


# ---- signs ------------------------------------------------------------------------------------------------------------

def name_signs(atlas, kana, kanji, roman, place, back, ahead, number, city=False, w=760, key='name'):
    """`name+`: read when looking to the left of the line (Nakatsugawa on the reader's right); `name-`: the other face.
    back, ahead: (kana, roman) of the neighbours toward Nagoya and Nakatsugawa. w : h = 2.30 : 1 (about 1.55 x 0.675 m)."""
    h = round(w / 2.30)
    k = w / 900

    def paint(left, right):
        def go(d, *_):
            box(d, 0, 0, w, h, (247, 247, 244))
            jr(d, 38 * k, 34 * k, 40 * k)
            text(d, (74 * k, 88 * k), 'JR東海', 'bold', 17 * k, MARK)
            fit(d, (420 * k, 84 * k), kana, 'bold', 104 * k, INK, width=560 * k, spacing=0.14 if len(kana) < 5 else 0.02)
            text(d, (420 * k, 176 * k), kanji, 'bold', 50 * k, INK, spacing=0.75 if len(kanji) == 2 else 0.45)
            box(d, 0, 212 * k, w, 262 * k, ORANGE)
            text(d, (420 * k, 236 * k), roman, 'gothic', 38 * k, (255, 255, 255))
            for (a, b), x, side in ((left, 40, 'l'), (right, 862, 'r')):
                fit(d, (x * k, 304 * k), a, 'bold', 42 * k, INK, side + 'm', 250 * k)
                fit(d, (x * k, 350 * k), b, 'gothic', 30 * k, INK, side + 'm', 220 * k)
            text(d, (450 * k, 318 * k), f'（{place}）', 'gothic', 31 * k, INK)
            if number:
                x, y, s = 742 * k, 78 * k, 96 * k
                box(d, x, y, x + s, y + s * 1.18, SKY)
                box(d, x + 5 * k, y + 40 * k, x + s - 5 * k, y + s * 1.18 - 5 * k, (250, 250, 250))
                text(d, (x + s / 2, y + 21 * k), 'CF', 'bold', 33 * k, (255, 255, 255))
                text(d, (x + s / 2, y + 76 * k), number, 'bold', 62 * k, INK)
            if city:
                x, y = 808 * k, 18 * k
                frame(d, x, y, x + 52 * k, y + 52 * k, INK, 2.6 * k)
                text(d, (x + 26 * k, y + 25 * k), '名', 'gothic', 41 * k, INK)
        return go
    atlas.draw(f'{key}+', w, h, paint(back, ahead))
    atlas.draw(f'{key}-', w, h, paint(ahead, back))


def number_box(d, x, y, s, n, ink=INK, back=(255, 255, 255)):
    box(d, x, y, x + s, y + s, ink, s * 0.08)
    box(d, x + s * 0.05, y + s * 0.05, x + s * 0.95, y + s * 0.95, back, s * 0.05)
    text(d, (x + s / 2, y + s * 0.49), str(n), 'bold', s * 0.82, ink)


TAJIMI = ('多治見・中津川', 'for Tajimi, Nakatsugawa')
NAGOYA = ('名古屋', 'for Nagoya')


def way_sign(atlas, key, left=None, right=None, w=900, h=116):
    """Lit white board that hangs: left, right = (number, (place, roman)), either may be missing."""
    def go(d, *_):
        box(d, 0, 0, w, h, (246, 245, 238))
        s = h * 0.62
        if left:
            number_box(d, h * 0.22, h * 0.19, s, left[0])
            f = font('gothic', h * 0.33 * SCALE)
            text(d, (h * 1.05, h * 0.37), left[1][0], 'gothic', h * 0.33, INK, 'lm')
            text(d, (h * 1.05 + f.getlength(left[1][0]) / SCALE + h * 0.1, h * 0.41), '方面', 'gothic', h * 0.21, INK, 'lm')
            text(d, (h * 1.05, h * 0.72), left[1][1], 'gothic', h * 0.21, INK, 'lm')
        if right:
            x = w - h * 0.22 - s
            number_box(d, x, h * 0.19, s, right[0])
            text(d, (x - h * 0.18, h * 0.41), '方面', 'gothic', h * 0.21, INK, 'rm')
            text(d, (x - h * 0.68, h * 0.37), right[1][0], 'gothic', h * 0.33, INK, 'rm')
            text(d, (x - h * 0.18, h * 0.72), right[1][1], 'gothic', h * 0.21, INK, 'rm')
    atlas.draw(key, w, h, go)


def _arrow(d, x, y, s, turn, fill):
    """Arrow in a square of `s`, turned clockwise from pointing up."""
    q = [(0, -0.46), (0.40, -0.04), (0.27, 0.08), (0.075, -0.13), (0.075, 0.46), (-0.075, 0.46), (-0.075, -0.13), (-0.27, 0.08), (-0.40, -0.04)]
    a = math.radians(turn)
    d.polygon([((x + (u * math.cos(a) - v * math.sin(a)) * s) * SCALE, (y + (u * math.sin(a) + v * math.cos(a)) * s) * SCALE) for u, v in q], fill=fill)


def exit_sign(atlas, key, parts, w=900, h=116):
    """parts: [(from, to, 'yellow' or 'white', arrow in degrees or None, japanese, english)], from and to as shares of the width."""
    def go(d, *_):
        for a, b, tone, arrow, ja, en in parts:
            x0, x1 = a * w, b * w
            box(d, x0, 0, x1, h, YELLOW if tone == 'yellow' else (246, 245, 238))
            x = x0 + h * 0.28
            if arrow is not None:
                _arrow(d, x + h * 0.28, h * 0.5, h * 0.62, arrow, INK)
                x += h * 0.78
            if en:
                fit(d, (x, h * 0.38), ja, 'bold', h * 0.36, INK, 'lm', x1 - x - h * 0.1)
                fit(d, (x, h * 0.74), en, 'gothic', h * 0.22, INK, 'lm', x1 - x - h * 0.1)
            else:
                fit(d, (x, h * 0.5), ja, 'bold', h * 0.36, INK, 'lm', x1 - x - h * 0.1)
    atlas.draw(key, w, h, go)


def train_board(atlas, key, halves, w=960, h=190, clock=True, brown=(30, 28, 27)):
    """The boards of 2014: black, two halves with a clock of lamps between them. halves: [(number, [(type, time, to, cars), ...], running text or None), ...]"""
    def go(d, *_):
        box(d, 0, 0, w, h, brown)
        gap = h * 0.62 if clock else h * 0.1
        wide = (w - gap) / 2 if len(halves) > 1 else w
        for i, (n, trains, note) in enumerate(halves):
            x = i * (wide + gap)
            box(d, x + 8, h * 0.40, x + wide - 8, h * 0.95, (12, 11, 11))
            number_box(d, x + 22, h * 0.07, h * 0.22, n, (225, 225, 220), brown)
            text(d, (x + 22 + h * 0.36, h * 0.13), '発車ご案内', 'gothic', h * 0.125, (225, 225, 220), 'lm')
            text(d, (x + 22 + h * 0.36, h * 0.255), 'Train Departures', 'gothic', h * 0.065, (200, 200, 196), 'lm')
            for u, s in ((0.08, '種別'), (0.27, '発車時刻'), (0.55, '行先'), (0.83, '両数')):
                text(d, (x + wide * u, h * 0.36), s, 'gothic', h * 0.045, (190, 190, 186), 'lm')
            dot = min((wide - 24) / 176, h * 0.25 / 16)
            for j, (kind, at, to, cars) in enumerate(trains):
                y = h * (0.42 + 0.265 * j)
                green = (70, 235, 90)
                led(d, x + 14, y, kind, (255, 70, 40) if kind in ('快速', '特急') else green, dot)
                led(d, x + 14 + dot * 44, y, at, green, dot)
                led(d, x + 14 + dot * 88, y, to, green, dot)
                led(d, x + 14 + dot * 144, y, cars, green, dot)
            if note:
                led(d, x + 14, h * 0.685, note[:11], (255, 150, 30), dot)
        if clock:
            clock_face(d, w / 2, h * 0.52, h * 0.27)
    atlas.draw(key, w, h, go)


def clock_face(d, x, y, r, hour=13, minute=24):
    amber = (255, 170, 40)
    def bar(a, r0, r1, wide):
        c, s = math.sin(a), -math.cos(a)
        d.line([((x + c * r0) * SCALE, (y + s * r0) * SCALE), ((x + c * r1) * SCALE, (y + s * r1) * SCALE)], fill=amber, width=max(1, round(wide * SCALE)))
    for i in range(12):
        a = math.radians(i * 30)
        text(d, (x + math.sin(a) * r * 0.86, y - math.cos(a) * r * 0.86), str(i or 12), 'bold', r * 0.25, amber)
    bar(math.radians(hour * 30 + minute / 2), 0, r * 0.45, r * 0.11)
    bar(math.radians(minute * 6), 0, r * 0.68, r * 0.08)


def clock(atlas, key='clock', s=150):
    """Square clock with a face of amber lamps."""
    atlas.draw(key, s, s, lambda d, *_: (box(d, 0, 0, s, s, (24, 23, 22)), clock_face(d, s / 2, s / 2, s * 0.46)))


def notices(atlas):
    """sos, mind (tall yellow), rush, nosmoking, plate1..plate4, car1..car10 (round, for the floor), lift."""
    def sos(d, w, h):
        box(d, 0, 0, w, h, (250, 250, 248))
        n = 26
        for i in range(-3, n):                                           # slanting stripes round the edge
            for y0, y1 in ((0, h * 0.075), (h * 0.925, h)):
                x = i * w / 18
                d.polygon([(q * SCALE, y * SCALE) for q, y in ((x + w * 0.02, y0), (x + w * 0.05, y0), (x + w * 0.03, y1), (x, y1))], fill=(214, 40, 40))
        for i in range(-2, 14):
            for x0, x1 in ((0, w * 0.045), (w * 0.955, w)):
                y = i * h / 10
                d.polygon([(x0 * SCALE, (y + h * 0.05) * SCALE), (x1 * SCALE, y * SCALE), (x1 * SCALE, (y + h * 0.05) * SCALE), (x0 * SCALE, (y + h * 0.1) * SCALE)], fill=(214, 40, 40))
        box(d, w * 0.045, h * 0.075, w * 0.955, h * 0.925, (250, 250, 248))
        box(d, w * 0.075, h * 0.16, w * 0.36, h * 0.84, (214, 40, 40))
        text(d, (w * 0.217, h * 0.31), 'SOS', 'bold', h * 0.2, (255, 255, 255))
        d.ellipse([w * 0.185 * SCALE, h * 0.44 * SCALE, w * 0.25 * SCALE, h * 0.56 * SCALE], fill=(255, 255, 255))
        d.polygon([(a * w * SCALE, b * h * SCALE) for a, b in ((0.205, 0.5), (0.23, 0.5), (0.23, 0.62), (0.285, 0.66), (0.28, 0.79), (0.18, 0.79), (0.16, 0.66), (0.205, 0.68))], fill=(255, 255, 255))
        text(d, (w * 0.655, h * 0.31), '非常停止', 'bold', h * 0.235, (205, 30, 32))
        text(d, (w * 0.655, h * 0.58), 'ボタン', 'bold', h * 0.235, (205, 30, 32))
        text(d, (w * 0.655, h * 0.79), 'Emergency Stop Button', 'gothic', h * 0.082, (60, 60, 60))
    atlas.draw('sos', 300, 176, sos)

    def mind(d, w, h):
        box(d, 0, 0, w, h, (248, 214, 20))
        upright(d, w * 0.66, h * 0.03, '黄色い点字ブロックの', 'bold', h * 0.079, INK, 1.12)
        upright(d, w * 0.29, h * 0.13, '内側をお通りください', 'bold', h * 0.079, INK, 1.06)
    atlas.draw('mind', 90, 440, mind)

    def rush(d, w, h):
        box(d, 0, 0, w, h, (206, 42, 44))
        box(d, w * 0.05, h * 0.018, w * 0.95, h * 0.982, (250, 250, 248))
        upright(d, w * 0.69, h * 0.05, 'かけこみ乗車は', 'bold', h * 0.105, (200, 34, 36), 1.12)
        upright(d, w * 0.29, h * 0.16, 'おやめください', 'bold', h * 0.105, INK, 1.08)
    atlas.draw('rush', 84, 330, rush)

    def smoke(d, w, h):
        box(d, 0, 0, w, h, (250, 250, 248))
        c, r = (w * 0.5, h * 0.4), w * 0.34
        q = [v * SCALE for v in (c[0] - r, c[1] - r, c[0] + r, c[1] + r)]
        box(d, w * 0.27, h * 0.385, w * 0.66, h * 0.43, INK)
        box(d, w * 0.675, h * 0.385, w * 0.72, h * 0.43, (210, 60, 40))
        d.ellipse(q, outline=(210, 36, 36), width=round(w * 0.075 * SCALE))
        a = r * 0.68
        d.line([((c[0] - a) * SCALE, (c[1] - a) * SCALE), ((c[0] + a) * SCALE, (c[1] + a) * SCALE)], fill=(210, 36, 36), width=round(w * 0.07 * SCALE))
        text(d, (w * 0.5, h * 0.80), '全面禁煙', 'bold', w * 0.2, INK)
        text(d, (w * 0.5, h * 0.92), 'No Smoking', 'gothic', w * 0.12, INK)
    atlas.draw('nosmoking', 130, 176, smoke)
    for n in range(1, 5):
        atlas.draw(f'plate{n}', 96, 96, lambda d, w, h, n=n: (box(d, 0, 0, w, h, (246, 246, 242)), text(d, (w / 2, h * 0.48), str(n), 'bold', h * 0.86, INK)))
    for n in range(1, 11):
        def car(d, w, h, n=n):
            d.ellipse([SCALE, SCALE, (w - 1) * SCALE, (h - 1) * SCALE], fill=(238, 238, 232, 255))
            text(d, (w / 2, h * 0.48), str(n), 'bold', h * (0.7 if n < 10 else 0.56), INK)
        atlas.draw(f'car{n}', 64, 64, car, (238, 238, 232, 0))


def door_numbers(atlas, last=30):
    """d1..d30: white discs on the edge slab, one for each door of the longest train."""
    for n in range(1, last + 1):
        def disc(d, w, h, n=n):
            d.ellipse([SCALE, SCALE, (w - 1) * SCALE, (h - 1) * SCALE], fill=(232, 232, 226, 255))
            text(d, (w / 2, h * 0.48), str(n), 'bold', h * (0.72 if n < 10 else 0.58), (46, 46, 48))
        atlas.draw(f'd{n}', 56, 56, disc, (232, 232, 226, 0))


def upright_name(atlas, kana, key='upright', w=96, h=520):
    """Tall name plate for columns: orange ends, kana downward, JR mark below."""
    def go(d, *_):
        box(d, 0, 0, w, h, (247, 247, 244))
        box(d, 0, 0, w, h * 0.09, ORANGE)
        box(d, 0, h * 0.91, w, h, ORANGE)
        size = min(w * 0.72, h * 0.64 / len(kana) / 1.06)
        upright(d, w / 2, h * 0.12 + (h * 0.66 - size * 1.06 * len(kana)) / 2, kana, 'bold', size, INK, 1.06)
        jr(d, w * 0.24, h * 0.825, w * 0.52 * 232 / 414)
    atlas.draw(key, w, h, go)


def poster_map(atlas, key='map', w=520, h=330, here=None):
    """Lines of the area, drawn as a scheme."""
    def go(d, *_):
        box(d, 0, 0, w, h, (250, 250, 248))
        box(d, 0, 0, w, h * 0.11, ORANGE)
        text(d, (w * 0.03, h * 0.055), '中央線（名古屋〜中津川） 停車駅のご案内', 'bold', h * 0.062, (255, 255, 255), 'lm')
        names = ['名古屋', '金山', '鶴舞', '千種', '大曽根', '新守山', '勝川', '春日井', '神領', '高蔵寺', '定光寺', '古虎渓', '多治見', '土岐市', '瑞浪', '釜戸', '武並', '恵那', '美乃坂本', '中津川']
        fast = {0, 1, 2, 3, 4, 6, 7, 9, *range(12, 20)}
        x = lambda i: w * (0.14 + 0.83 * i / 19)
        for y, tone, name, stops in ((0.27, (214, 60, 50), '特急しなの', {0, 3, 12, 17, 19}), (0.40, (230, 120, 40), 'ホームライナー', {0, 1, 2, 3, 4, 6, 7, 9, 12, 13, 14, 17, 19}), (0.53, (40, 120, 190), '快速', fast), (0.66, (70, 150, 80), '普通', set(range(20)))):
            text(d, (w * 0.015, h * y), name, 'bold', h * 0.034, tone, 'lm')
            d.line([(x(0) * SCALE, h * y * SCALE), (x(19) * SCALE, h * y * SCALE)], fill=tone, width=round(h * 0.022 * SCALE))
            for i in stops:
                r = h * 0.017
                d.ellipse([(x(i) - r) * SCALE, (h * y - r) * SCALE, (x(i) + r) * SCALE, (h * y + r) * SCALE], fill=(255, 255, 255), outline=tone, width=SCALE)
        for i, n in enumerate(names):
            if n == here:
                box(d, x(i) - h * 0.024, h * 0.71, x(i) + h * 0.024, h * 0.95, (250, 210, 40))
            upright(d, x(i), h * 0.72, n, 'gothic', min(h * 0.043, h * 0.21 / len(n)), (200, 30, 30) if n == here else INK, 1.05)
    atlas.draw(key, w, h, go)


def timetable(atlas, key, station, title, dirs, w=430, h=640):
    """Departures of a weekday from data/timetable.json, hour by hour. dirs: [('down' or 'up', heading), ...] side by side."""
    runs = json.load(open(os.path.join(kit.ROOT, 'data', 'timetable.json')))['runs']['weekday']

    def go(d, *_):
        box(d, 0, 0, w, h, (252, 252, 250))
        box(d, 0, 0, w, h * 0.062, ORANGE)
        text(d, (w * 0.03, h * 0.031), f'{title}駅 時刻表', 'bold', h * 0.034, (255, 255, 255), 'lm')
        text(d, (w * 0.97, h * 0.031), '平日', 'bold', h * 0.026, (255, 255, 255), 'rm')
        for i, (way, head) in enumerate(dirs):
            x0, wide = w * i / len(dirs), w / len(dirs)
            box(d, x0 + 3, h * 0.07, x0 + wide - 3, h * 0.105, (70, 74, 80))
            fit(d, (x0 + wide / 2, h * 0.087), head, 'bold', h * 0.022, (255, 255, 255), width=wide * 0.9)
            hours = {}
            for r in runs:
                if r['dir'] != way:
                    continue
                for name, arr, dep in ((*q, None)[:3] for q in r['at']):
                    if name == station and dep and arr != '=' and '=' not in str(arr) and '=' not in str(dep):
                        hh, mm = dep.split(':')[:2]
                        hours.setdefault(int(hh) % 24, []).append((int(mm), r['type'], r['to']))
            y0, step = h * 0.112, h * 0.868 / 20
            for k, hh in enumerate([*range(5, 24), 0]):
                y = y0 + step * k
                if k % 2 == 0:
                    box(d, x0 + 3, y, x0 + wide - 3, y + step, (236, 240, 244))
                text(d, (x0 + wide * 0.075, y + step / 2), str(hh), 'bold', step * 0.62, INK)
                for q, (mm, kind, to) in enumerate(sorted(hours.get(hh, []))[:13]):
                    x = x0 + wide * (0.16 + q * (0.83 / 13) + 0.03)
                    red = kind != '普通'
                    text(d, (x, y + step * 0.60), f'{mm:02d}', 'bold' if red else 'gothic', step * 0.44, (208, 40, 40) if red else INK)
                    text(d, (x, y + step * 0.20), to[:1], 'gothic', step * 0.22, (90, 90, 96))
        text(d, (w * 0.03, h * 0.989), '赤字は特急・快速  時刻は変更になる場合があります', 'gothic', h * 0.013, (90, 90, 90), 'lm')
    atlas.draw(key, w, h, go)


def info_poster(atlas, key='info', w=300, h=520):
    """The orange, blue and green board about service information."""
    def go(d, *_):
        box(d, 0, 0, w, h * 0.2, (236, 100, 34))
        text(d, (w * 0.36, h * 0.07), '運行情報', 'bold', h * 0.05, (255, 255, 255), 'lm')
        text(d, (w * 0.36, h * 0.13), '時刻表のご案内', 'bold', h * 0.042, (255, 255, 255), 'lm')
        box(d, w * 0.1, h * 0.04, w * 0.28, h * 0.155, (255, 255, 255), 8)
        box(d, w * 0.13, h * 0.055, w * 0.25, h * 0.1, (236, 100, 34), 3)
        for y0, y1, tone, a, b in ((0.2, 0.43, (32, 140, 200), '運行状況', '各線の運行情報をお知らせします'), (0.43, 0.65, (24, 104, 178), '遅延・運休', '最新の情報をご確認ください'), (0.65, 1.0, (56, 170, 74), '駅時刻表情報', '全ての駅の時刻表をご覧いただけます')):
            box(d, 0, h * y0, w, h * y1, tone)
            text(d, (w * 0.06, h * (y0 + 0.045)), a, 'bold', h * 0.036, (255, 255, 255), 'lm')
            text(d, (w * 0.06, h * (y0 + 0.09)), b, 'gothic', h * 0.0185, (255, 255, 255), 'lm')
            box(d, w * 0.62, h * (y0 + 0.115), w * 0.78, h * (y0 + 0.2), (250, 250, 250), 3)
            r = random.Random(a)
            for i in range(13):
                for j in range(13):
                    if r.random() < 0.5 or (i in (0, 12) and j in (0, 12)):
                        u, v, s = w * 0.63 + i * w * 0.0108, h * (y0 + 0.119) + j * h * 0.0059, w * 0.0108
                        box(d, u, v, u + s, v + s, INK)
            box(d, w * 0.1, h * (y0 + 0.115), w * 0.5, h * (y0 + 0.2), (235, 240, 244), 4)
    atlas.draw(key, w, h, go)


def leaflets(atlas):
    """bill1..bill4: small invented posters (portrait)."""
    def bill(sky, ground, title, line, seed):
        def go(d, w, h):
            for i in range(h):
                t = i / h
                box(d, 0, i, w, i + 1, tuple(round(a + (b - a) * t) for a, b in zip(sky, ground)))
            r = random.Random(seed)
            for k, tone in ((0.62, 0.72), (0.72, 0.52), (0.83, 0.36)):  # ranges of hills
                pts = [(0, h)]
                y = h * k
                for i in range(13):
                    pts.append((w * i / 12, y + h * 0.05 * math.sin(i * 0.9 + seed + k * 9) + h * 0.02 * r.random()))
                pts.append((w, h))
                d.polygon([(a * SCALE, b * SCALE) for a, b in pts], fill=tuple(round(c * tone * 0.8) for c in ground))
            fit(d, (w / 2, h * 0.16), title, 'bold', w * 0.17, (255, 255, 255), width=w * 0.88)
            fit(d, (w / 2, h * 0.28), line, 'gothic', w * 0.07, (255, 255, 255), width=w * 0.88)
            box(d, 0, h * 0.93, w, h, (250, 250, 250))
            text(d, (w * 0.5, h * 0.965), '夏の木曽路キャンペーン  7月1日〜9月30日', 'gothic', w * 0.043, INK)
        return go
    atlas.draw('bill1', 220, 310, bill((40, 130, 200), (120, 190, 120), '夏の木曽へ。', '涼しい風と、川の音。', 1))
    atlas.draw('bill2', 220, 310, bill((230, 120, 60), (250, 210, 130), '花火の夜に', 'ゆかたで出かけよう', 5))
    atlas.draw('bill3', 220, 310, bill((20, 90, 110), (90, 190, 170), '渓谷ウォーク', '駅から始まる小さな旅', 9))

    def manner(d, w, h):
        box(d, 0, 0, w, h, (250, 226, 60))
        fit(d, (w / 2, h * 0.12), 'ホームでは', 'bold', w * 0.14, INK)
        fit(d, (w / 2, h * 0.24), '歩きスマホを', 'bold', w * 0.135, (200, 36, 36))
        fit(d, (w / 2, h * 0.35), 'やめましょう', 'bold', w * 0.135, (200, 36, 36))
        d.ellipse([w * 0.4 * SCALE, h * 0.45 * SCALE, w * 0.6 * SCALE, h * 0.592 * SCALE], fill=INK)
        d.polygon([(a * w * SCALE, b * h * SCALE) for a, b in ((0.36, 0.61), (0.64, 0.61), (0.68, 0.9), (0.32, 0.9))], fill=INK)
        box(d, w * 0.66, h * 0.62, w * 0.75, h * 0.7, (60, 120, 200))
    atlas.draw('bill4', 220, 310, manner)


def adverts(atlas):
    """ad1..ad6: large invented boards (3 : 2)."""
    def ad(back, title, line, ink=(255, 255, 255), stripe=None, tel='052-000-0000'):
        def go(d, w, h):
            box(d, 0, 0, w, h, back)
            if stripe:
                d.polygon([(a * w * SCALE, b * h * SCALE) for a, b in ((0.62, 0), (1, 0), (1, 1), (0.42, 1))], fill=stripe)
            fit(d, (w * 0.05, h * 0.36), title, 'bold', h * 0.26, ink, 'lm', w * 0.9)
            fit(d, (w * 0.05, h * 0.64), line, 'gothic', h * 0.105, ink, 'lm', w * 0.9)
            box(d, 0, h * 0.82, w, h, (250, 250, 250))
            text(d, (w * 0.05, h * 0.91), tel, 'bold', h * 0.1, back, 'lm')
        return go
    atlas.draw('ad1', 420, 280, ad((22, 66, 140), '千早ゼミナール', '夏期講習 受付中！ 駅から徒歩3分', stripe=(60, 130, 210)))
    atlas.draw('ad2', 420, 280, ad((190, 30, 44), 'まるい歯科医院', '土曜も午後5時まで診療', stripe=(230, 90, 90)))
    atlas.draw('ad3', 420, 280, ad((250, 250, 250), '尾東工業大学', 'オープンキャンパス 7/21・8/4', ink=(30, 60, 120), stripe=(200, 224, 240)))
    atlas.draw('ad4', 420, 280, ad((28, 120, 84), '住まいの尾張ホーム', '建てる、直す、ずっと見守る。', stripe=(90, 180, 120)))
    atlas.draw('ad5', 420, 280, ad((236, 150, 30), '中村屋質店', '金・時計 その場で査定', ink=(60, 30, 10), stripe=(250, 200, 90)))
    atlas.draw('ad6', 420, 280, ad((70, 50, 120), 'アオイ音楽教室', 'ピアノ・声楽・ギター 体験無料', stripe=(130, 100, 190)))


# ---- floor ------------------------------------------------------------------------------------------------------------

def _dome(d, x, y, r, base):
    """A raised dot under a high sun: a ring in shadow, a bright shoulder, a flat top."""
    hi, lo = tuple(min(255, round(c * 1.12)) for c in base), tuple(round(c * 0.66) for c in base)
    for dx, dy, k, c in ((0.16, 0.16, 1.02, lo), (0, 0, 1.0, tuple(round(c * 0.86) for c in base)), (-0.05, -0.05, 0.9, hi), (0.02, 0.02, 0.76, tuple(min(255, round(c * 1.04)) for c in base))):
        q = r * k
        d.ellipse([(x + dx * r - q) * SCALE, (y + dy * r - q) * SCALE, (x + dx * r + q) * SCALE, (y + dy * r + q) * SCALE], fill=c)


def _ridge(d, x0, y0, x1, y1, base):
    r = min(x1 - x0, y1 - y0) / 2
    box(d, x0 + r * 0.25, y0 + r * 0.25, x1 + r * 0.3, y1 + r * 0.3, tuple(round(c * 0.66) for c in base), r)
    box(d, x0, y0, x1, y1, tuple(min(255, round(c * 1.12)) for c in base), r)
    box(d, x0 + r * 0.35, y0 + r * 0.35, x1 - r * 0.2, y1 - r * 0.2, tuple(min(255, round(c * 1.03)) for c in base), r * 0.7)


def floor_tiles(atlas, yellow=(222, 172, 62), grey=(186, 180, 170)):
    """edge_tile: one slab of 0.30 along the edge x 0.40 with 5 x 5 dots and the inner line (drawn: along = x, inner side = top), two slabs wide;
    dots: 0.30 x 0.30 warning slab; bars: 0.30 x 0.30 guiding slab (bars along y); check: chequered concrete 0.40 x 0.20;
    slot: concrete 0.60 x 0.50 with slots along the edge; joint: plain concrete slab 1.0 x 0.5 with a joint."""
    def tile(d, x, y, w, h, k=1.0):
        c = tuple(round(v * k) for v in yellow)
        box(d, x, y, x + w, y + h, tuple(round(v * 0.62) for v in yellow))
        box(d, x + 1, y + 1, x + w - 1, y + h - 1, c)
        return c

    def edge(d, w, h):
        m = w / 0.6                                                      # pixels in a metre
        for i, k in ((0, 1.0), (1, 0.97)):
            x = i * 0.3 * m
            c = tile(d, x, 0, 0.3 * m, 0.1 * m, k)
            _ridge(d, x + 0.012 * m, 0.036 * m, x + 0.288 * m, 0.064 * m, c)
            c = tile(d, x, 0.1 * m, 0.3 * m, 0.3 * m, k)
            for a in range(5):
                for b in range(5):
                    _dome(d, x + (0.03 + 0.06 * a) * m, (0.13 + 0.06 * b) * m, 0.0125 * m, c)
    atlas.draw('edge_tile', 384, 256, edge)

    def dots(d, w, h):
        c = tile(d, 0, 0, w, h)
        for a in range(5):
            for b in range(5):
                _dome(d, (a + 0.5) * w / 5, (b + 0.5) * h / 5, w * 0.042, c)
    atlas.draw('dots', 192, 192, dots)

    def bars(d, w, h):
        c = tile(d, 0, 0, w, h)
        for a in range(4):
            x = (a + 0.5) * w / 4
            _ridge(d, x - w * 0.045, h * 0.035, x + w * 0.045, h * 0.965, c)
    atlas.draw('bars', 192, 192, bars)

    def check(d, w, h):
        box(d, 0, 0, w, h, grey)
        n = 16
        for i in range(n):
            for j in range(n // 2):
                x, y, s = (i + 0.5) * w / n, (j + 0.5) * h / (n // 2), w / n * 0.42
                a = math.radians(45 if (i + j) % 2 else -45)
                for off, k in ((1.2, 0.72), (0, 1.09)):
                    c, q = math.cos(a) * s, math.sin(a) * s
                    d.line([((x - c + off) * SCALE, (y - q + off) * SCALE), ((x + c + off) * SCALE, (y + q + off) * SCALE)], fill=tuple(min(255, round(v * k)) for v in grey), width=round(w * 0.012 * SCALE))
        box(d, 0, 0, 1.2, h, tuple(round(v * 0.6) for v in grey))
    atlas.draw('check', 256, 128, check)

    def slot(d, w, h):
        light = tuple(min(255, round(v * 1.1)) for v in grey)
        box(d, 0, 0, w, h, light)
        for j in range(7):
            y = h * (0.09 + 0.137 * j)
            for i in range(2):
                x = w * (0.045 + 0.5 * i)
                box(d, x, y, x + w * 0.41, y + h * 0.034, (74, 72, 70), h * 0.016)
                box(d, x + 1, y + h * 0.034, x + w * 0.41, y + h * 0.046, tuple(min(255, round(v * 1.2)) for v in grey))
        box(d, 0, 0, 1.4, h, tuple(round(v * 0.55) for v in grey))
    atlas.draw('slot', 256, 214, slot)

    def joint(d, w, h):
        box(d, 0, 0, w, h, tuple(min(255, round(v * 1.05)) for v in grey))
        r = random.Random(4)
        for _ in range(260):
            x, y, s = r.random() * w, r.random() * h, 0.6 + 1.6 * r.random()
            k = r.choice((0.9, 0.95, 1.12))
            d.ellipse([x * SCALE, y * SCALE, (x + s) * SCALE, (y + s) * SCALE], fill=tuple(min(255, round(v * k)) for v in grey))
        box(d, 0, 0, 1.6, h, tuple(round(v * 0.52) for v in grey))
    atlas.draw('joint', 256, 128, joint)

    def drain(d, w, h):
        box(d, 0, 0, w, h, (120, 116, 110))
        box(d, 5, 5, w - 5, h - 5, (96, 94, 90))
        for i in range(7):
            for j in range(3):
                box(d, w * (0.12 + 0.11 * i), h * (0.14 + 0.26 * j), w * (0.17 + 0.11 * i), h * (0.34 + 0.26 * j), (14, 14, 14), 2)
    atlas.draw('drain', 96, 96, drain)


# ---- machines ---------------------------------------------------------------------------------------------------------

def vending(atlas, key, brand, tone, seed, accent=(250, 250, 250), w=300, h=549):
    """Front of a drink machine, 1.0 x 1.83 m, with invented drinks. The window lies between 0.10 and 0.60 of its height."""
    r = random.Random(seed)
    tones = [(196, 44, 40), (38, 92, 170), (40, 140, 80), (236, 170, 40), (120, 70, 40), (240, 240, 236), (30, 30, 34), (220, 110, 40), (90, 170, 210), (150, 40, 90)]

    def go(d, *_):
        box(d, 0, 0, w, h, tone)
        box(d, w * 0.03, h * 0.012, w * 0.97, h * 0.085, accent, 4)
        fit(d, (w / 2, h * 0.048), brand, 'bold', h * 0.052, tone, width=w * 0.8)
        box(d, w * 0.05, h * 0.10, w * 0.95, h * 0.60, (226, 232, 236), 3)
        for j in range(3):
            y = h * (0.255 + 0.163 * j)
            box(d, w * 0.05, y, w * 0.95, y + h * 0.018, (170, 176, 180))
            for i in range(10):
                x = w * (0.075 + 0.087 * i)
                c = r.choice(tones)
                tall = h * (0.125 if j < 2 else 0.095)
                can = w * 0.058 if j < 2 else w * 0.062
                box(d, x, y - tall, x + can, y, c, 3)
                box(d, x + can * 0.12, y - tall * 0.62, x + can * 0.88, y - tall * 0.28, r.choice(((250, 250, 250), (250, 230, 90), (30, 30, 30))))
                if j < 2:
                    box(d, x + can * 0.28, y - tall - h * 0.012, x + can * 0.72, y - tall + h * 0.004, (240, 240, 240))
                box(d, x, y + h * 0.0215, x + can, y + h * 0.036, r.choice(((60, 120, 200), (60, 120, 200), (206, 50, 44))), 2)
                text(d, (x + can / 2, y + h * 0.009), r.choice(('130', '160', '110', '150')), 'bold', h * 0.013, INK)
        box(d, w * 0.05, h * 0.625, w * 0.60, h * 0.79, accent, 4)
        fit(d, (w * 0.325, h * 0.68), 'つめた〜い', 'bold', h * 0.036, (30, 100, 180), width=w * 0.5)
        fit(d, (w * 0.325, h * 0.74), '水分補給、わすれずに。', 'gothic', h * 0.021, INK, width=w * 0.5)
        box(d, w * 0.66, h * 0.625, w * 0.95, h * 0.79, (200, 204, 206), 3)
        box(d, w * 0.70, h * 0.645, w * 0.82, h * 0.668, (40, 220, 90) if seed % 2 else (30, 30, 32))
        box(d, w * 0.865, h * 0.64, w * 0.885, h * 0.68, (20, 20, 20))
        box(d, w * 0.70, h * 0.70, w * 0.90, h * 0.715, (20, 20, 20))
        box(d, w * 0.72, h * 0.735, w * 0.80, h * 0.775, (60, 60, 62), 3)
        box(d, w * 0.10, h * 0.835, w * 0.72, h * 0.925, (34, 34, 36), 4)
        box(d, w * 0.12, h * 0.845, w * 0.70, h * 0.90, (70, 72, 74), 3)
        box(d, 0, h * 0.965, w, h, (50, 50, 52))
    atlas.draw(key, w, h, go)
