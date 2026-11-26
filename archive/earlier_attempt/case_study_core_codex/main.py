"""Run the concise Freshflow case study from beginning to end."""

from pathlib import Path

from data_prep import build_panel, print_data_summary
from eda import create_essential_eda, print_eda_summary
from forecasting import evaluate, print_evaluation, run_backtests


ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs"


def main() -> None:
    panel = build_panel()
    print_data_summary(panel)

    create_essential_eda(panel, OUTPUT_DIR)
    print_eda_summary(panel)

    forecasts = run_backtests(panel)
    tables = evaluate(forecasts, panel, OUTPUT_DIR)
    print_evaluation(tables)

    print(f"\nFour essential figures saved in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

