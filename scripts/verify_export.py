"""Run with FramePack's Python; test its real export function and decode output."""
import argparse
from pathlib import Path
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framepack-root", required=True, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.framepack_root.resolve(strict=True)))
    import av
    import torch
    from diffusers_helper.utils import save_bcthw_as_mp4

    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "export_test.mp4"
        save_bcthw_as_mp4(torch.zeros(1, 3, 30, 64, 64), str(output), fps=30, crf=16)
        with av.open(str(output)) as container:
            frames = list(container.decode(video=0))
            assert len(frames) == 30, f"Expected 30 decoded frames, got {len(frames)}"
            assert all((f.width, f.height) == (64, 64) for f in frames)
        print("PASS: encoded and decoded 30 frames at 64x64")


if __name__ == "__main__":
    main()
