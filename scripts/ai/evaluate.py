"""Evaluate a previously frozen bundle and render its evidence figures."""

import argparse
from pathlib import Path

from src.ai.artifacts import ROOT
from src.ai.evaluation import evaluate_frozen
from src.ai.figures import render_figures


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--figures-only", action="store_true")
    args = parser.parse_args()
    if not args.figures_only:
        test, challenge = evaluate_frozen(ROOT, args.bundle)
        print(f"Test: {test['correct']}/{test['count']} correct, macro F1={test['macro']['f1']:.4f}")
        print(f"Challenge: {challenge['count']} messages scored separately")
    render_figures(args.bundle)


if __name__ == "__main__":
    main()
