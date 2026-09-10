from pathlib import Path
import csv
import statistics
import time
import math
from solver import (
    readInput,
    calculateTourCost,
    greedyTSP,
    simulatedAnnealing,
    validateTour,
    printResults,
)

BASE_DIR = Path(__file__).resolve().parent
IN_DIR = BASE_DIR / "inputs"
OUT_DIR = BASE_DIR / "experiments"
OUT_DIR.mkdir(parents=True, exist_ok=True)

# All instances to test
INSTANCES = [
    {"name": "instance_10", "n": 10, "opt": None},
    {"name": "instance_20", "n": 20, "opt": None},
    {"name": "eil51", "n": 51, "opt": 426},
    {"name": "eil76", "n": 76, "opt": 538},
    {"name": "kroA100", "n": 100, "opt": 21282},
    {"name": "kroA150", "n": 150, "opt": 26524},
    {"name": "kroA200", "n": 200, "opt": 29368},
]

DEFAULT_ALPHA = 0.995
DEFAULT_TMIN = 0.001
DEFAULT_ITERS_PER_TEMP = 100
DEFAULT_MAX_ITERS = 100000
RUNS = 5


def load_instance(name):
    path = IN_DIR / f"{name}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}")
    n, cost = readInput(str(path))
    return n, cost


def calculate_adaptive_T0(cost):
    n = len(cost)
    edges = [cost[i][j] for i in range(n) for j in range(n) if i != j]
    if not edges:
        return 100.0

    # accept a move with delta = avg_edge / 2 with approx 50% probability
    avg_edge = sum(edges) / len(edges)
    # P = exp(-delta / T0) = 0.5  =>  T0 = delta / ln(2)
    delta_estimate = avg_edge * 0.2  # 20% of average edge cost
    return max(10.0, delta_estimate / math.log(2))


def write_csv(filename, rows, fieldnames):
    path = OUT_DIR / filename
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(filename, title, headers, rows):
    path = OUT_DIR / filename
    with path.open("w", encoding="utf-8") as f:
        f.write(f"# {title}\n\n")
        f.write("| " + " | ".join(headers) + " |\n")
        f.write("| " + " | ".join(["---"] * len(headers)) + " |\n")
        for row in rows:
            f.write("| " + " | ".join(str(x) for x in row) + " |\n")


def run_sa(n, cost, initial_tour, T0, alpha, seed, max_iters=DEFAULT_MAX_ITERS):
    """thin wrapper so every experiment calls simulatedAnnealing with the
    exact keyword names solver.py actually defines."""
    if T0 > 0.001:
        num_temp_steps = int(math.ceil(math.log(0.001 / T0) / math.log(alpha)))
    else:
        num_temp_steps = 100

    iters_per_temp = 100  # Or scale with N: e.g., max(100, N)
    required_max_iters = num_temp_steps * iters_per_temp
    return simulatedAnnealing(
        n,
        cost,
        initial_tour=initial_tour,
        T0=T0,
        alpha=alpha,
        Tmin=DEFAULT_TMIN,
        iters_per_temp=DEFAULT_ITERS_PER_TEMP,
        max_iters=max_iters,
        seed=seed,
    )


def verify_samples():
    print("=== Sample Verification ===")
    samples = [("sample1", 94.0), ("sample2", 38.0)]
    for name, expected in samples:
        n, cost = load_instance(name)
        g_tour, g_cost = greedyTSP(n, cost, start=0)
        assert validateTour(g_tour, n), f"Invalid tour for {name}"
        assert (
            abs(g_cost - expected) < 1e-6
        ), f"{name}: expected {expected}, got {g_cost}"
        print(f"{name}: N={n}, Cost={g_cost} (Expected: {expected})")
    print()


