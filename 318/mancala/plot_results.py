#!/usr/bin/env python3
"""
Parse Mancala experiment logs produced by run_experiments.sh / 2205063.py
and generate clear, presentation-ready visualisations.

Usage:
    python3 plot_results.py
    python3 plot_results.py --results-dir results --out-dir results/plots
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Dict, List

import matplotlib
import matplotlib.pyplot as plt
import numpy as np


PALETTE = {
    "a": "#2E86AB",       
    "b": "#E8613C",       
    "draw": "#B0B7C3",    
    "accent": "#6C63FF",  
    "grid": "#D8DCE3",
    "text": "#2B2F36",
}

matplotlib.rcParams.update({
    "figure.figsize": (10, 6),
    "figure.dpi": 140,
    "savefig.dpi": 160,
    "savefig.bbox": "tight",
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "axes.edgecolor": PALETTE["grid"],
    "axes.linewidth": 1.0,
    "axes.axisbelow": True,
    "legend.fontsize": 9,
    "legend.frameon": False,
    "text.color": PALETTE["text"],
    "axes.labelcolor": PALETTE["text"],
    "xtick.color": PALETTE["text"],
    "ytick.color": PALETTE["text"],
})


# Parsing helpers

MATCH_RE = re.compile(
    r"(?P<a>h\d+|advanced)\s+vs\s+(?P<b>h\d+|advanced)\s*:\s*"
    r"(?P<wa>\d+)\s*-\s*(?P<wb>\d+)\s*-\s*(?P<d>\d+)\s*"
    r"\(win-rate\s+(?P<a2>h\d+|advanced):\s*(?P<rate>[\d.]+)%\)",
    re.IGNORECASE,
)

# Alternative line format printed during the run (before the summary block)
LIVE_RE = re.compile(
    r"\s*(?P<a>h\d+|advanced):\s*(?P<wa>\d+)\s*\|\s*"
    r"(?P<b>h\d+|advanced):\s*(?P<wb>\d+)\s*\|\s*"
    r"draws:\s*(?P<d>\d+)\s*\|\s*"
    r"win-rate\s+(?P<a2>h\d+|advanced):\s*(?P<rate>[\d.]+)%",
    re.IGNORECASE,
)

SEARCH_RE = re.compile(
    r"(?P<label>.+?)\s*\|\s*(?P<h>h\d+)\s+vs\s+(?P<h2>h\d+)\s*\|\s*(?P<games>\d+)\s+games",
    re.IGNORECASE,
)

SEARCH_RESULT_RE = re.compile(
    r"A wins:\s*(?P<wa>\d+)\s*\|\s*"
    r"B wins:\s*(?P<wb>\d+)\s*\|\s*"
    r"draws:\s*(?P<d>\d+)\s*\|\s*"
    r"avg nodes:\s*(?P<nodes>[\d.]+)",
    re.IGNORECASE,
)

DEPTH_FROM_NAME = re.compile(r"depth(\d+)", re.IGNORECASE)


def parse_heuristic_file(path: Path) -> List[Dict]:
    """Return list of match dicts from a heuristics_* log."""
    text = path.read_text(encoding="utf-8", errors="replace")
    results = []
    seen = set()

    for regex in (MATCH_RE, LIVE_RE):
        for m in regex.finditer(text):
            key = (m.group("a").lower(), m.group("b").lower())
            if key in seen:
                continue
            seen.add(key)
            results.append({
                "a": m.group("a").lower(),
                "b": m.group("b").lower(),
                "wins_a": int(m.group("wa")),
                "wins_b": int(m.group("wb")),
                "draws": int(m.group("d")),
                "win_rate_a": float(m.group("rate")) / 100.0,
                "source": path.name,
            })
    return results


def parse_search_file(path: Path) -> List[Dict]:
    """Return list of search-experiment dicts."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    results = []
    i = 0
    while i < len(lines):
        m = SEARCH_RE.search(lines[i])
        if m:
            label = m.group("label").strip()
            for j in range(i + 1, min(i + 6, len(lines))):
                rm = SEARCH_RESULT_RE.search(lines[j])
                if rm:
                    results.append({
                        "label": label,
                        "wins_a": int(rm.group("wa")),
                        "wins_b": int(rm.group("wb")),
                        "draws": int(rm.group("d")),
                        "avg_nodes": float(rm.group("nodes")),
                        "source": path.name,
                    })
                    break
        i += 1
    return results


