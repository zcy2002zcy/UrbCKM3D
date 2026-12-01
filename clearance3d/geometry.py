"""Construct the benchmark's eight geometry channels in [C, Z, Y, X] order."""

import numpy as np


HEIGHTS_M = (1, *range(5, 101, 5))
GRID_SIZE = 256


def make_geometry(building, tx):
    """Encode a building-height raster and one transmitter in local meters."""
    building = np.asarray(building, dtype=np.float32)
    tx = np.asarray(tx, dtype=np.float32)
    if building.shape != (GRID_SIZE, GRID_SIZE) or not np.isfinite(building).all() or (building < 0).any():
        raise ValueError("building must be a finite, nonnegative 256 x 256 height raster in meters")
    if tx.shape != (3,) or not np.isfinite(tx).all():
        raise ValueError("tx must contain three finite local coordinates [x, y, z] in meters")

    horizontal = np.arange(GRID_SIZE, dtype=np.float32)
    z = np.asarray(HEIGHTS_M, dtype=np.float32)[:, None, None]
    dx = horizontal[None, None, :] - tx[0]
    dy = horizontal[None, :, None] - tx[1]
    dz = z - tx[2]
    distance = np.sqrt(dx**2 + dy**2 + dz**2)
    occupancy = (building[None] > 0) & (z < building[None])
    transmitter_xy = (np.abs(dx) < 0.5) & (np.abs(dy) < 0.5)
    fields = (
        building / 100.0, occupancy, z / 100.0, dx / 256.0, dy / 256.0,
        dz / 100.0, np.log1p(distance) / 6.0, transmitter_xy,
    )
    return np.stack([np.broadcast_to(field, distance.shape) for field in fields]).astype(np.float32)
