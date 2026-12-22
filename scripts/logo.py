"""The logo: Lilita One (OFL, from @fontsource) as outlines, with floppy ears on the D and a wagging tail for the question mark.

    python3 scripts/logo.py      (needs fonttools) writes brand/logo.svg; scripts/artwork.html turns it into the shipped images
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parent.parent
FONT = TTFont(ROOT / 'node_modules/@fontsource/lilita-one/files/lilita-one-latin-400-normal.woff')
GLYPHS, CMAP, EM = FONT.getGlyphSet(), FONT.getBestCmap(), FONT['head'].unitsPerEm
INK, CREAM, POP, DARK = '#3a2a24', '#fff6e6', '#e4572e', '#a93412'


def width(text, size, track=0):
    return sum(GLYPHS[CMAP[ord(c)]].width for c in text) * size / EM + track * (len(text) - 1)


def line(text, size, x, y, track=0, bounce=0, tall=1):
    """Outlines of a line of text, its letters bouncing up and down a little."""
    out = []
    for i, c in enumerate(text):
        g = GLYPHS[CMAP[ord(c)]]
        pen = SVGPathPen(GLYPHS, ntos=lambda v: f'{v:.1f}'.rstrip('0').rstrip('.'))
        k = size / EM
        g.draw(TransformPen(pen, (k, 0, 0, -k * tall, x, y + (bounce if i % 2 else -bounce))))
        out.append(pen.getCommands())
        x += g.width * k + track
    return ' '.join(out)


W, H = 1200, 600
small, top_y = 152, 158
top = line('CAN I PET THAT', small, (W - width('CAN I PET THAT', small, 6)) / 2, top_y, 6, 5)
big = 100 * 836 / width('DAWG', 100)
x0, base = 66, 542
TALL = 1.38
word = line('DAWG', big, x0, base, 2, 7, TALL)
cap = big * 0.72 * TALL  # height of the letters


def at(x, y):
    """A point on the D: 0-1 across it, and up from its foot in letter heights."""
    return f'{x0 + x * big * 0.56:.1f} {base - 4 - y * cap:.1f}'


ears = (f'M{at(.16, 1.0)} C{at(-.12, 1.06)} {at(-.34, .84)} {at(-.27, .55)} C{at(-.23, .4)} {at(-.05, .42)} {at(.02, .58)} C{at(.07, .72)} {at(.11, .82)} {at(.24, .88)} Z '
        f'M{at(.6, 1.02)} C{at(.86, 1.1)} {at(1.12, .94)} {at(1.12, .66)} C{at(1.12, .5)} {at(.97, .46)} {at(.87, .6)} C{at(.8, .72)} {at(.74, .82)} {at(.58, .87)} Z')
qx = x0 + 836 + 130  # the question mark: a tail, thick at the root and curling to a pale tip, over a paw print
tail = f'M{qx - 66} 292 C{qx - 66} 218 {qx - 4} 190 {qx + 46} 212 C{qx + 106} 240 {qx + 104} 318 {qx + 48} 356 C{qx + 18} 378 {qx + 4} 388 {qx} 416'
tip = f'M{qx - 66} 292 C{qx - 66} 262 {qx - 56} 240 {qx - 38} 224'
paw = ''.join(f'<ellipse cx="{qx + dx}" cy="{500 + dy}" rx="{rx}" ry="{ry}" transform="rotate({r} {qx + dx} {500 + dy})"/>'
              for dx, dy, rx, ry, r in [(0, 25, 31, 25, 0), (-37, -5, 12, 17, -28), (-14, -21, 12, 18, -8), (14, -21, 12, 18, 8), (37, -5, 12, 17, 28)])


def art(attrs, tailw):
    return f'<g {attrs}><path d="{top}"/><path d="{word}"/><path d="{tail}" fill="none" stroke-linecap="round" stroke-width="{tailw}"/><path d="{ears}"/>{paw}</g>'


svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" stroke-linejoin="round" role="img" aria-label="Can I Pet That Dawg?">
{art(f'fill="{INK}" stroke="{INK}" stroke-width="30" transform="translate(0 8)"', 94)}
{art(f'fill="{CREAM}" stroke="{CREAM}" stroke-width="12"', 76)}
<path d="{top}" fill="{INK}"/>
<path d="{word}" fill="{DARK}" transform="translate(0 7)"/><path d="{word}" fill="{POP}"/>
<path d="{tail}" fill="none" stroke="{POP}" stroke-width="58" stroke-linecap="round"/>
<path d="{tip}" fill="none" stroke="{CREAM}" stroke-width="58" stroke-linecap="round"/>
<path d="{ears}" fill="{INK}"/><g fill="{INK}">{paw}</g>
</svg>
'''
(ROOT / 'brand').mkdir(exist_ok=True)
(ROOT / 'brand/logo.svg').write_text(svg)
print('brand/logo.svg', len(svg))