def discover_files(results_dir: Path) -> Dict[str, Path]:
    files = {}
    for p in sorted(results_dir.glob("*.txt")):
        files[p.stem.lower()] = p
    return files


# plot helpers

def _style_axes(ax) -> None:
    ax.grid(axis="y", color=PALETTE["grid"], linewidth=0.9, zorder=0)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def _save(fig, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_path, facecolor="white")
    plt.close(fig)
    print(f"  saved {out_path}")


def plot_matchup_bars(matches: List[Dict], title: str, out_path: Path) -> None:
    """Grouped bar chart: wins_a / wins_b / draws for each pair."""
    if not matches:
        print(f"  skip (no data): {title}")
        return

    labels = [f"{m['a']} vs {m['b']}" for m in matches]
    wa = [m["wins_a"] for m in matches]
    wb = [m["wins_b"] for m in matches]
    dr = [m["draws"] for m in matches]

    x = np.arange(len(labels))
    width = 0.25

    fig, ax = plt.subplots(figsize=(max(10, len(labels) * 1.15), 6))
    ax.bar(x - width, wa, width, label="Wins A", color=PALETTE["a"], zorder=3, edgecolor="white", linewidth=0.6)
    ax.bar(x, wb, width, label="Wins B", color=PALETTE["b"], zorder=3, edgecolor="white", linewidth=0.6)
    ax.bar(x + width, dr, width, label="Draws", color=PALETTE["draw"], zorder=3, edgecolor="white", linewidth=0.6)

    ax.set_ylabel("Number of games")
    ax.set_title(title, pad=14)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=30, ha="right")
    ax.legend(loc="upper right", ncol=3)
    _style_axes(ax)

    for i, m in enumerate(matches):
        total = m["wins_a"] + m["wins_b"] + m["draws"]
        if total:
            rate = m["wins_a"] / total
            ax.text(i, max(wa[i], wb[i], dr[i]) + total * 0.02,
                     f"{rate:.0%}", ha="center", va="bottom",
                     fontsize=8.5, color=PALETTE["text"], fontweight="bold")

    _save(fig, out_path)


def plot_winrate_heatmap(matches: List[Dict], title: str, out_path: Path) -> None:
    """Heatmap of win-rate of row heuristic vs column heuristic."""
    if not matches:
        print(f"  skip (no data): {title}")
        return

    heuristics = sorted({m["a"] for m in matches} | {m["b"] for m in matches})
    n = len(heuristics)
    idx = {h: i for i, h in enumerate(heuristics)}

    mat = np.full((n, n), np.nan)
    for m in matches:
        i, j = idx[m["a"]], idx[m["b"]]
        mat[i, j] = m["win_rate_a"]
        if np.isnan(mat[j, i]):
            mat[j, i] = 1.0 - m["win_rate_a"]

    fig, ax = plt.subplots(figsize=(7, 6))
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
        "diverging", ["#E8613C", "#F4F1EA", "#2E86AB"]
    )
    im = ax.imshow(mat, cmap=cmap, vmin=0, vmax=1, aspect="equal")

    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(heuristics)
    ax.set_yticklabels(heuristics)
    ax.set_xlabel("Opponent")
    ax.set_ylabel("Player (row)")
    ax.set_title(title, pad=14)
    ax.set_xticks(np.arange(n + 1) - 0.5, minor=True)
    ax.set_yticks(np.arange(n + 1) - 0.5, minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", bottom=False, left=False)

    for i in range(n):
        for j in range(n):
            if not np.isnan(mat[i, j]):
                txt_color = "white" if abs(mat[i, j] - 0.5) > 0.28 else PALETTE["text"]
                ax.text(j, i, f"{mat[i, j]:.0%}", ha="center", va="center",
                         color=txt_color, fontsize=9.5, fontweight="bold")

    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="Win rate of row")
    cbar.outline.set_visible(False)
    _save(fig, out_path)


