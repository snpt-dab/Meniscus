"""Makes Media/meter_line.tga: the fill of a row in the game's damage meter.

White, the shape in the alpha (the game tints it with the row's colour):
nothing but a full-strength line along the bottom, the look the game's own
Thin style has, for a bar that is as high as its row. The line's share of
the height is `S.METER.share` in Skins.lua (LINE of H rows).

    python dist/meterbar.py
"""
import os
import struct

MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Media')
W, H = 8, 32
LINE = 5      # rows of full strength at the bottom; the rest is clear


def alpha(row):          # row 0 is the top
    return 1.0 if row >= H - LINE else 0.0


def main():
    header = bytes([0, 0, 2]) + bytes(9) + struct.pack('<HHBB', W, H, 32, 40)
    px = bytearray()
    for y in range(H):
        a = max(0, min(255, int(round(255 * alpha(y)))))
        for _ in range(W):
            px += bytes((255, 255, 255, a))
    with open(os.path.join(MEDIA, 'meter_line.tga'), 'wb') as f:
        f.write(header + bytes(px))
    print('meter_line.tga', W, 'by', H)


if __name__ == '__main__':
    main()
