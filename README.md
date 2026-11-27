# Targeted sequencing analysis code

This repository contains parameterized scripts for the pblat-based target-count workflow and downstream filtering and TPM calculation.

## Contents

- `panel_run.sh`: paired-end FASTQ to pblat target counts, count matrix, filtering, and TPM workbook.
- `summary.py`: per-sample counts to a target-by-sample matrix.
- `filter.py`: blank numeric count values below a chosen threshold; writes Excel and TSV files.
- `TPM.py`: calculate TPM values from read counts and amplicon lengths. The input workbook is preserved.
- `examples/`: small reference/query examples, a target list, an amplicon-length workbook, and an illustrative count table.
- `requirements.txt` and `environment.yml`: Python environment definitions.

## Environment

Create the Python environment with Conda:

```bash
conda env create -f environment.yml
conda activate targeted-sequencing-analysis
```

Or install the Python packages into an existing environment:

```bash
python -m pip install -r requirements.txt
```

`panel_run.sh` also requires `pblat`, `fq2fa` (with the `--merge` interface used in the original workflow), `gzip`, `awk`, `sort`, and `uniq` available on `PATH`. These external command-line tools are not installed by `requirements.txt`.

## FASTQ input layout

The shell workflow expects one sample folder per sample, with paired cleaned reads named as follows:

```text
clean_reads/
  sample_01/
    sample_01_clean_1.fq.gz
    sample_01_clean_2.fq.gz
  sample_02/
    sample_02_clean_1.fq.gz
    sample_02_clean_2.fq.gz
```

Run the end-to-end workflow from a Linux or macOS shell:

```bash
bash panel_run.sh \
  --data-dir /path/to/clean_reads \
  --reference examples/db.fasta \
  --targets examples/target_name.txt \
  --amplicon-lengths examples/amplicon_lengths.xlsx \
  --output-dir results \
  --min-identity 98 \
  --min-aligned-length 80 \
  --threads 30
```

`--min-aligned-length` retains the original pblat parsing rule: the first PSL field must be strictly greater than the supplied value. `--count-threshold` defaults to 100. Counts below that threshold are blanked by `filter.py`; `TPM.py` retains counts strictly greater than `--min-reads`.

The matrix keeps the original sample-label rule: it uses the part of the sample folder name after the final underscore. Make sure that part is unique across samples. The reference FASTA record IDs must match the names in `target_name.txt`. Each target name appears once per line, without the leading `>` and without a header row. The length workbook must contain `target` and `amplicon_length` columns on its first worksheet. Targets absent from the length table use `--default-amplicon-length` (default 200).

## Run the Python steps separately

The included `pblat_counts_example.tsv` is illustrative input for `summary.py`; its counts are not sequencing results.

```bash
python summary.py \
  --input examples/pblat_counts_example.tsv \
  --targets examples/target_name.txt \
  --output-tsv work/count_matrix.tsv \
  --output-xlsx work/count_matrix.xlsx

python filter.py \
  --input work/count_matrix.xlsx \
  --output work/filtered_counts.xlsx \
  --threshold 100

python TPM.py \
  --reads work/filtered_counts.xlsx \
  --amplicon-lengths examples/amplicon_lengths.xlsx \
  --output work/tpm_results.xlsx \
  --length-column amplicon_length \
  --min-reads 100 \
  --default-amplicon-length 200
```

The FASTA examples are included to show file format and naming. `examples/db.fasta` is only the small sequence set supplied with this package; replace it and `target_name.txt` with the complete reference and matching target list for the actual panel.

## Manuscript sharing

This package is code and example material only; original sequencing reads should be deposited separately in an appropriate public sequence repository (for example, SRA, ENA, DDBJ, or GSA). For Springer Nature submissions, publish a public GitHub repository and archive the analysis version as a Zenodo release to obtain a persistent DOI; cite the repository link and DOI in the manuscript's code availability information.

