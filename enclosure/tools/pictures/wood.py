"""Draw a pear wood texture for the pictures: wood.jpg, 300 x 420 mm at 4 px per mm.

    python3 wood.py

The five tones are close to the Vénilia 56180 Peartree Medium foil. The grain is random,
always the same because of the fixed seed. Needs numpy and Pillow.
"""
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WIDTH, HEIGHT = 1200, 1680
TONES = np.array([[117, 73, 43], [128, 80, 46], [139, 88, 51], [149, 96, 59], [165, 110, 71]], float)
rng = np.random.default_rng(7)


def noise(sx, sy):
    """Smooth random stripes, about sx by sy pixels each."""
    a = rng.normal(size=(max(4, int(HEIGHT / sy)) + 3, max(4, int(WIDTH / sx)) + 3)).astype(np.float32)
    a = (a - a.min()) / (a.max() - a.min())
    b = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((WIDTH, HEIGHT), Image.BICUBIC)).astype(np.float32)
    return (b - b.mean()) / b.std()


grain = (.55 * noise(90, 1500) + .45 * noise(34, 1300) + .42 * noise(12, 900)
         + .34 * noise(4, 420) + .26 * noise(1.6, 150) + .08 * noise(70, 260))
level = np.clip(.5 + (grain - grain.mean()) / grain.std() * .135, 0, 1)
rgb = np.stack([np.interp(level, [0, .25, .5, .75, 1], TONES[:, j]) for j in range(3)], -1)
wood = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))

# pores: short dark strokes along the grain
pores = Image.new("L", (WIDTH, HEIGHT), 0)
draw = ImageDraw.Draw(pores)
for _ in range(5200):
    x, y, length = rng.integers(0, WIDTH), rng.integers(0, HEIGHT), int(rng.integers(5, 20))
    draw.line((x, y, x + int(rng.integers(-1, 2)), y + length), fill=int(rng.integers(18, 58)))
wood = Image.composite(Image.new("RGB", (WIDTH, HEIGHT), (84, 46, 26)), wood, pores.filter(ImageFilter.GaussianBlur(.5)))
wood.save(pathlib.Path(__file__).with_name("wood.jpg"), quality=90)
