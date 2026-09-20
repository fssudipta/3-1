#!/usr/bin/env bash
# Run all Mancala adversarial-search experiments required by Assignment 3.
# Usage: ./run_experiments.sh [python_file]
set -euo pipefail

PY_FILE="${1:-2205063.py}"
OUT_DIR="results"
mkdir -p "$OUT_DIR"

echo "==> Heuristic tournament (h1..h6, 100 games each, depth 5, move ordering ON)"
python3 "$PY_FILE" --mode experiment --experiment heuristics \
    --games 100 --depth 5 --verbose \
    | tee "$OUT_DIR/heuristics_depth5.txt"

echo "==> Search-strategy experiments (depth, move ordering, iterative deepening)"
python3 "$PY_FILE" --mode experiment --experiment search \
    --games 30 --time-limit 1.0 --verbose \
    | tee "$OUT_DIR/search_strategies.txt"

echo "==> Heuristic tournament repeated WITHOUT move ordering (depth 5)"
python3 "$PY_FILE" --mode experiment --experiment heuristics \
    --games 100 --depth 5 --no-move-ordering --verbose \
    | tee "$OUT_DIR/heuristics_no_ordering.txt"

echo "==> Heuristic tournament at varying fixed depths (3, 5, 7)"
for d in 3 5 7; do
    python3 "$PY_FILE" --mode experiment --experiment heuristics \
        --games 100 --depth "$d" --verbose \
        | tee "$OUT_DIR/heuristics_depth${d}.txt"
done

echo "==> Heuristic tournament with iterative deepening (time-limit 2s)"
python3 "$PY_FILE" --mode experiment --experiment heuristics \
    --games 10 --use-id --time-limit 0.8 --verbose \
    | tee "$OUT_DIR/heuristics_iterative_deepening.txt"

echo "==> All done. Results saved in ./$OUT_DIR/"
