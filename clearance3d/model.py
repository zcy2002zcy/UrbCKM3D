"""The 5 GHz Clearance3D network used in the UrbCKM3D benchmark."""

import torch
from safetensors.torch import load_file
from torch import nn
from torch.nn import functional as F


GEOMETRY_CHANNELS = 8
OFFSETS = (115.0, 600.0)
SCALES = (25.0, 300.0)
SPEED_OF_LIGHT = 299_792_458.0


@torch.no_grad()
def direct_path_geometry(geometry):
    """Sample minimum clearance, blocked fraction, and raster coverage."""
    geometry = geometry.float()
    _, _, _, rows, cols = geometry.shape
    receivers = geometry[:, :, :, ::2, ::2]
    fractions = torch.linspace(0, 1, 34, device=geometry.device)[1:-1]
    from_receiver = 1 - fractions

    x = torch.arange(0, cols, 2, device=geometry.device).view(1, 1, -1, 1)
    y = torch.arange(0, rows, 2, device=geometry.device).view(1, -1, 1, 1)
    path_x = x - receivers[:, 3, 0, :, :, None] * 256 * from_receiver
    path_y = y - receivers[:, 4, 0, :, :, None] * 256 * from_receiver
    grid = torch.stack((2 * path_x / (cols - 1) - 1, 2 * path_y / (rows - 1) - 1), dim=-1)
    inside = (grid.abs() <= 1).all(dim=-1)
    batch, small_rows, small_cols, samples, _ = grid.shape
    sampled_roof = F.grid_sample(
        geometry[:, 0:1, 0], grid.reshape(batch, small_rows * small_cols, samples, 2),
        mode="nearest", align_corners=True,
    ).reshape(batch, 1, small_rows, small_cols, samples)

    height = receivers[:, 2, :, :, :, None]
    delta_height = receivers[:, 5, :, :, :, None]
    clearance = height - delta_height * from_receiver - sampled_roof
    inside = inside.unsqueeze(1)
    count = inside.sum(dim=-1)
    minimum_clearance = clearance.masked_fill(~inside, float("inf")).amin(dim=-1)
    minimum_clearance = torch.where(count > 0, minimum_clearance, 0.0)
    blocked_fraction = ((clearance < 0) & (sampled_roof > 0) & inside).sum(dim=-1) / count.clamp_min(1)
    coverage = (count / samples).expand_as(minimum_clearance)
    return torch.stack((minimum_clearance, blocked_fraction, coverage), dim=1)


class ClearanceHeightFusion(nn.Module):
    def __init__(self, channels, width):
        super().__init__()
        self.gate = nn.Sequential(nn.Conv3d(5, width, 1), nn.SiLU(), nn.Conv3d(width, channels, 1))

    def forward(self, features, geometry):
        if features.size(2) < 2:
            return features
        height = geometry[:, 2:3]
        clearance = height - geometry[:, 0:1]
        occupied = geometry[:, 1:2]
        context = torch.cat((clearance, occupied), dim=1)
        context = F.adaptive_avg_pool3d(context, features.shape[2:])
        lower, upper = context[:, :, :-1], context[:, :, 1:]
        gap = (height[:, :, 1:, :1, :1] - height[:, :, :-1, :1, :1]).abs()
        gap = gap.expand(-1, -1, -1, *features.shape[-2:])

        to_lower = self.gate(torch.cat((lower, upper, gap), dim=1)).sigmoid()
        to_upper = self.gate(torch.cat((upper, lower, gap), dim=1)).sigmoid()
        difference = features[:, :, 1:] - features[:, :, :-1]
        pad_high = (0, 0, 0, 0, 0, 1)
        pad_low = (0, 0, 0, 0, 1, 0)
        correction = F.pad(to_lower * difference, pad_high) - F.pad(to_upper * difference, pad_low)
        weight = 1 + F.pad(to_lower, pad_high) + F.pad(to_upper, pad_low)
        return features + correction / weight


def conv(in_channels, out_channels, stride=1):
    return nn.Sequential(
        nn.Conv3d(in_channels, out_channels, 3, stride=stride, padding=1, bias=False),
        nn.GroupNorm(4, out_channels),
        nn.SiLU(),
    )


def block(in_channels, out_channels):
    return nn.Sequential(conv(in_channels, out_channels), conv(out_channels, out_channels))


class HeightPreservingUNet(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.stem = conv(GEOMETRY_CHANNELS + 3, width, stride=(1, 2, 2))
        self.encoder = block(width, width)
        self.middle = block(width, 2 * width)
        self.bottom = block(2 * width, 4 * width)
        self.height_fusion = ClearanceHeightFusion(4 * width, width)
        self.decode2 = block(6 * width, 2 * width)
        self.decode1 = block(3 * width, width)
        self.head = nn.Conv3d(width, 2, 1)

    @staticmethod
    def resize(features, size):
        return F.interpolate(features, size=size, mode="trilinear", align_corners=False)

    def forward(self, inputs):
        shallow = self.encoder(self.stem(inputs))
        middle = self.middle(F.avg_pool3d(shallow, (1, 2, 2)))
        deep = self.bottom(F.avg_pool3d(middle, (1, 2, 2)))
        deep = self.height_fusion(deep, inputs)
        refined = self.decode2(torch.cat((middle, self.resize(deep, middle.shape[2:])), dim=1))
        refined = self.decode1(torch.cat((shallow, self.resize(refined, shallow.shape[2:])), dim=1))
        return self.resize(self.head(refined), inputs.shape[2:])


class Clearance3D(nn.Module):
    """Predict normalized path loss and first-arrival delay with a 3D U-Net."""

    def __init__(self):
        super().__init__()
        self.backbone = HeightPreservingUNet(width=16)
        with torch.no_grad():
            self.backbone.head.weight[1].zero_()
            self.backbone.head.bias[1].zero_()

    def forward(self, geometry):
        path_geometry = F.interpolate(direct_path_geometry(geometry), size=geometry.shape[2:], mode="nearest")
        inputs = torch.cat((geometry, path_geometry), dim=1)
        pathloss, delay = self.backbone(inputs).float().split(1, dim=1)
        distance_m = torch.expm1(geometry[:, 6] * 6)
        geometric_delay = distance_m.unsqueeze(1) * (1.0e9 / SPEED_OF_LIGHT)
        delay = (geometric_delay - OFFSETS[1]) / SCALES[1] + delay
        return torch.cat((pathloss, delay), dim=1)


def decode_predictions(prediction):
    """Convert a [B, 2, Z, Y, X] prediction to dB and ns."""
    offsets = prediction.new_tensor(OFFSETS).reshape(1, 2, 1, 1, 1)
    scales = prediction.new_tensor(SCALES).reshape(1, 2, 1, 1, 1)
    return prediction * scales + offsets


def load_model(weights, device="cpu"):
    """Load a user-supplied checkpoint with strict key and shape checks."""
    model = Clearance3D()
    model.load_state_dict(load_file(weights, device="cpu"), strict=True)
    return model.to(device).eval()
