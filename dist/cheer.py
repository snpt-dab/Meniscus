"""The two textures of a celebrated heal (Nameplates.lua, "A heal's critical, celebrated").

  Media/halo.tga  128 x 128  a soft ring of light (white, the ring in the alpha)
  Media/ray.tga   128 x 16   a ray: bright at its left end, thinning and fading to the right

    python dist/cheer.py        (from the addon's folder)
"""
import math, os, struct

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA = os.path.join(HERE, '..', 'Media')


def write(name, w, h, alpha):
    header = bytes([0, 0, 2]) + bytes(9) + struct.pack('<HHBB', w, h, 32, 40)
    px = bytearray()
    for y in range(h):
        for x in range(w):
            a = max(0, min(255, int(round(255 * alpha((x + 0.5) / w, (y + 0.5) / h)))))
            px += bytes((255, 255, 255, a))
    with open(os.path.join(MEDIA, name), 'wb') as f:
        f.write(header + bytes(px))


def halo(u, v):
    r = math.hypot(u - 0.5, v - 0.5) / 0.5          # 0 at the middle, 1 at the edge
    ring = math.exp(-((r - 0.80) / 0.075) ** 2)     # the ring itself
    glow = 0.22 * math.exp(-((r - 0.74) / 0.20) ** 2) if r < 0.80 else 0   # a little light inside it
    return min(1, ring + glow) if r < 0.995 else 0


def ray(u, v):
    across = 1 - abs(v - 0.5) / 0.5                 # 1 on the ray's spine
    wide = 0.25 + 0.75 * (1 - u)                    # thinner toward its far end
    body = max(0, 1 - (1 - across) / wide) ** 2
    along = (1 - u) ** 1.4 * min(1, u / 0.06)       # bright near the start, gone at the end
    return body * along


if __name__ == '__main__':
    write('halo.tga', 128, 128, halo)
    write('ray.tga', 128, 16, ray)
    print('halo.tga, ray.tga written')
