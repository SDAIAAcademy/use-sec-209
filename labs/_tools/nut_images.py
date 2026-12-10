"""Seeded synthetic images of tee nuts (line N of Mateen Metal Industries), drawn by the course.

Each image is a top view of a nut with four teeth on a dark belt. Good parts vary in position,
rotation, lighting, machining rings, grain and glare (a glare spot is not a defect). A defect is
planted with a severity between 0 and 1:
    bent     one tooth broken short, or bent sideways and shortened
    color    a blue, red or dark stain on the face
    flip     the other face up: a wider, lighter ring around the hole and no visible thread
    scratch  one to three thin dark or light lines on the face
Read by prepare_files.py. The same generator state gives the same pixels.
"""
import math

import numpy as np
from PIL import Image

S = 512  # drawn at 512, saved smaller


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def render(rng, cls="good", sev=0.5, size=256):
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float64)
    cx = S / 2 + rng.normal(0, 5)
    cy = S / 2 + rng.normal(0, 5)
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy) / S
    th = np.arctan2(dy, dx)
    rot = rng.uniform(0, 2 * np.pi)
    r_body, r_tooth, w = 0.30 + rng.normal(0, 0.004), 0.43 + rng.normal(0, 0.004), np.deg2rad(52)
    outer = np.full_like(r, r_body)
    bent_k = int(rng.integers(4)) if cls == "bent" else -1
    for k in range(4):
        phi = rot + k * np.pi / 2
        reach, shift, ww = r_tooth, 0.0, w
        if k == bent_k:
            mode = rng.random()
            if mode < 0.5:  # broken or short tooth
                reach = r_body + (r_tooth - r_body) * (1 - 0.35 - 0.6 * sev)
            else:  # tooth bent sideways and shorter
                shift = np.deg2rad(8 + 22 * sev) * rng.choice([-1, 1])
                reach = r_body + (r_tooth - r_body) * (1 - 0.15 - 0.35 * sev)
                ww = w * (1 - 0.3 * sev)
        d = _wrap(th - phi - shift)
        m = (d > 0) & (d < ww)
        prof = r_body + (reach - r_body) * np.clip(0.35 + d / ww, 0, 1)
        outer = np.where(m, np.maximum(outer, prof), outer)
    part = r < outer
    flip = cls == "flip"
    r_hole = 0.105
    collar_out = 0.19 + (0.035 + 0.025 * sev if flip else 0.0)
    # light from one side, machined rings, grain
    la = rng.uniform(0, 2 * np.pi)
    light = 1 + 0.18 * (np.cos(th - la) * np.clip(r / 0.4, 0, 1))
    rings = 1 + 0.05 * np.sin(r * S * 0.9 + rng.uniform(0, 6))
    grain = rng.normal(0, 0.035, (S, S))
    base = np.array([150, 166, 156]) * rng.uniform(0.9, 1.08)
    shade = (light * rings + grain)[..., None] * base
    collar = (r >= r_hole) & (r < collar_out)
    shade = np.where(collar[..., None], shade * (1.22 if flip else 1.1), shade)
    thread = (r >= r_hole) & (r < r_hole + 0.018)
    if not flip:
        shade = np.where(thread[..., None], shade * (0.75 + 0.25 * np.sin(th * 24)[..., None]), shade)
    # tooth edges darker (bevel)
    edge = part & (r > outer - 0.012)
    shade = np.where(edge[..., None], shade * 0.7, shade)
    bg = np.array([14, 16, 22]) + rng.normal(0, 3, (S, S, 1))
    img = np.where(part[..., None], shade, bg)
    hole = r < r_hole
    img = np.where(hole[..., None], np.array([10, 10, 12]), img)
    # glare decoy on any part
    if rng.random() < 0.45:
        ga, gr = rng.uniform(0, 2 * np.pi), rng.uniform(0.15, 0.32)
        gx, gy = cx + gr * S * math.cos(ga), cy + gr * S * math.sin(ga)
        g = np.exp(-(((xx - gx) / (S * rng.uniform(0.03, 0.06))) ** 2 + ((yy - gy) / (S * 0.025)) ** 2))
        img = img + (part * g)[..., None] * 70
    if cls == "color":
        col = [np.array([60, 90, 205]), np.array([190, 70, 50]), np.array([30, 28, 26])][int(rng.integers(3))]
        ca, cr = rng.uniform(0, 2 * np.pi), rng.uniform(0.21, 0.29)
        px, py = cx + cr * S * math.cos(ca), cy + cr * S * math.sin(ca)
        rad = S * (0.02 + 0.04 * sev)
        blob = np.exp(-(((xx - px) ** 2 + (yy - py) ** 2) / rad ** 2) ** 1.5)
        a = (0.25 + 0.6 * sev) * blob * part
        img = img * (1 - a[..., None]) + col * a[..., None]
    if cls == "scratch":
        for _ in range(int(rng.integers(1, 4))):
            ca, cr = rng.uniform(0, 2 * np.pi), rng.uniform(0.2, 0.3)
            px, py = cx + cr * S * math.cos(ca), cy + cr * S * math.sin(ca)
            ang, ln = rng.uniform(0, np.pi), S * rng.uniform(0.07, 0.16)
            ux, uy = math.cos(ang), math.sin(ang)
            t = (xx - px) * ux + (yy - py) * uy
            n = np.abs(-(xx - px) * uy + (yy - py) * ux)
            line = (np.abs(t) < ln / 2) & (n < rng.uniform(1.2, 3.0)) & part & ~collar
            sign = -1 if rng.random() < 0.6 else 1
            img = np.where(line[..., None], img * (1 + sign * (0.12 + 0.45 * sev)), img)
    img = np.clip(img, 0, 255).astype(np.uint8)
    return Image.fromarray(img).resize((size, size), Image.LANCZOS)
