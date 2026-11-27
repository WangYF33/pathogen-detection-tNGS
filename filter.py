#!/usr/bin/env python3
"""Blank numeric read-count cells below a threshold and export Excel plus TSV."""
import argparse
from pathlib import Path

import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Input count-matrix .xlsx file")
    parser.add_argument("--output", required=True, help="Output filtered .xlsx file")
    parser.add_argument("--threshold", type=float, default=100,
                        help="Numeric values below this threshold become blank (default: 100)")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_excel(args.input, engine="openpyxl")
    numeric_columns = df.select_dtypes(include="number").columns
    df.loc[:, numeric_columns] = df[numeric_columns].where(
        df[numeric_columns] >= args.threshold, ""
    )
    df.to_excel(output, index=False, engine="openpyxl")
    tsv_output = output.with_suffix(".tsv")
    df.to_csv(tsv_output, sep="\t", index=False)
    print(f"Excel: {output}")
    print(f"TSV:   {tsv_output}")


if __name__ == "__main__":
    main()
