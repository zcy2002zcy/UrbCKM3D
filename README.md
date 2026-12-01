<div align="center">

# UrbCKM3D: A Multiband Three-Dimensional Channel Knowledge Map Dataset for Urban Low-Altitude Communications

[English](README.md) | [简体中文](README_zh.md)

[Dataset](#dataset-specifications) · [Clearance3D](#clearance3d-model)

[![License](https://img.shields.io/badge/License-CC%20BY--NC%204.0-blue.svg)](#license)
[![Frequency](https://img.shields.io/badge/Bands-0.9%20%7C%202.6%20%7C%203.5%20%7C%205%20%7C%2041%20GHz-green.svg)](#dataset-specifications)
[![Heights](https://img.shields.io/badge/Heights-21%20Layers%20(1--100%20m)-orange.svg)](#dataset-specifications)
[![Format](https://img.shields.io/badge/Formats-.npz%20%26%20.txt-purple.svg)](#directory-structure--storage-format)

</div>

---

## Overview

**UrbCKM3D** is a ray-traced multiband three-dimensional Channel Knowledge Map (CKM) dataset built for urban low-altitude air-ground communications. Based on **820 real urban scenes in Beijing** incorporating GIS building footprints/heights, terrain elevation, and vegetation cover, UrbCKM3D provides spatially aligned, meter-resolution multipath propagation records across **5 carrier frequencies** (`0.9, 2.6, 3.5, 5, 41 GHz`) and **21 nominal receiver heights** (`1 m` street level and `5–100 m` at `5 m` intervals).

Samples use a common naming convention across the `.npz` and `.txt` formats. This repository includes the Clearance3D implementation and documentation for 5 GHz volumetric prediction.

### Key Highlights
- **Dense 3D Vertical & Horizontal Sampling**: `256 m × 256 m` per scene at `1 m` grid resolution (`65,536` receivers/layer, `1,376,256` 3D voxels per scene–transmitter volume across 21 heights from `1 m` to `100 m`).
- **5 Communication Bands**: Covers sub-1 GHz (`0.9 GHz`), mainstream 5G mid-bands (`2.6, 3.5, 5 GHz`), and millimeter-wave (`41 GHz`).
- **Path-Level Multipath Attributes**: Retains up to **4 dominant propagation paths** per valid receiver sorted by ascending pathloss, with all six features (pathloss, delay, AoA, AoD, ZoA, ZoD) consistently bound to the exact same paths.
- **Aligned Environmental Geometry**: Every scene provides a matching `256 × 256` `int16` building height raster (in meters) aligned pixel-for-pixel with all transmitters, frequencies, and heights.

---

## Dataset Specifications

Propagation paths are simulated using the 3D ray-tracing engine of **Ranplan Professional**.

| Dimension | Specification |
| :--- | :--- |
| **Scenes** | 820 real urban tiles in Beijing (building, terrain, and vegetation models) |
| **Carrier Frequencies** | 0.9, 2.6, 3.5, 5, and 41 GHz |
| **Horizontal Grid** | `256 × 256`, `1 m` spacing, covering `256 m × 256 m` (`65,536` points/layer) |
| **Receiver Heights** | `1 m` and `5–100 m` (step `5 m`), **21 layers** (`1,376,256` voxels/volume) |
| **Transmitter Config** | 5G NR base station, height `30 m`, transmit power `37 dBm` (1+ Tx per scene) |
| **Ray-Tracing Engine** | Ranplan Professional (`K1 = 32.45`, `K2 = 2.0`, `K_tdiff = 1.0`) |
| **Max Interaction Orders** | Up to 5 transmissions, 5 reflections, and 2 diffractions (terrain diffraction enabled) |
| **Path-Level Attributes** | Up to 4 strongest paths per receiver: Pathloss (dB), ToA (ns), AoA/AoD/ZoA/ZoD (rad) |
| **Building Height Raster** | Shared `256 × 256` `int16` grid (m), `0` = open space, positive integer = roof height (e.g., `0–91 m` in scenes `201–713`) |

---

## Directory Structure & Storage Format

The root directory contains the environmental building folder `buildings/` and six channel feature folders. Every folder provides twin `npz/` and `txt/` subdirectories storing numerically identical values.

```text
UrbCKM3D/
├── buildings/
│   ├── npz/
│   │   ├── 201.npz                  # 256×256 int16 building height raster (m), key: "data"
│   │   └── ...
│   └── txt/
│       ├── 201.txt                  # 256×256 space-separated integer matrix
│       └── ...
├── pass_loss/                       # Pathloss (dB)
│   ├── npz/
│   │   ├── r201_t03_h02_f04.npz     # 256×256×4 float32, key: "data"
│   │   └── ...
│   └── txt/
│       ├── r201_t03_h02_f04.txt     # 65536×4 row-major text table
│       └── ...
├── traversaltime_ns/                # Propagation delay (ns)
│   ├── npz/
│   └── txt/
├── aoa_radius/                      # Azimuth Angle of Arrival (rad)
│   ├── npz/
│   └── txt/
├── aod_radius/                      # Azimuth Angle of Departure (rad)
│   ├── npz/
│   └── txt/
├── zoa_radius/                      # Zenith Angle of Arrival (rad)
│   ├── npz/
│   └── txt/
└── zod_radius/                      # Zenith Angle of Departure (rad)
    ├── npz/
    └── txt/
```

### File Naming Convention

All channel feature files follow a unified lowercase naming scheme:

```text
r{scene}_t{tx}_h{height}_f{freq}.{ext}
```

Example: `pass_loss/npz/r201_t03_h02_f04.npz` denotes **Scene 201**, **Transmitter 3 (`t03`)**, **Height Level 2 (`5 m`)**, **Band 4 (`5 GHz`)**.

| Field / Directory | Range / Name | Description & Rule |
| :--- | :--- | :--- |
| Scene ID `r` | `r001`–`r820` | Zero-padded 3-digit original scene ID; missing scenes are skipped without renumbering |
| Transmitter ID `t` | `t01`, `t02`, ... | Zero-padded 2-digit ID sorted naturally within each scene; shared across all heights/bands; missing entries never shift |
| Height ID `h` | `h01`–`h21` | `h01` = 1 m; `h02`–`h21` = 5 m to 100 m (step 5 m, e.g., `h09` = 40 m, `h21` = 100 m) |
| Frequency ID `f` | `f01`–`f05` | `f01` = 0.9 GHz, `f02` = 2.6 GHz, `f03` = 3.5 GHz, `f04` = 5 GHz, `f05` = 41 GHz |
| Building Raster | `buildings/{npz,txt}/{id}` | `256 × 256` `int16` array `data` (m), aligned with `[Y, X]` grid |
| Feature Folders | `pass_loss` / `traversaltime_ns` | `Pathloss` (dB) / `TraversalTimeNs` (ns) |
| | `aoa_radius` / `aod_radius` | `AoaRadius` (rad) / `AodRadius` (rad) |
| | `zoa_radius` / `zod_radius` | `ZoaRadius` (rad) / `ZodRadius` (rad) |

### Matrix Layout & Data Rules
1. **Consistent 4-Path Selection**: At each receiver grid `(y, x)`, up to 4 paths are selected by ascending `Pathloss` (ties broken by original CSV row order). All six features keep values from the **exact same selected paths** without normalization or unit conversion.
2. **`.npz` Layout**: Contains a single array named `data` of shape `(256, 256, 4)` (`float32`), indexed as `data[y, x, p]` (`p ∈ {0, 1, 2, 3}` for the 1st–4th strongest paths; missing paths are `NaN`).
3. **`.txt` Layout**: A `65,536 × 4` numerical matrix where zero-based row index `i_row = 256 * y + x` (ascending `Y`, then ascending `X`), and columns 1–4 match paths 1–4.
4. **Coordinate Alignment**: Horizontal coordinates are aligned to integer grid indices `0..255` (`data[y, x]` in Python; `data(y+1, x+1)` in MATLAB), directly matching `buildings/{npz,txt}/{scene}`.
5. **Derived Physical Maps (Benchmark)**:
   - **Noncoherent Total Pathloss (dB)**: $L = -10\lg\left(\sum_{k \in \boldsymbol{K}} 10^{-0.1 L_k}\right)$
   - **First-Arrival Delay (ns)**: $\tau = \min\{\tau_k \mid k \in \boldsymbol{K},\; 0 < \tau_k < \infty\}$
   - **Outdoor Evaluation Mask**: Positions inside buildings ($B_{y,x} > 0$ and $z < B_{y,x}$) are excluded from evaluation.

---

## Clearance3D Model

**Clearance3D** predicts two aligned 5 GHz volumes: noncoherent total path loss in dB and first-arrival delay in ns. Inference takes a `256 × 256` building-height raster and one transmitter position in local meters. The network constructs geometric features on the 21 receiver layers from 1 m to 100 m and predicts both quantities jointly.

![Figure 4 from the paper. Clearance3D architecture for 3D channel map prediction.](figures/clearance3d-framework.png)

- **Geometry features.** The model samples 32 points along each straight Tx–Rx segment on a coarser horizontal grid to derive minimum clearance, obstruction fraction, and in-tile coverage.
- **Height-preserving 3D U-Net.** Spatial downsampling operates in the horizontal plane. A geometry-conditioned gate mixes neighboring height features at the bottleneck.
- **Dual output.** One channel regresses path loss. The other refines the distance-based propagation time with a learned residual.

[Clearance3D source code](clearance3d/) · [Model documentation](docs/clearance3d.md)

---


## Download

Download links for the full dataset and the 5 GHz volumetric benchmark package will be added here when they become available.

---

## License

The planned dataset release will use the [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) license.

---

## Citation

If you use **UrbCKM3D** or **Clearance3D** in your research, please cite our paper (details will be updated upon acceptance):

```bibtex
@article{UrbCKM3D_2026,
  title   = {UrbCKM3D: A Multiband Three-Dimensional Channel Knowledge Map Dataset for Urban Low-Altitude Communications},
  author  = {Anonymous Authors},
  journal = {Journal of Electronics \& Information Technology},
  year    = {2026}
}
```
