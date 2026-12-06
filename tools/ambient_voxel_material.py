"""Helpers for sampling finishes into existing map voxel palette ramps."""

import numpy as np
from PIL import Image

from ambient_buildings import render_finish


def validate_ramp(palette, ramp, label):
    if any(index not in palette for index in ramp):
        raise ValueError(f"{label} is missing a required palette override")
    if len({palette[index] >> 24 for index in ramp}) != 1:
        raise ValueError(f"{label} palette ramp has different materials")

    def light(value):
        return ((value & 255) * .299
                + ((value >> 8) & 255) * .587
                + ((value >> 16) & 255) * .114)

    brightness = [light(palette[index]) for index in ramp]
    if brightness != sorted(brightness):
        raise ValueError(f"{label} palette ramp is not ordered by brightness")


def sample_ramp(role, size, ramp):
    image = render_finish(role, size).convert("L").quantize(
        colors=len(ramp), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    palette = image.getpalette()
    ordered = sorted(range(len(ramp)), key=lambda i: palette[3 * i])
    lookup = np.zeros(256, dtype=np.uint8)
    for rank, index in enumerate(ordered):
        lookup[index] = ramp[rank]
    return lookup[np.asarray(image)]
