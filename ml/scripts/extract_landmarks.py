"""
Extract MediaPipe Holistic landmarks for each annotated KSL clip.

This script expects:
  - `ml/data/metadata.csv`    : global clip metadata (from ELAN).
  - raw videos stored under   : `ml/data/raw/` (or any root you specify).

For now, it contains a stubbed implementation that prints what it would do.
You can later plug in real MediaPipe code and your actual paths.
"""

import argparse
from pathlib import Path

import pandas as pd


def extract_for_row(row, raw_root: Path, output_root: Path) -> None:
    """
    Placeholder for MediaPipe Holistic extraction.
    Replace the body of this function with actual landmark extraction.
    """
    video_path = raw_root / row["video_path"]
    signer_id = row["signer_id"]
    sign_gloss = row["sign_gloss"]

    # Example output path (you can change this convention)
    out_dir = output_root / f"signer_{signer_id}" / sign_gloss
    out_dir.mkdir(parents=True, exist_ok=True)

    # In the real implementation, you would:
    #   - load `video_path`
    #   - run MediaPipe Holistic on frames [start_time_ms, end_time_ms]
    #   - build a (T, F) numpy array of landmarks
    #   - np.save(out_dir / f"{row_id}.npy", array)
    #
    # For now, just log the planned action.
    print(f"[DRY-RUN] Would extract landmarks for: {video_path} -> {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract MediaPipe Holistic landmarks for KSL clips.")
    parser.add_argument(
        "--metadata",
        type=Path,
        default=Path("ml/data/metadata.csv"),
        help="Path to metadata CSV file.",
    )
    parser.add_argument(
        "--raw-root",
        type=Path,
        default=Path("ml/data/raw"),
        help="Root directory containing raw video files.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("ml/data/processed"),
        help="Where to store extracted landmarks.",
    )
    args = parser.parse_args()

    if not args.metadata.exists():
        raise FileNotFoundError(f"Metadata file not found: {args.metadata}")

    df = pd.read_csv(args.metadata)
    if df.empty:
        print("Warning: metadata.csv is empty. Nothing to extract yet.")
        return

    for _, row in df.iterrows():
        extract_for_row(row, args.raw_root, args.output_root)


if __name__ == "__main__":
    main()

