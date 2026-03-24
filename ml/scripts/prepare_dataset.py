"""
Prepare KSL dataset metadata and signer-level splits.

This script is intentionally minimal at first. It defines the
expected metadata schema and produces empty CSV files that you
can later populate from ELAN `.eaf` annotations and video files.
"""

import argparse
from pathlib import Path

import pandas as pd


METADATA_COLUMNS = [
    "video_path",
    "signer_id",
    "sign_gloss",
    "start_time_ms",
    "end_time_ms",
    "handedness",
]


def init_metadata_skeleton(output_dir: Path) -> None:
    """
    Create empty CSVs for:
      - full metadata
      - train / val / test splits (signer-level)
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # Empty global metadata table
    meta_path = output_dir / "metadata.csv"
    if not meta_path.exists():
        df = pd.DataFrame(columns=METADATA_COLUMNS)
        df.to_csv(meta_path, index=False)

    # Empty split files
    for split in ("train", "val", "test"):
        split_path = output_dir / f"{split}_signers.csv"
        if not split_path.exists():
            df = pd.DataFrame(columns=["signer_id"])
            df.to_csv(split_path, index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize KSL dataset metadata skeleton.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("ml/data"),
        help="Directory where metadata CSV files will be written.",
    )
    args = parser.parse_args()

    init_metadata_skeleton(args.output_dir)
    print(f"Initialized metadata skeleton under: {args.output_dir}")
    print("Next step: populate 'metadata.csv' and '*_signers.csv' from ELAN annotations.")


if __name__ == "__main__":
    main()

