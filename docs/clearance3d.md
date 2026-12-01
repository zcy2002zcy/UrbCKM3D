# Clearance3D

[English](clearance3d.md) · [简体中文](clearance3d_zh.md) · [UrbCKM3D dataset](../README.md)

Clearance3D predicts noncoherent total path loss and first-arrival delay at 5 GHz from building heights and transmitter coordinates.

## Architecture

1. Rasterize eight channels from building heights, transmitter coordinates, and receiver heights. In input order these are building height, building occupancy, receiver height, three signed Tx-relative offsets, log distance, and a projected transmitter indicator.
2. Sample 32 interior points per Tx–Rx segment on the `128 × 128` encoder grid. Concatenate the resulting minimum clearance, obstruction fraction, and in-tile coverage maps with the eight geometry channels.
3. Use a height-preserving 3D U-Net with encoder widths `16 → 32 → 64` and horizontal scales `128² → 64² → 32²`. The bottleneck gate uses roof clearance, occupancy, and neighboring layer spacing to mix adjacent height features. The decoder uses skip concatenation and trilinear upsampling.
4. Decode the two normalized channels as `115 + 25 * o_L` dB for path loss and `1e9 * d / c + 300 * o_tau` ns for delay. Here `d` is the 3D Tx–Rx distance in meters and `c` is the speed of light in meters per second.

## Input and output

The model works on a meter-spaced grid with height coordinates `1, 5, 10, …, 100` m. All rasters use `[Y, X]` order. Store the input in a NumPy `.npz` archive with these arrays.

| Input key | Shape | Meaning |
| --- | --- | --- |
| `building` | `[256, 256]` | Aligned building heights in meters. Zero denotes no building. |
| `tx` | `[3]` | Local `[x, y, z]` transmitter coordinates in meters, in the same frame as the raster. |
| `heights` (optional) | `[21]` | If provided, must match the fixed receiver height grid. |

A prepared 5 GHz benchmark NPZ already provides these fields. For a building file under `buildings/npz/`, copy its `data` array to the `building` key and supply the matching transmitter coordinates in `tx`.

The output archive contains `pathloss_db` and `toa_ns` in `[21, 256, 256]` order, `heights` in meters, and a Boolean `outdoor_mask` of shape `[21, 256, 256]`. Apply the outdoor mask for map visualization. Scoring also uses the benchmark's per-target ray-label validity masks.

## Run inference

Pass a trained Clearance3D `.safetensors` checkpoint through `--weights`.

```bash
python -m pip install -r clearance3d/requirements.txt
python -m clearance3d.predict --input scene.npz --weights checkpoint.safetensors --output prediction.npz --device cuda
```

Use `--device cpu` for CPU inference.
