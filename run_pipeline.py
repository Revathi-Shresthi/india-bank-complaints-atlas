"""Rebuild every data file from the PDFs, in order, then run the tests.

Run from the project folder:
    .venv\\Scripts\\python run_pipeline.py            # extract, map, tidy, test
    .venv\\Scripts\\python run_pipeline.py --load     # ...and load PostgreSQL (Docker must be running)

Each step is a separate script in src/ that can also be run on its own.
The pipeline stops at the first step that fails.
"""
import subprocess
import sys

PY = sys.executable

STEPS = [
    # 1. Extract tables from the PDFs -> data/extracted/
    "src/extract_2018_19_category.py",
    "src/extract_2019_20_category.py",
    "src/extract_2020_21_category.py",
    "src/extract_2021_22_category.py",
    "src/extract_2022_23_category.py",
    "src/extract_2023_24_category.py",
    "src/extract_2024_25_category.py",
    "src/extract_2025_26_category.py",
    "src/extract_entity_groups.py",
    "src/extract_conversion_ratio.py",
    # 2. Harmonise and stack -> data/category_mapping.csv, data/clean/
    "src/build_category_mapping.py",
    "src/build_tidy_category.py",
    "src/build_tidy_entity_groups.py",
]


def run(args):
    print(f"\n>>> {' '.join(args[1:])}", flush=True)
    if subprocess.run(args).returncode != 0:
        sys.exit(f"Stopped: {' '.join(args[1:])} failed")


def main():
    for step in STEPS:
        run([PY, step])
    if "--load" in sys.argv:
        run([PY, "src/load_postgres.py"])
    run([PY, "-m", "pytest", "-q"])   # 3. Validate everything
    print("\nPipeline finished: all steps and tests passed.")


if __name__ == "__main__":
    main()
