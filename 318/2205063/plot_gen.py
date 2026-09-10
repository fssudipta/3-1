"""
Generate all report plots from the experiment CSV files.

Reads:
    experiments/exp1_results.csv
    experiments/exp2_results.csv
    experiments/exp3_results.csv
    experiments/exp4_results.csv

Writes PNGs into:
    plots/
"""
import csv
from pathlib import Path

import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
IN_DIR = BASE_DIR / "experiments"
OUT_DIR = BASE_DIR / "plots"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def read_csv(name):
    path = IN_DIR / name
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def to_float(x):
    return float(str(x).replace("%", ""))


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT_DIR / name, dpi=150)
    plt.close(fig)
    print(f"Saved {OUT_DIR / name}")


def plot_exp1():
    rows = read_csv("exp1_results.csv")
    n = [int(r["Cities"]) for r in rows]
    greedy = [to_float(r["Greedy"]) for r in rows]
    sa_best = [to_float(r["SA Best"]) for r in rows]
    sa_avg = [to_float(r["SA Avg"]) for r in rows]
    improve = [to_float(r["Improve %"]) for r in rows]
    g_time = [to_float(r["G Time"]) for r in rows]
    sa_time = [to_float(r["SA Time"]) for r in rows]
    labels = [r["Instance"] for r in rows]

    # Tour cost: Greedy vs SA
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(n, greedy, "o-", label="Greedy Nearest Neighbor")
    ax.plot(n, sa_best, "s-", label="Simulated Annealing (Best)")
    ax.plot(n, sa_avg, "^--", label="Simulated Annealing (Avg)")
    ax.set_xlabel("Number of Cities (N)")
    ax.set_ylabel("Tour Cost")
    ax.set_title("Tour Cost: Greedy vs Simulated Annealing")
    ax.legend()
    ax.grid(True, alpha=0.3)
    save(fig, "exp1_cost_vs_n.png")

    # Execution time (log scale)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(n, g_time, "o-", label="Greedy")
    ax.plot(n, sa_time, "s-", label="Simulated Annealing")
    ax.set_yscale("log")
    ax.set_xlabel("Number of Cities (N)")
    ax.set_ylabel("Execution Time (s, log scale)")
    ax.set_title("Execution Time: Greedy vs Simulated Annealing")
    ax.legend()
    ax.grid(True, alpha=0.3, which="both")
    save(fig, "exp1_time_vs_n.png")

    # Percentage improvement per instance
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(labels, improve, color="steelblue")
    ax.bar_label(bars, fmt="%.2f%%")
    ax.set_xlabel("Instance")
    ax.set_ylabel("Improvement over Greedy (%)")
    ax.set_title("SA Improvement over Greedy by Instance")
    ax.grid(True, axis="y", alpha=0.3)
    save(fig, "exp1_improvement.png")


def plot_exp2():
    rows = read_csv("exp2_results.csv")
    t0 = [to_float(r["T0"]) for r in rows]
    best = [to_float(r["Best"]) for r in rows]
    avg = [to_float(r["Avg"]) for r in rows]
    worse = [to_float(r["Worse"]) for r in rows]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(t0, best, "o-", label="Best Cost")
    ax.plot(t0, avg, "s--", label="Avg Cost")
    ax.set_xlabel("Initial Temperature (T0)")
    ax.set_ylabel("Tour Cost")
    ax.set_title("Effect of Initial Temperature on Solution Quality")
    ax.legend()
    ax.grid(True, alpha=0.3)
    save(fig, "exp2_cost_vs_t0.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(t0, worse, "o-", color="darkorange")
    ax.set_xlabel("Initial Temperature (T0)")
    ax.set_ylabel("Worse Moves Accepted")
    ax.set_title("Worse-Move Acceptance vs Initial Temperature")
    ax.grid(True, alpha=0.3)
    save(fig, "exp2_worse_accepted_vs_t0.png")


def plot_exp3():
    rows = read_csv("exp3_results.csv")
    alpha = [to_float(r["Alpha"]) for r in rows]
    best = [to_float(r["Best"]) for r in rows]
    avg = [to_float(r["Avg"]) for r in rows]
    iters = [to_float(r["Iters"]) for r in rows]
    time_s = [to_float(r["Time"]) for r in rows]
    labels = [r["Alpha"] for r in rows]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(alpha, best, "o-", label="Best Cost")
    ax.plot(alpha, avg, "s--", label="Avg Cost")
    ax.set_xlabel("Cooling Rate (alpha)")
    ax.set_ylabel("Tour Cost")
    ax.set_title("Effect of Cooling Rate on Solution Quality")
    ax.legend()
    ax.grid(True, alpha=0.3)
    save(fig, "exp3_cost_vs_alpha.png")

    fig, ax1 = plt.subplots(figsize=(8, 5))
    ax1.bar(labels, iters, color="lightsteelblue", label="Iterations")
    ax1.set_xlabel("Cooling Rate (alpha)")
    ax1.set_ylabel("Total Iterations")
    ax2 = ax1.twinx()
    ax2.plot(labels, time_s, "o-", color="crimson", label="Time (s)")
    ax2.set_ylabel("Execution Time (s)")
    fig.suptitle("Iterations and Runtime vs Cooling Rate")
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
    save(fig, "exp3_iters_time_vs_alpha.png")


def plot_exp4():
    rows = read_csv("exp4_results.csv")
    labels = [r["Init"] for r in rows]
    best = [to_float(r["Best"]) for r in rows]
    avg = [to_float(r["Avg"]) for r in rows]
    worst = [to_float(r["Worst"]) for r in rows]

    x = range(len(labels))
    width = 0.25

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar([i - width for i in x], best, width, label="Best")
    ax.bar(list(x), avg, width, label="Avg")
    ax.bar([i + width for i in x], worst, width, label="Worst")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_xlabel("Initialization Strategy")
    ax.set_ylabel("Tour Cost")
    ax.set_title("Random vs Greedy Initialization")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)
    save(fig, "exp4_init_comparison.png")


if __name__ == "__main__":
    plot_exp1()
    plot_exp2()
    plot_exp3()
    plot_exp4()
    print(f"\nAll plots saved to: {OUT_DIR}")