"""Execute the Phase 05 notebook locally using the project interpreter."""

import sys

from src.ai.artifacts import ROOT, read_json


def main() -> None:
    # The notebook prints accented French and the Unicode Keras layer table.
    sys.stdout.reconfigure(encoding="utf-8")
    path = ROOT / "notebooks/02_deep_learning_training.ipynb"
    notebook = read_json(path)
    scope = {"__name__": "__main__"}
    count = 0
    for index, cell in enumerate(notebook["cells"], start=1):
        if cell["cell_type"] != "code":
            continue
        print(f"Executing notebook cell {index}", flush=True)
        exec(compile("".join(cell["source"]), f"{path.name}:cell-{index}", "exec"), scope)
        count += 1
    print(f"Executed all {count} notebook code cells locally.")


if __name__ == "__main__":
    main()
