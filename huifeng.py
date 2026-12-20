"""Generate the ink masks from two local brush-contact frames."""

import hashlib
import io
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipInfo

import cv2
import numpy as np
from PIL import Image

DATA = Path(__file__).parent / "data"
# Brush name, data file, diameter in pixels, spacing percentage.
PRESETS = [("HuiFeng 01 Run", "run", 128, 4), ("HuiFeng 02 Ku", "ku", 116, 5)]


def encode(m, fmt="PNG", **kw):
    b = io.BytesIO()
    m.save(b, fmt, **kw)
    return b.getvalue()


def md(b):
    """Krita manifest checksums and Sketchbook resource identifiers."""
    return hashlib.md5(b).hexdigest()


def write_member(z, name, content):
    # Fixed ZIP metadata makes repeated exports comparable.
    info = ZipInfo(name, (2026, 12, 20, 23, 56, 10))
    info.create_system = 0
    z.writestr(info, content, compress_type=ZIP_DEFLATED)


def footprint(key, dry):
    """Rasterize contact ellipses, then add the capillary core and dry channels."""
    xx, yy, radius, load = np.loadtxt(
        DATA / (key + ".csv"), delimiter=",", skiprows=1
    ).T
    s = 238 / max(abs(yy))
    mask = np.zeros((512, 512), np.float32)
    rng = np.random.default_rng(192)
    for i in range(len(xx)):
        x1 = round(256 + xx[i] * s * 0.72 + yy[i] * s * 0.08)
        y1 = round(256 + yy[i] * s)
        r = radius[i] * s
        cv2.ellipse(
            mask,
            (x1, y1),
            (round(r * 1.9), round(r * 0.87)),
            0,
            0,
            360,
            float(load[i]),
            -1,
        )
    m = cv2.GaussianBlur(mask, (0, 0), 1.5)
    y, x = np.mgrid[-256:256, -256:256] / 236
    rho = ((x - y * 0.085) / 0.66) ** 2 + y * y
    core = np.clip(1 - rho / (0.59 if dry else 0.74), 0, 1) ** 0.76
    m = (
        m * (1.05 if dry else 1.25)
        + core * (0.70 if dry else 0.87)
        + cv2.GaussianBlur(m, (0, 0), 9) * (0.18 if dry else 0.51)
    )
    # Longitudinal grooves follow individual contact rows. Keep the centre connected.
    r = np.arange(512)
    for row, width, depth in (
        [
            (109, 4, 0.95),
            (149, 1.8, 0.82),
            (345, 3, 0.98),
            (377, 5, 0.97),
            (401, 2, 0.97),
            (193, 1.8, 0.78),
            (78, 2, 0.99),
        ]
        if dry
        else [(86, 2, 0.82), (393, 2.4, 0.9), (132, 1.6, 0.68)]
    ):
        m *= 1 - depth * np.exp(-0.5 * ((r - row) / width) ** 2)[:, None]
    m *= rng.uniform(0.68, 1.12, m.shape)
    m *= np.clip((1.05 - rho) * 7, 0, 1)
    return Image.fromarray(np.uint8(255 * np.clip(m, 0, 1)))


def brushes():
    for index, (name, key, diameter, spacing) in enumerate(PRESETS):
        tip = footprint(key, bool(index))
        with Image.open(DATA / (key + ".png")) as icon:
            yield name, tip, icon.copy(), diameter, spacing, index