def plot_depth_comparison(depth_data: Dict[int, List[Dict]], out_path: Path) -> None:
    """For each matchup, show win-rate of A across different depths."""
    if not depth_data:
        print("  skip depth comparison (no data)")
        return

    all_pairs = set()
    for matches in depth_data.values():
        for m in matches:
            all_pairs.add((m["a"], m["b"]))
    pairs = sorted(all_pairs)
    depths = sorted(depth_data.keys())

    fig, ax = plt.subplots(figsize=(max(10, len(pairs) * 0.95), 6))
    x = np.arange(len(pairs))
    width = 0.8 / max(len(depths), 1)
    shades = plt.cm.Blues(np.linspace(0.45, 0.9, len(depths)))

    for k, d in enumerate(depths):
        rates = []
        for a, b in pairs:
            rate = next((m["win_rate_a"] for m in depth_data[d]
                         if m["a"] == a and m["b"] == b), 0.0)
            rates.append(rate)
        offset = (k - (len(depths) - 1) / 2) * width
        ax.bar(x + offset, rates, width, label=f"depth {d}", color=shades[k],
               zorder=3, edgecolor="white", linewidth=0.5)

    ax.set_ylabel("Win rate of first heuristic")
    ax.set_title("Effect of search depth on heuristic strength", pad=14)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{a} vs {b}" for a, b in pairs], rotation=30, ha="right")
    ax.set_ylim(0, 1.08)
    ax.axhline(0.5, color=PALETTE["text"], linestyle="--", linewidth=0.9, alpha=0.5, zorder=2)
    ax.legend()
    _style_axes(ax)
    _save(fig, out_path)


def plot_ordering_comparison(with_ord: List[Dict], without_ord: List[Dict], out_path: Path) -> None:
    """Side-by-side win-rates with vs without move ordering."""
    if not with_ord or not without_ord:
        print("  skip ordering comparison (missing data)")
        return

    pairs, rates_on, rates_off = [], [], []
    for m in with_ord:
        key = (m["a"], m["b"])
        for n in without_ord:
            if (n["a"], n["b"]) == key:
                pairs.append(f"{m['a']} vs {m['b']}")
                rates_on.append(m["win_rate_a"])
                rates_off.append(n["win_rate_a"])
                break

    if not pairs:
        print("  skip ordering comparison (no common pairs)")
        return

    x = np.arange(len(pairs))
    width = 0.35
    fig, ax = plt.subplots(figsize=(max(10, len(pairs) * 0.95), 6))
    ax.bar(x - width / 2, rates_on, width, label="Move ordering ON",
           color=PALETTE["a"], zorder=3, edgecolor="white", linewidth=0.6)
    ax.bar(x + width / 2, rates_off, width, label="Move ordering OFF",
           color=PALETTE["accent"], zorder=3, edgecolor="white", linewidth=0.6)

    ax.set_ylabel("Win rate of first heuristic")
    ax.set_title("Impact of move ordering on win rates (depth 5)", pad=14)
    ax.set_xticks(x)
    ax.set_xticklabels(pairs, rotation=30, ha="right")
    ax.set_ylim(0, 1.08)
    ax.axhline(0.5, color=PALETTE["text"], linestyle="--", linewidth=0.9, alpha=0.5, zorder=2)
    ax.legend()
    _style_axes(ax)
    _save(fig, out_path)


