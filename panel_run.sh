#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR=""
REFERENCE=""
TARGETS=""
AMPLICON_LENGTHS=""
OUTPUT_DIR=""
MIN_IDENTITY="98"
MIN_ALIGNED_LENGTH="80"
THREADS="30"
COUNT_THRESHOLD="100"
DEFAULT_AMPLICON_LENGTH="200"
LENGTH_COLUMN="amplicon_length"
PYTHON="python3"
PBLAT="pblat"
FQ2FA="fq2fa"

usage() {
    cat <<'EOF'
Usage:
  bash panel_run.sh --data-dir DIR --reference FILE --targets FILE \\
    --amplicon-lengths FILE --output-dir DIR [options]

Options:
  --min-identity N             pblat identity threshold (default: 98)
  --min-aligned-length N        Minimum psl matches value, strict greater-than (default: 80)
  --threads N                   pblat threads (default: 30)
  --count-threshold N           Blank counts below this value (default: 100)
  --default-amplicon-length N   Fallback length for unmatched targets (default: 200)
  --length-column NAME          Length-table column (default: amplicon_length)
  --python COMMAND              Python executable (default: python3)
  --pblat COMMAND               pblat executable (default: pblat)
  --fq2fa COMMAND               FASTQ-to-FASTA executable (default: fq2fa)
EOF
}

while (($#)); do
    case "$1" in
        --data-dir) DATA_DIR="$2"; shift 2 ;;
        --reference) REFERENCE="$2"; shift 2 ;;
        --targets) TARGETS="$2"; shift 2 ;;
        --amplicon-lengths) AMPLICON_LENGTHS="$2"; shift 2 ;;
        --output-dir) OUTPUT_DIR="$2"; shift 2 ;;
        --min-identity) MIN_IDENTITY="$2"; shift 2 ;;
        --min-aligned-length) MIN_ALIGNED_LENGTH="$2"; shift 2 ;;
        --threads) THREADS="$2"; shift 2 ;;
        --count-threshold) COUNT_THRESHOLD="$2"; shift 2 ;;
        --default-amplicon-length) DEFAULT_AMPLICON_LENGTH="$2"; shift 2 ;;
        --length-column) LENGTH_COLUMN="$2"; shift 2 ;;
        --python) PYTHON="$2"; shift 2 ;;
        --pblat) PBLAT="$2"; shift 2 ;;
        --fq2fa) FQ2FA="$2"; shift 2 ;;
        -h|--help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
done

: "${DATA_DIR:?Pass --data-dir}"
: "${REFERENCE:?Pass --reference}"
: "${TARGETS:?Pass --targets}"
: "${AMPLICON_LENGTHS:?Pass --amplicon-lengths}"
: "${OUTPUT_DIR:?Pass --output-dir}"

mkdir -p "$OUTPUT_DIR/fastq" "$OUTPUT_DIR/queries" "$OUTPUT_DIR/alignments" "$OUTPUT_DIR/counts"
COUNTS_TSV="$OUTPUT_DIR/pblat_counts.tsv"
printf 'sample_name\treads_counts\tgene_name\n' > "$COUNTS_TSV"

for read1 in "$DATA_DIR"/*/*_clean_1.fq.gz; do
    [[ -f "$read1" ]] || continue
    sample_dir="$(dirname "$read1")"
    read1_name="$(basename "$read1")"
    sample="${read1_name%_clean_1.fq.gz}"
    read2="$sample_dir/${sample}_clean_2.fq.gz"
    fastq1="$OUTPUT_DIR/fastq/${sample}_1.fq"
    fastq2="$OUTPUT_DIR/fastq/${sample}_2.fq"
    query="$OUTPUT_DIR/queries/${sample}.fa"
    alignment="$OUTPUT_DIR/alignments/${sample}.fa.pblat"
    counts="$OUTPUT_DIR/counts/${sample}.pblat.count"

    gzip -dc "$read1" > "$fastq1"
    gzip -dc "$read2" > "$fastq2"
    "$FQ2FA" --merge "$fastq1" "$fastq2" "$query"
    "$PBLAT" "-threads=$THREADS" "-minIdentity=$MIN_IDENTITY" "$REFERENCE" "$query" "$alignment"

    tail -n +6 "$alignment" \
        | awk -v min_len="$MIN_ALIGNED_LENGTH" '$1 > min_len {print $14}' \
        | sort | uniq -c > "$counts"
    awk -v sample="$sample" '{print sample "\t" $1 "\t" $2}' "$counts" >> "$COUNTS_TSV"
done

"$PYTHON" "$SCRIPT_DIR/summary.py" \
    --input "$COUNTS_TSV" --targets "$TARGETS" \
    --output-tsv "$OUTPUT_DIR/count_matrix.tsv" \
    --output-xlsx "$OUTPUT_DIR/count_matrix.xlsx"
"$PYTHON" "$SCRIPT_DIR/filter.py" \
    --input "$OUTPUT_DIR/count_matrix.xlsx" \
    --output "$OUTPUT_DIR/filtered_counts.xlsx" \
    --threshold "$COUNT_THRESHOLD"
"$PYTHON" "$SCRIPT_DIR/TPM.py" \
    --reads "$OUTPUT_DIR/filtered_counts.xlsx" \
    --amplicon-lengths "$AMPLICON_LENGTHS" \
    --output "$OUTPUT_DIR/tpm_results.xlsx" \
    --length-column "$LENGTH_COLUMN" \
    --min-reads "$COUNT_THRESHOLD" \
    --default-amplicon-length "$DEFAULT_AMPLICON_LENGTH"

echo "Results written to: $OUTPUT_DIR"

