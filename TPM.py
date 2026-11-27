#!/usr/bin/env python3
"""Calculate TPM values from a target-by-sample read-count workbook."""
import argparse
import re
from pathlib import Path

import pandas as pd


def safe_sheet_suffix(value, max_len=20):
    value = str(value).replace("\n", " ").replace("\r", " ").strip()
    value = re.sub(r"[\(\uFF08].*?[\)\uFF09]", "", value)
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff_-]+", "_", value).strip("_")
    return (value or "sheet")[:max_len]


def read_amplicon_lengths(path, target_column, length_column):
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        lengths = pd.read_csv(path)
    elif suffix in (".tsv", ".txt"):
        lengths = pd.read_csv(path, sep="\t")
    else:
        lengths = pd.read_excel(path, engine="openpyxl")
    return dict(zip(lengths[target_column].astype(str), lengths[length_column]))


def read_reads_data(path, sheet_name):
    return pd.read_excel(path, sheet_name=sheet_name, header=None, engine="openpyxl")


def process_reads_data(reads_df, min_reads):
    header_row = reads_df.iloc[0].values
    samples = [
        {"sample_id": str(sample_id), "col_index": index}
        for index, sample_id in enumerate(header_row[1:], 1)
    ]
    records = []
    for row_index in range(1, len(reads_df)):
        target = reads_df.iloc[row_index, 0]
        if pd.isna(target):
            continue
        for sample in samples:
            value = reads_df.iloc[row_index, sample["col_index"]]
            if pd.isna(value) or value == "":
                continue
            try:
                reads = float(value)
            except (ValueError, TypeError):
                continue
            if reads > min_reads:
                records.append({
                    "target_gene": target,
                    "sample_id": sample["sample_id"],
                    "reads": reads,
                })
    return pd.DataFrame(records), samples


def calculate_tpm(reads_df, amplicon_lengths, default_amplicon_length):
    if reads_df.empty:
        return reads_df
    df = reads_df.copy()
    df["amplicon_length"] = df["target_gene"].astype(str).map(amplicon_lengths)
    df["amplicon_length"] = df["amplicon_length"].fillna(default_amplicon_length)
    df["rpk"] = df.apply(
        lambda row: row["reads"] / (row["amplicon_length"] / 1000)
        if row["amplicon_length"] > 0 and row["reads"] > 0 else 0,
        axis=1,
    )
    totals = df.groupby("sample_id", as_index=False)["rpk"].sum()
    totals.rename(columns={"rpk": "total_rpk"}, inplace=True)
    df = df.merge(totals, on="sample_id", how="left")
    df["tpm"] = df.apply(
        lambda row: row["rpk"] / row["total_rpk"] * 1e6 if row["total_rpk"] > 0 else 0,
        axis=1,
    )
    return df.drop(columns=["rpk", "total_rpk"])


def create_tpm_output_table(tpm_df, original_df, samples):
    output_df = original_df.copy()
    for row_index in range(1, len(original_df)):
        target = original_df.iloc[row_index, 0]
        if pd.isna(target):
            continue
        for sample in samples:
            match = tpm_df[
                (tpm_df["target_gene"] == target)
                & (tpm_df["sample_id"] == sample["sample_id"])
            ]
            output_df.iloc[row_index, sample["col_index"]] = (
                round(float(match.iloc[0]["tpm"]), 2) if not match.empty else 0
            )
    return output_df


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reads", required=True, help="Input target-by-sample count matrix .xlsx")
    parser.add_argument("--amplicon-lengths", required=True, help="Amplicon-length .xlsx, .csv or .tsv")
    parser.add_argument("--output", required=True, help="Output .xlsx; input workbook is not overwritten")
    parser.add_argument("--target-column", default="target", help="Target-name column (default: target)")
    parser.add_argument("--length-column", default="amplicon_length", help="Length column (default: amplicon_length)")
    parser.add_argument("--min-reads", type=float, default=100,
                        help="Keep read counts strictly greater than this value (default: 100)")
    parser.add_argument("--default-amplicon-length", type=float, default=200,
                        help="Length used for targets missing from the length table (default: 200)")
    args = parser.parse_args()

    reads_path = Path(args.reads)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheets = pd.ExcelFile(reads_path, engine="openpyxl").sheet_names
    lengths = read_amplicon_lengths(args.amplicon_lengths, args.target_column, args.length_column)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for sheet_name in sheets:
            original_df = read_reads_data(reads_path, sheet_name)
            original_df.to_excel(writer, sheet_name=sheet_name, index=False, header=False)
            reads_df, samples = process_reads_data(original_df, args.min_reads)
            if reads_df.empty:
                continue
            tpm_df = calculate_tpm(reads_df, lengths, args.default_amplicon_length)
            output_df = create_tpm_output_table(tpm_df, original_df, samples)
            suffix = safe_sheet_suffix(sheet_name)
            output_df.to_excel(writer, sheet_name=f"TPM\u7ed3\u679c_{suffix}", index=False, header=False)
            tpm_df.to_excel(writer, sheet_name=f"TPM\u8be6\u7ec6\u6570\u636e_{suffix}", index=False)

    print(f"TPM workbook: {output_path}")


if __name__ == "__main__":
    main()

