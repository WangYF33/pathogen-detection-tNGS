#!/usr/bin/env python3
"""Build a target-by-sample count matrix from per-sample target counts."""
import argparse
import re
from pathlib import Path

import pandas as pd


def natural_sort_key(value):
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", str(value))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Tab-separated sample_name/reads_counts/gene_name file")
    parser.add_argument("--targets", required=True, help="One target name per line; no header")
    parser.add_argument("--output-tsv", required=True, help="Output count matrix .tsv file")
    parser.add_argument("--output-xlsx", required=True, help="Output count matrix .xlsx file")
    args = parser.parse_args()

    input_df = pd.read_csv(args.input, sep="\t")
    input_df["reads_counts"] = pd.to_numeric(input_df["reads_counts"], errors="coerce")
    targets = pd.read_csv(args.targets, sep="\t", header=None, names=["target"], comment="#")
    input_df["clean_sample"] = input_df["sample_name"].astype(str).str.rsplit("_", n=1).str[-1]
    pivot = input_df.pivot(index="gene_name", columns="clean_sample", values="reads_counts")
    result = targets.set_index("target").join(pivot, how="left").reset_index().fillna(0)
    sample_columns = sorted(
        [column for column in result.columns if column != "target"],
        key=natural_sort_key,
    )
    result = result[["target"] + sample_columns]

    for output_path in (args.output_tsv, args.output_xlsx):
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output_tsv, sep="\t", index=False)
    result.to_excel(args.output_xlsx, index=False, engine="openpyxl")
    print(f"TSV:   {args.output_tsv}")
    print(f"Excel: {args.output_xlsx}")


if __name__ == "__main__":
    main()
