# Convert TSPLIB EUC_2D instances to N + cost-matrix format
import sys, math, os


def parse_tsplib(filename):
    coords = {}
    in_coords = False
    dimension = 0
    with open(filename, "r") as f:
        for line in f:
            line = line.strip()
            if line.startswith("DIMENSION"):
                dimension = int(line.split(":")[1].strip())
            elif line.startswith("EDGE_WEIGHT_TYPE"):
                ewt = line.split(":")[1].strip()
                if ewt != "EUC_2D":
                    raise ValueError(f"Only EUC_2D supported, got {ewt}")
            elif line == "NODE_COORD_SECTION":
                in_coords = True
                continue
            elif line == "EOF":
                break
            elif in_coords:
                parts = line.split()
                coords[int(parts[0])] = (float(parts[1]), float(parts[2]))
    return dimension, coords


def build_cost_matrix(N, coords):
    sorted_ids = sorted(coords.keys())
    cost = [[0.0] * N for _ in range(N)]
    for i in range(N):
        for j in range(N):
            if i != j:
                dx = coords[sorted_ids[i]][0] - coords[sorted_ids[j]][0]
                dy = coords[sorted_ids[i]][1] - coords[sorted_ids[j]][1]
                cost[i][j] = int(math.sqrt(dx * dx + dy * dy) + 0.5)
    return cost


def main():
    if len(sys.argv) < 2:
        print("Usage: python convert_tsplib.py <file.tsp> [output_dir]")
        sys.exit(1)
    tsp_file = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "inputs"
    os.makedirs(out_dir, exist_ok=True)
    N, coords = parse_tsplib(tsp_file)
    cost = build_cost_matrix(N, coords)
    base = os.path.splitext(os.path.basename(tsp_file))[0]
    out_file = os.path.join(out_dir, f"{base}.txt")
    with open(out_file, "w") as f:
        f.write(f"{N}\n")
        for row in cost:
            f.write("  ".join(f"{v:.6f}" for v in row) + "\n")
    print(f"Wrote {out_file} (N={N})")


if __name__ == "__main__":
    main()
