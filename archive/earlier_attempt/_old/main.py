"""Run the reproducible Freshflow analysis from raw CSVs to final outputs."""

import argparse
import os
from pathlib import Path
from time import perf_counter

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".local" / "matplotlib"))

from src.data import load_data, validate_data
from src.eda import run_eda
from src.evaluation import evaluate_forecasts
from src.features import backtest_windows
from src.models import run_backtests
from src.plots import create_figures


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--output-dir", default="outputs")
    args = parser.parse_args()
    started = perf_counter()

    output_dir = Path(args.output_dir)
    table_dir = output_dir / "tables"
    figure_dir = output_dir / "figures"
    table_dir.mkdir(parents=True, exist_ok=True)

    tables = load_data(args.data_dir)
    audit = validate_data(tables)
    train = tables["train"]
    eda = run_eda(train)
    windows = backtest_windows(train["date"].max())
    predictions = run_backtests(train, windows)
    evaluations = evaluate_forecasts(predictions)

    audit.to_csv(table_dir / "data_audit.csv", index=False)
    windows.to_csv(table_dir / "backtest_windows.csv", index=False)
    for name, frame in eda.items():
        frame.to_csv(table_dir / f"eda_{name}.csv", index=False)
    for name, frame in evaluations.items():
        frame.to_csv(table_dir / f"metrics_{name}.csv", index=False)
    create_figures(eda, evaluations, predictions, figure_dir)

    elapsed = perf_counter() - started
    print(evaluations["overall"].to_string(index=False))
    print(f"\nSaved outputs to {output_dir.resolve()} in {elapsed:.1f} seconds.")


if __name__ == "__main__":
    main()
