"""Pictures of signs, posters and displays, drawn by script and packed into one image per set.

    atlas = Atlas(1024)
    atlas.draw('name', 640, 200, lambda d, w, h: ...)       d: PIL ImageDraw
Pictures are drawn four times as large and scaled down, so lines and letters are smooth.
"""
from PIL import Image, ImageDraw, ImageFont

FONTS = {
    'gothic': ('/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
    'bold': ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',),
    'latin': ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',),
    'latin_bold': ('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',),
}
SCALE = 4


def font(kind, size):
    for path in FONTS[kind]:
        try:
            return ImageFont.truetype(path, round(size))
        except OSError:
            pass
    raise OSError(f'no font for {kind}: apt-get install fonts-noto-cjk fonts-liberation')


def text(d, xy, string, kind, size, fill, anchor='mm', spacing=0.0):
    """One line; `size` in pixels of the finished picture, `spacing` extra room between letters as a part of the size."""
    f = font(kind, size * SCALE)
    x, y = xy[0] * SCALE, xy[1] * SCALE
    if not spacing:
        d.text((x, y), string, font=f, fill=fill, anchor=anchor)
        return
    widths = [f.getlength(c) for c in string]
    total = sum(widths) + spacing * size * SCALE * (len(string) - 1)
    x -= {'l': 0, 'm': total / 2, 'r': total}[anchor[0]]
    for c, w in zip(string, widths):
        d.text((x, y), c, font=f, fill=fill, anchor='l' + anchor[1])
        x += w + spacing * size * SCALE


def box(d, x0, y0, x1, y1, fill, radius=0):
    q = [v * SCALE for v in (x0, y0, x1, y1)]
    if radius:
        d.rounded_rectangle(q, radius * SCALE, fill=fill)
    else:
        d.rectangle(q, fill=fill)


class Atlas:
    def __init__(self, size=1024, pad=4):
        self.size, self.pad, self.items = size, pad, {}

    def add(self, name, image):
        self.items[name] = image.convert('RGBA')

    def draw(self, name, w, h, paint, background=(255, 255, 255, 255)):
        im = Image.new('RGBA', (w * SCALE, h * SCALE), background)
        paint(ImageDraw.Draw(im), w, h)
        self.items[name] = im.resize((w, h), Image.LANCZOS)

    def pack(self):
        """Places the pictures on shelves. Fills self.rects: name -> (u0, v0, u1, v1), v down as in glTF."""
        pad, x, y, tall = self.pad, 0, 0, 0
        spots = {}
        for name, im in sorted(self.items.items(), key=lambda q: -q[1].height):
            if x + im.width + 2 * pad > self.size:
                x, y, tall = 0, y + tall, 0
            spots[name] = (x + pad, y + pad)
            x += im.width + 2 * pad
            tall = max(tall, im.height + 2 * pad)
        used = y + tall
        height = 64
        while height < used:
            height *= 2
        if height > 2 * self.size:
            raise ValueError(f'atlas too full: {used} of {self.size}')
        self.sheet = Image.new('RGBA', (self.size, height), (128, 128, 128, 0))
        self.rects = {}
        for name, im in self.items.items():
            x, y = spots[name]
            w, h = im.size
            wide = im.resize((w + 2 * pad, h + 2 * pad), box=(0, 0, w, h))      # edge colours run on, so that nothing bleeds in from the neighbours
            self.sheet.paste(wide, (x - pad, y - pad))
            self.sheet.paste(im, (x, y))
            self.rects[name] = (x / self.size, y / height, (x + w) / self.size, (y + h) / height)
        return self

    def save(self, path, quality=88):
        self.sheet.save(path, 'WEBP', quality=quality, method=6)
