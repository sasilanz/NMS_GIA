#!/usr/bin/env python3
"""Cut the 16 portal glyph symbols out of YOUR OWN screenshots (optional, local only).

The glyph artwork belongs to the game, so it is not part of this repository.
Give the script screenshots that show a glyph strip together with the matching 12-character
hex code; it cuts the strip into 12 symbols and saves one image per hex character
(0-9, A-F) in static/glyphs/. The glyph translator page uses them if they exist.

Usage:  python3 make_glyph_icons.py  strip1.png=1409FE4D247F  strip2.png=207CFEFC46D3 ...
Together the codes must contain all 16 characters. Needs Pillow (pip install pillow).
"""
import os
import sys

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'glyphs')
HEX = '0123456789ABCDEF'


def gruppen(flags, luecke):
    """Zusammenhängende True-Bereiche; Lücken <= luecke werden überbrückt."""
    teile, start, leer = [], None, 0
    for i, f in enumerate(flags):
        if f:
            if start is None:
                start = i
            leer = 0
        elif start is not None:
            leer += 1
            if leer > luecke:
                teile.append((start, i - leer))
                start, leer = None, 0
    if start is not None:
        teile.append((start, len(flags) - 1 - leer))
    return teile


def schneide(pfad, schwelle=170):
    """Findet im Bild das Band mit genau 12 Symbolen und gibt ihre Bilder zurück (links nach rechts)."""
    bild = Image.open(pfad).convert('L')
    b, h = bild.size
    px = bild.load()
    hell = [[px[x, y] >= schwelle for x in range(b)] for y in range(h)]
    zeilen = [sum(r) > 3 for r in hell]
    for y0, y1 in gruppen(zeilen, 2):
        if y1 - y0 < 12:
            continue
        spalten = [any(hell[y][x] for y in range(y0, y1 + 1)) for x in range(b)]
        for luecke in range(2, 9):
            teile = gruppen(spalten, luecke)
            if len(teile) == 12:
                return [bild.crop((x0, y0, x1 + 1, y1 + 1)) for x0, x1 in teile]
    raise SystemExit(f'{pfad}: keine 12 Symbole gefunden')


def main(paare):
    quellen = {}
    for p in paare:
        pfad, _, code = p.rpartition('=')
        code = code.upper()
        if len(code) != 12 or any(c not in HEX for c in code):
            raise SystemExit(f'Ungültiger Code: {code}')
        for z, symbol in zip(code, schneide(pfad)):
            if z not in quellen or symbol.size[1] > quellen[z].size[1]:
                quellen[z] = symbol
    fehlt = [c for c in HEX if c not in quellen]
    if fehlt:
        raise SystemExit('Es fehlen Symbole für: ' + ' '.join(fehlt))
    os.makedirs(OUT, exist_ok=True)
    for z, s in quellen.items():
        # Helligkeit -> Transparenz: weiße Linien auf durchsichtigem Grund, wirkt auf jedem Hintergrund
        alpha = s.point(lambda v: max(0, min(255, (v - 90) * 255 // 140)))
        rgba = Image.new('RGBA', s.size, (255, 255, 255, 0))
        rgba.putalpha(alpha)
        rgba = rgba.resize((s.size[0] * 3, s.size[1] * 3), Image.LANCZOS)
        rgba.save(os.path.join(OUT, f'{z}.png'))
    print('Gespeichert:', OUT, '(' + ' '.join(sorted(quellen)) + ')')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
