# Generate synthetic euclidean TSP instances
import math
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "inputs"


def generate_euclidean(N, seed, filename, coord_range=1000.0):
    rng = random.Random(seed)

    coords = [
        (
            rng.uniform(0, coord_range),
            rng.uniform(0, coord_range),
        )
        for _ in range(N)
    ]

    cost = [[0.0] * N for _ in range(N)]

    for i in range(N):
        for j in range(i + 1, N):
            dx = coords[i][0] - coords[j][0]
            dy = coords[i][1] - coords[j][1]
            distance = math.hypot(dx, dy)

            cost[i][j] = distance
            cost[j][i] = distance

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    filename = Path(filename)
    if not filename.is_absolute():
        filename = OUT_DIR / filename

    with filename.open("w", encoding="utf-8") as f:
        f.write(f"{N}\n")
        for row in cost:
            f.write(" ".join(f"{value:.6f}" for value in row) + "\n")

    coord_file = filename.with_name(filename.stem + "_coords.txt")
    with coord_file.open("w", encoding="utf-8") as f:
        for x, y in coords:
            f.write(f"{x:.6f} {y:.6f}\n")

    print(f"Generated {filename} (N={N})")


def main():
    sizes = [10, 20, 50, 100, 200]
    seeds = [101, 202, 303, 404, 505]

    for N, seed in zip(sizes, seeds):
        generate_euclidean(
            N=N,
            seed=seed,
            filename=f"instance_{N}.txt",
        )

    print("All synthetic instances generated.")


if __name__ == "__main__":
    main()