def experiment1():
    # Experiment 1: Greedy vs SA with adaptive T0
    print("=== Experiment 1: Greedy vs Simulated Annealing ===")
    rows_csv = []
    rows_md = []

    for item in INSTANCES:
        name = item["name"]
        path = IN_DIR / f"{name}.txt"
        if not path.exists():
            print(f"Skipping {name}: input file not found ({path})")
            continue

        n, cost = load_instance(name)

        # Greedy
        t0 = time.perf_counter()
        g_tour, g_cost = greedyTSP(n, cost, start=0)
        g_time = time.perf_counter() - t0
        assert validateTour(g_tour, n), f"Invalid greedy tour for {name}"

        # Adaptive T0
        adaptive_T0 = calculate_adaptive_T0(cost)

        # SA - 5 runs
        sa_results = []
        for r in range(RUNS):
            result = run_sa(
                n, cost, g_tour[:], adaptive_T0, DEFAULT_ALPHA, seed=10000 + r + n
            )
            assert validateTour(result["tour"], n), f"Invalid SA tour for {name}"
            sa_results.append(result)

        costs = [x["cost"] for x in sa_results]
        times = [x["time"] for x in sa_results]
        best_cost = min(costs)
        avg_cost = statistics.mean(costs)
        avg_time = statistics.mean(times)
        improve = (g_cost - best_cost) / g_cost * 100 if g_cost > 0 else 0.0

        print(
            f"{name:15s} N={n:3d} T0={adaptive_T0:7.1f} "
            f"Greedy={g_cost:.2f} SA={best_cost:.2f} Improve={improve:.2f}%"
        )

        rows_csv.append(
            {
                "Instance": name,
                "Cities": n,
                "T0": adaptive_T0,
                "Greedy": g_cost,
                "SA Best": best_cost,
                "SA Avg": avg_cost,
                "Improve %": improve,
                "G Time": g_time,
                "SA Time": avg_time,
            }
        )
        rows_md.append(
            [
                name,
                n,
                f"{adaptive_T0:.1f}",
                f"{g_cost:.2f}",
                f"{best_cost:.2f}",
                f"{avg_cost:.2f}",
                f"{improve:.2f}%",
                f"{g_time:.4f}",
                f"{avg_time:.4f}",
            ]
        )

    if rows_csv:
        write_csv("exp1_results.csv", rows_csv, list(rows_csv[0].keys()))
        write_markdown(
            "exp1_results.md",
            "Experiment 1 - Greedy vs SA",
            [
                "Instance",
                "N",
                "T0",
                "Greedy",
                "SA Best",
                "SA Avg",
                "Improve",
                "G Time",
                "SA Time",
            ],
            rows_md,
        )
    print()


def experiment2():
    # Experiment 2: Different T0 values
    print("=== Experiment 2: Initial Temperature ===")
    name = "eil51"
    path = IN_DIR / f"{name}.txt"
    if not path.exists():
        print(f"Skipping experiment 2: {path} not found\n")
        return

    n, cost = load_instance(name)
    g_tour, _ = greedyTSP(n, cost, start=0)

    baseline_T0 = calculate_adaptive_T0(cost)
    temperatures = [baseline_T0 * 0.1, baseline_T0, baseline_T0 * 5.0]

    rows = []
    for T0 in temperatures:
        results = []
        for r in range(RUNS):
            result = run_sa(
                n, cost, g_tour[:], T0, DEFAULT_ALPHA, seed=20000 + int(T0) + r
            )
            results.append(result)

        costs = [x["cost"] for x in results]
        worse = [x["worse_accepted"] for x in results]
        times = [x["time"] for x in results]

        row = {
            "T0": T0,
            "Best": min(costs),
            "Avg": statistics.mean(costs),
            "Worse": statistics.mean(worse),
            "Time": statistics.mean(times),
        }
        rows.append(row)
        print(
            f"T0={T0:7.1f} best={row['Best']:.2f} avg={row['Avg']:.2f} "
            f"worse={row['Worse']:.0f} time={row['Time']:.3f}s"
        )

    write_csv("exp2_results.csv", rows, list(rows[0].keys()))
    write_markdown(
        "exp2_results.md",
        "Experiment 2 - Initial Temperature",
        ["T0", "Best", "Avg", "Worse Accepted", "Time"],
        [
            [
                f"{r['T0']:.1f}",
                f"{r['Best']:.2f}",
                f"{r['Avg']:.2f}",
                f"{r['Worse']:.0f}",
                f"{r['Time']:.3f}",
            ]
            for r in rows
        ],
    )
    print()


def experiment3():
    # Experiment 3: Different cooling rates
    print("=== Experiment 3: Cooling Rate ===")
    name = "eil51"
    path = IN_DIR / f"{name}.txt"
    if not path.exists():
        print(f"Skipping experiment 3: {path} not found\n")
        return

    n, cost = load_instance(name)
    g_tour, _ = greedyTSP(n, cost, start=0)
    T0 = calculate_adaptive_T0(cost)

    alphas = [0.90, 0.95, 0.995]
    rows = []
    for alpha in alphas:
        results = []
        for r in range(RUNS):
            result = run_sa(
                n,
                cost,
                g_tour[:],
                T0,
                alpha,
                seed=30000 + int(alpha * 1000) + r,
                max_iters=150000,
            )
            results.append(result)

        costs = [x["cost"] for x in results]
        iters = [x["total_iters"] for x in results]
        times = [x["time"] for x in results]

        row = {
            "Alpha": alpha,
            "Best": min(costs),
            "Avg": statistics.mean(costs),
            "Iters": statistics.mean(iters),
            "Time": statistics.mean(times),
        }
        rows.append(row)
        print(
            f"\u03b1={alpha:.3f} best={row['Best']:.2f} avg={row['Avg']:.2f} "
            f"iters={row['Iters']:.0f} time={row['Time']:.3f}s"
        )

    write_csv("exp3_results.csv", rows, list(rows[0].keys()))
    write_markdown(
        "exp3_results.md",
        "Experiment 3 - Cooling Rate",
        ["Alpha", "Best", "Avg", "Iterations", "Time"],
        [
            [
                f"{r['Alpha']:.3f}",
                f"{r['Best']:.2f}",
                f"{r['Avg']:.2f}",
                f"{r['Iters']:.0f}",
                f"{r['Time']:.3f}",
            ]
            for r in rows
        ],
    )
    print()


