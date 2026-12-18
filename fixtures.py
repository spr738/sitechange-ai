"""Synthetic archived surface images for repeatable experiments."""


def surface(changed=False):
    pixels = [[145 + ((x * 7 + y * 3) % 9) for x in range(24)] for y in range(16)]
    if changed:
        for y in range(4, 12):
            for x in range(9, 12):
                pixels[y][x] = 55
    return pixels


def difference(before, after):
    if len(before) != len(after) or not before or any(
            len(a) != len(b) for a, b in zip(before, after)):
        raise ValueError("Image dimensions differ")
    return [[abs(a - b) for a, b in zip(old, new)] for old, new in zip(before, after)]


def changed_pixels(delta, threshold=30):
    return [(x, y) for y, row in enumerate(delta) for x, value in enumerate(row)
            if value >= threshold]

