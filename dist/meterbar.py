"""Makes Media/meter_bar.tga: the fill of a row in the game's damage meter.

White, the shape in the alpha (the game tints it with the row's colour): a soft
wash over the whole height and a full-strength line along the bottom, so white
text reads on it whatever the colour (a priest's is white).

    python dist/meterbar.py
"""
import os
import struct

MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Media')
W, H = 8, 32
WASH = 0.30   # the fill's strength
LINE = 3      # rows of full strength at the bottom
EDGE = 0.65   # the one row between them


def alpha(row):          # row 0 is the top
    if row >= H - LINE:
        return 1.0
    if row == H - LINE - 1:
        return EDGE
    return WASH


def main():
    header = bytes([0, 0, 2]) + bytes(9) + struct.pack('<HHBB', W, H, 32, 40)
    px = bytearray()
    for y in range(H):
        a = max(0, min(255, int(round(255 * alpha(y)))))
        for _ in range(W):
            px += bytes((255, 255, 255, a))
    with open(os.path.join(MEDIA, 'meter_bar.tga'), 'wb') as f:
        f.write(header + bytes(px))
    print('meter_bar.tga', W, 'by', H)


if __name__ == '__main__':
    main()
