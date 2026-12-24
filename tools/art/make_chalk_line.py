"""A side line drawn by hand with chalk: maps/massa/textures/chalk_line.png.

python make_chalk_line.py <project folder>
"""
import pathlib
import sys

import numpy as np
from PIL import Image

W, H = 2048, 32
rng = np.random.default_rng(7)


def noise(step_x, step_y):
    small = rng.random((max(2, H // step_y) + 1, W // step_x + 1))
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255


middle = H / 2 + (noise(256, H)[0] - 0.5) * 9
half = 7 + (noise(64, H)[0] - 0.5) * 5
y = np.arange(H)[:, None]
line = np.clip((half - np.abs(y - middle)) / 2.5, 0, 1)
worn = np.clip((noise(90, 16) * 0.55 + noise(12, 4) * 0.35 + noise(3, 2) * 0.45 - 0.36) * 3.2, 0, 1)
image = np.full((H, W, 4), 238, np.uint8)
image[..., 3] = (line * worn * 235).astype(np.uint8)
Image.fromarray(image).save(pathlib.Path(sys.argv[1]) / "maps/massa/textures/chalk_line.png")
