"""An old street football: maps/massa/textures/ball.png, wrapped round a sphere.

python make_football.py <project folder>
"""
import pathlib
import sys

import numpy as np
from PIL import Image

W, H = 1024, 512
u, v = np.meshgrid((np.arange(W) + 0.5) / W * 2 * np.pi, (np.arange(H) + 0.5) / H * np.pi)
p = np.stack([np.sin(v) * np.cos(u), np.cos(v), np.sin(v) * np.sin(u)], -1)
g = (1 + 5 ** 0.5) / 2
twelve = np.array([(0, a, b * g) for a in (1, -1) for b in (1, -1)] + [(a, b * g, 0) for a in (1, -1) for b in (1, -1)] + [(b * g, 0, a) for a in (1, -1) for b in (1, -1)])
twelve /= np.linalg.norm(twelve, axis=1)[:, None]
twenty = np.array([twelve[i] + twelve[j] + twelve[k] for i in range(12) for j in range(i) for k in range(j) if min(twelve[i] @ twelve[j], twelve[j] @ twelve[k], twelve[i] @ twelve[k]) > 0.4])
twenty /= np.linalg.norm(twenty, axis=1)[:, None]
# Truncated icosahedron: the planes of the pentagons are a little further out than those of the hexagons.
near = np.concatenate([p @ twelve.T / 0.9393, p @ twenty.T / 0.9149], -1)
order = np.sort(near, -1)
panel, gap = near.argmax(-1), order[..., -1] - order[..., -2]
rng = np.random.default_rng(4)


def cloud(size):
    n = np.zeros(p.shape[:2])
    for _ in range(26):
        d = rng.normal(size=3) * size
        n += np.sin(p @ d + rng.uniform(0, 6.3))
    return n / 26 ** 0.5


dark = panel < 12
color = np.where(dark[..., None], (0.10, 0.10, 0.105), (0.80, 0.77, 0.70)) * (1 + 0.05 * rng.normal(size=32)[panel])[..., None]
dirt = np.clip(0.30 + 0.28 * cloud(5) + 0.12 * cloud(22), 0, 0.75)[..., None]
color = color * (1 - dirt) + np.array((0.42, 0.35, 0.27)) * dirt * np.where(dark[..., None], 0.55, 1)
scuff = np.clip(cloud(30) - 1.35, 0, 1)[..., None]
color = color * (1 - scuff) + 0.5 * scuff
color *= (0.35 + 0.65 * np.clip(gap / 0.018, 0, 1))[..., None]
Image.fromarray((np.clip(color, 0, 1) * 255).astype(np.uint8)).save(pathlib.Path(sys.argv[1]) / "maps/massa/textures/ball.png")
