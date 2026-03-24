# SignSync ML / Intelligent Systems

This folder contains the machine learning and intelligent systems code for SignSync, based on the proposal *"SignSync: Real-Time Kenyan Sign Language Recognition"*.

## Environment setup

1. Create and activate a virtual environment (example with `venv`):

```bash
cd c:/Projects/SignSync
python -m venv .venv
.venv\Scripts\activate
pip install -r ml/requirements.txt
```

2. (Optional) Install extra tools for experiment tracking (Weights & Biases, etc.) as needed.

## Repository layout

- `ml/data/raw/` — raw videos and ELAN annotation files (not tracked in git).
- `ml/data/processed/` — extracted MediaPipe landmarks and metadata.
- `ml/scripts/` — data preparation and feature extraction scripts.
- `ml/models/` — model definitions, training, evaluation, and export utilities.

## Scripts

- `ml/scripts/prepare_dataset.py`
  - Reads ELAN `.eaf` files and raw video metadata.
  - Produces a cleaned metadata table and signer-level train/val/test splits.

- `ml/scripts/extract_landmarks.py`
  - Runs MediaPipe Holistic on each annotated clip.
  - Saves per-clip landmark sequences (`.npy`) and updated metadata.

- `ml/models/bilstm_ctc.py`
  - Defines the BiLSTM + CTC model for continuous KSL recognition.

- `ml/models/train.py`
  - Training loop and evaluation harness for the BiLSTM + CTC model.

Each script includes a small CLI interface (`if __name__ == "__main__": ...`) so it can be run directly.

