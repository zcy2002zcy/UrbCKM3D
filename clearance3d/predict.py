"""Predict 5 GHz path loss and first-arrival delay for one scene–transmitter pair."""

import argparse
from pathlib import Path

import numpy as np
import torch

from .geometry import HEIGHTS_M, make_geometry
from .model import decode_predictions, load_model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="NPZ with building and tx arrays")
    parser.add_argument("--output", type=Path, required=True, help="Output .npz file")
    parser.add_argument("--weights", type=Path, required=True, help="Trained Clearance3D .safetensors file")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".npz":
        parser.error("--output must have a .npz extension")
    if args.input.resolve() == args.output.resolve():
        parser.error("--output must differ from --input")

    with np.load(args.input, allow_pickle=False) as scene:
        if "heights" in scene and not np.array_equal(scene["heights"], HEIGHTS_M):
            raise ValueError("heights must match the benchmark's 21 receiver height layers")
        geometry = make_geometry(scene["building"], scene["tx"])
    model = load_model(args.weights, args.device)
    with torch.inference_mode():
        inputs = torch.from_numpy(geometry).unsqueeze(0).to(args.device)
        pathloss_db, toa_ns = decode_predictions(model(inputs))[0].cpu().numpy()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("wb") as output:
        np.savez_compressed(
            output, pathloss_db=pathloss_db, toa_ns=toa_ns,
            heights=np.asarray(HEIGHTS_M, dtype=np.int16), outdoor_mask=geometry[1] == 0,
        )
    print(f"Saved 5 GHz predictions to {args.output}")


if __name__ == "__main__":
    main()