def experiment4():
    # Experiment 4: Greedy vs Random initialization
    print("=== Experiment 4: Initialization ===")
    name = "eil51"
    path = IN_DIR / f"{name}.txt"
    if not path.exists():
        print(f"Skipping experiment 4: {path} not found\n")
        return

    n, cost = load_instance(name)
    g_tour, _ = greedyTSP(n, cost, start=0)
    T0 = calculate_adaptive_T0(cost)

    rows = []
    for init_type in ["greedy", "random"]:
        results = []
        for r in range(RUNS):
            init_tour = g_tour[:] if init_type == "greedy" else None
            result = run_sa(
                n,
                cost,
                init_tour,
                T0,
                DEFAULT_ALPHA,
                seed=40000 + (0 if init_type == "greedy" else 100) + r,
            )
            results.append(result)

        costs = [x["cost"] for x in results]
        times = [x["time"] for x in results]

        row = {
            "Init": init_type,
            "Best": min(costs),
            "Avg": statistics.mean(costs),
            "Worst": max(costs),
            "Time": statistics.mean(times),
        }
        rows.append(row)
        print(
            f"{init_type:7s} best={row['Best']:.2f} avg={row['Avg']:.2f} "
            f"worst={row['Worst']:.2f} time={row['Time']:.3f}s"
        )

    write_csv("exp4_results.csv", rows, list(rows[0].keys()))
    write_markdown(
        "exp4_results.md",
        "Experiment 4 - Initialization",
        ["Init", "Best", "Avg", "Worst", "Time"],
        [
            [
                r["Init"],
                f"{r['Best']:.2f}",
                f"{r['Avg']:.2f}",
                f"{r['Worst']:.2f}",
                f"{r['Time']:.3f}",
            ]
            for r in rows
        ],
    )
    print()

def experiment_reheating():
    """
    Experiment: Simulated Annealing with reheating.

    Runs SA five independent times and reports:
        - best cost
        - average cost
        - worst cost
        - number of reheats in each run
    """

    print("\n" + "=" * 60)
    print("EXPERIMENT: SA WITH REHEATING")
    print("=" * 60)

    name = "eil51"

    n, cost = load_instance(name)

    # Use greedy solution as the initial solution,
    # consistent with the previous experiments.
    g_tour, g_cost = greedyTSP(n, cost, start=0)

    results = []

    for r in range(5):

        result = simulatedAnnealing(
            n,
            cost,
            initial_tour=g_tour[:],

            # Original SA parameters
            T0=1000.0,
            alpha=0.995,
            Tmin=0.001,

            iters_per_temp=100,
            max_iters=100000,

            # Different seed for each independent run
            seed=50000 + r,

            # Reheating parameters required by question
            stagnation_limit=5,
            max_reheats=3,
        )

        assert validateTour(result["tour"], n)

        results.append(result)

        print(
            f"Run {r + 1}: "
            f"Cost = {result['cost']:.2f}, "
            f"Reheats = {result['reheat_count']}"
        )

    # --------------------------------------------------------
    # Overall statistics
    # --------------------------------------------------------

    costs = [r["cost"] for r in results]

    best = min(costs)
    average = statistics.mean(costs)
    worst = max(costs)

    print("\nRESULTS")
    print("-" * 60)
    print(f"Best Cost:    {best:.2f}")
    print(f"Average Cost: {average:.2f}")
    print(f"Worst Cost:   {worst:.2f}")

    print("\nReheats per run:")

    for i, result in enumerate(results, start=1):
        print(
            f"Run {i}: "
            f"{result['reheat_count']} reheats"
        )

def show_sample_output():
    print("=== Sample Output (sample1.txt) ===")
    n, cost = load_instance("sample1")
    t0 = time.perf_counter()
    g_tour, g_cost = greedyTSP(n, cost, start=0)
    g_time = time.perf_counter() - t0

    sa_res = run_sa(n, cost, g_tour[:], 1000.0, 0.995, seed=42)

    printResults(n, g_tour, g_cost, g_time, sa_res, g_tour)
    print()

    print("=== Sample Output (sample2.txt) ===")
    n, cost = load_instance("sample2")
    t0 = time.perf_counter()
    g_tour, g_cost = greedyTSP(n, cost, start=0)
    g_time = time.perf_counter() - t0
        
    sa_res = run_sa(n, cost, g_tour[:], 1000.0, 0.995, seed=42)
        
    printResults(n, g_tour, g_cost, g_time, sa_res, g_tour)
    print()


if __name__ == "__main__":
    verify_samples()
    show_sample_output()
    experiment1()
    experiment2()
    experiment3()
    experiment4()
    print("All experiments completed successfully.")
    print(f"Results saved to: {OUT_DIR}")