def plot_search_strategies(search_results: List[Dict], out_path: Path) -> None:
    if not search_results:
        print("  skip search strategies (no data)")
        return

    labels = [r["label"] for r in search_results]
    wa = [r["wins_a"] for r in search_results]
    wb = [r["wins_b"] for r in search_results]
    dr = [r["draws"] for r in search_results]
    nodes = [r["avg_nodes"] for r in search_results]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

    x = np.arange(len(labels))
    width = 0.25
    ax1.bar(x - width, wa, width, label="Wins A", color=PALETTE["a"], zorder=3, edgecolor="white", linewidth=0.6)
    ax1.bar(x, wb, width, label="Wins B", color=PALETTE["b"], zorder=3, edgecolor="white", linewidth=0.6)
    ax1.bar(x + width, dr, width, label="Draws", color=PALETTE["draw"], zorder=3, edgecolor="white", linewidth=0.6)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=22, ha="right")
    ax1.set_ylabel("Games")
    ax1.set_title("Search strategy — win counts", pad=12)
    ax1.legend()
    _style_axes(ax1)

    ax2.bar(x, nodes, color=PALETTE["accent"], zorder=3, edgecolor="white", linewidth=0.6)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, rotation=22, ha="right")
    ax2.set_ylabel("Average nodes expanded")
    ax2.set_title("Search strategy — computational cost", pad=12)
    _style_axes(ax2)

    _save(fig, out_path)


