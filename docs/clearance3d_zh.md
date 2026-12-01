# Clearance3D 模型

[English](clearance3d.md) · [简体中文](clearance3d_zh.md) · [UrbCKM3D 数据集](../README_zh.md)

Clearance3D 以建筑高度和基站坐标为输入，联合预测 5 GHz 非相干总路径损耗与首达时延。

## 网络结构

1. **构造八个几何通道。** 输入依次为建筑高度、建筑占用、接收高度、收发相对位移的三个分量、对数距离和基站平面标记。
2. **采样收发连线净空。** 在 `128 × 128` 编码网格上，每条收发连线取 32 个内部采样点。将最小净空、遮挡比例和图块内覆盖比例与原八通道拼接。
3. **保高编码与跨高度融合。** 三维 U-Net 的编码通道为 `16 → 32 → 64`，水平尺度为 `128² → 64² → 32²`。瓶颈门控根据相对屋顶净空、建筑占用和相邻层间距融合相邻高度特征，解码器使用跳跃拼接和三线性上采样。
4. **恢复物理量。** 路径损耗为 `115 + 25 * o_L` (dB)，首达时延为 `1e9 * d / c + 300 * o_tau` (ns)。其中 `d` 是以米计的收发三维距离，`c` 为真空光速 (m/s)。

## 输入与输出

模型使用 1 m 水平网格及 `1、5、10、…、100` m 的 21 个接收高度。二维栅格按行 `Y`、列 `X` 排列。把下列数组放入同一个 NumPy `.npz` 文件。

| 输入键名 | 形状 | 含义 |
| --- | --- | --- |
| `building` | `[256, 256]` | 对齐后的建筑高度栅格 (m)，0 表示无建筑。 |
| `tx` | `[3]` | 与栅格同坐标系的基站位置 `[x, y, z]` (m)。 |
| `heights`（可选） | `[21]` | 提供时须与固定的 21 层接收高度一致。 |

5 GHz 预封装评测 NPZ 已包含这些字段。如果使用 `buildings/npz/` 中的单独建筑文件，将其中的 `data` 数组保存为 `building`，再在 `tx` 中填入匹配的基站局部坐标。

输出 NPZ 包含 `pathloss_db`、`toa_ns`、`heights` 和 `outdoor_mask`。两种预测及室外掩码均按 `[21, 256, 256]` 排列。绘图时可用 `outdoor_mask` 排除建筑内部体素。评测还要使用基准数据按目标提供的射线有效标签掩码。

## 运行推理

推理时通过 `--weights` 指定自行训练的 Clearance3D `.safetensors` 文件。

```bash
python -m pip install -r clearance3d/requirements.txt
python -m clearance3d.predict --input scene.npz --weights checkpoint.safetensors --output prediction.npz --device cuda
```

使用 CPU 时将 `--device` 设为 `cpu`。
