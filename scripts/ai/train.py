"""Train and finalize a BiLSTM bundle from the repository datasets."""

import argparse
from pathlib import Path

from src.ai.artifacts import ROOT
from src.ai.training import train_and_freeze


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New bundle directory")
    args = parser.parse_args()
    metadata = train_and_freeze(ROOT, args.output)
    print(f"Frozen {metadata['selected_experiment']} at {args.output / metadata['artifact']['path']}")


if __name__ == "__main__":
    main()