def plot_id_vs_fixed(fixed: List[Dict], id_results: List[Dict], out_path: Path) -> None:
    """Compare fixed-depth vs iterative-deepening win rates for common pairs."""
    if not fixed or not id_results:
        print("  skip ID vs fixed (missing data)")
        return

    pairs, r_fixed, r_id = [], [], []
    for m in fixed:
        key = (m["a"], m["b"])
        for n in id_results:
            if (n["a"], n["b"]) == key:
                pairs.append(f"{m['a']} vs {m['b']}")
                r_fixed.append(m["win_rate_a"])
                r_id.append(n["win_rate_a"])
                break

    if not pairs:
        print("  skip ID vs fixed (no common pairs)")
        return

    x = np.arange(len(pairs))
    width = 0.35
    fig, ax = plt.subplots(figsize=(max(10, len(pairs) * 0.95), 6))
    ax.bar(x - width / 2, r_fixed, width, label="Fixed depth 5",
           color=PALETTE["a"], zorder=3, edgecolor="white", linewidth=0.6)
    ax.bar(x + width / 2, r_id, width, label="Iterative deepening (2 s)",
           color=PALETTE["accent"], zorder=3, edgecolor="white", linewidth=0.6)
    ax.set_ylabel("Win rate of first heuristic")
    ax.set_title("Fixed depth vs iterative deepening", pad=14)
    ax.set_xticks(x)
    ax.set_xticklabels(pairs, rotation=30, ha="right")
    ax.set_ylim(0, 1.08)
    ax.axhline(0.5, color=PALETTE["text"], linestyle="--", linewidth=0.9, alpha=0.5, zorder=2)
    ax.legend()
    _style_axes(ax)
    _save(fig, out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot Mancala experiment results")
    parser.add_argument("--results-dir", default="results",
                        help="directory containing the .txt log files (matches run_experiments.sh)")
    parser.add_argument("--out-dir", default="results/plots",
                        help="directory where PNG plots will be written")
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not results_dir.is_dir():
        print(f"Results directory '{results_dir}' not found.")
        print("Run ./run_experiments.sh first.")
        return

    files = discover_files(results_dir)
    print(f"Found {len(files)} log file(s) in {results_dir}")

    # ---- Heuristic tournaments at various depths ----
    depth_data: Dict[int, List[Dict]] = {}
    for name, path in files.items():
        m = DEPTH_FROM_NAME.search(name)
        if m and "ordering" not in name and "iterative" not in name:
            d = int(m.group(1))
            depth_data[d] = parse_heuristic_file(path)
            print(f"  depth {d}: {len(depth_data[d])} matchups from {path.name}")

    if 5 in depth_data:
        plot_matchup_bars(
            depth_data[5],
            "Heuristic tournament — depth 5 (move ordering ON)",
            out_dir / "01_heuristics_depth5_bars.png",
        )
        plot_winrate_heatmap(
            depth_data[5],
            "Win-rate heatmap — depth 5",
            out_dir / "02_heuristics_depth5_heatmap.png",
        )

    if len(depth_data) >= 2:
        plot_depth_comparison(depth_data, out_dir / "03_depth_comparison.png")

    # ---- Move-ordering comparison ----
    with_ord = depth_data.get(5, [])
    without_ord = []
    for name, path in files.items():
        if "no_ordering" in name or "no-ordering" in name:
            without_ord = parse_heuristic_file(path)
            print(f"  no-ordering: {len(without_ord)} matchups from {path.name}")
            break

    if with_ord and without_ord:
        plot_ordering_comparison(with_ord, without_ord, out_dir / "04_move_ordering_comparison.png")

    # ---- Iterative deepening ----
    id_results = []
    for name, path in files.items():
        if "iterative" in name or "id" in name:
            id_results = parse_heuristic_file(path)
            print(f"  iterative deepening: {len(id_results)} matchups from {path.name}")
            break

    if with_ord and id_results:
        plot_id_vs_fixed(with_ord, id_results, out_dir / "05_fixed_vs_iterative_deepening.png")

    # ---- Search strategy experiments ----
    search_results = []
    for name, path in files.items():
        if "search" in name:
            search_results = parse_search_file(path)
            print(f"  search strategies: {len(search_results)} experiments from {path.name}")
            break

    if search_results:
        plot_search_strategies(search_results, out_dir / "06_search_strategies.png")

    # ---- Summary table as text for the report ----
    summary_path = out_dir / "summary.txt"
    with summary_path.open("w", encoding="utf-8") as f:
        f.write("Mancala Experiment Summary\n")
        f.write("=" * 60 + "\n\n")
        for d, matches in sorted(depth_data.items()):
            f.write(f"--- Depth {d} ---\n")
            for m in matches:
                f.write(
                    f"  {m['a']:4s} vs {m['b']:4s} : "
                    f"{m['wins_a']:3d}-{m['wins_b']:3d}-{m['draws']:3d}  "
                    f"(win-rate {m['a']}: {m['win_rate_a']:.1%})\n"
                )
            f.write("\n")
        if without_ord:
            f.write("--- Depth 5, NO move ordering ---\n")
            for m in without_ord:
                f.write(
                    f"  {m['a']:4s} vs {m['b']:4s} : "
                    f"{m['wins_a']:3d}-{m['wins_b']:3d}-{m['draws']:3d}  "
                    f"(win-rate {m['a']}: {m['win_rate_a']:.1%})\n"
                )
            f.write("\n")
        if id_results:
            f.write("--- Iterative deepening ---\n")
            for m in id_results:
                f.write(
                    f"  {m['a']:4s} vs {m['b']:4s} : "
                    f"{m['wins_a']:3d}-{m['wins_b']:3d}-{m['draws']:3d}  "
                    f"(win-rate {m['a']}: {m['win_rate_a']:.1%})\n"
                )
            f.write("\n")
        if search_results:
            f.write("--- Search strategies ---\n")
            for r in search_results:
                f.write(
                    f"  {r['label']}: "
                    f"{r['wins_a']}-{r['wins_b']}-{r['draws']}  "
                    f"(avg nodes {r['avg_nodes']:.0f})\n"
                )
    print(f"  saved {summary_path}")
    print("\nAll plots written to", out_dir.resolve())


if __name__ == "__main__":
    main()