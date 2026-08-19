import sys
import random
import csv
import os
from collections import defaultdict
import time

KNOWN_BEST = {
    'G1': 12078, 'G2': 12084, 'G3': 12077, 'G11': 627,   'G12': 621,   'G13': 645,
    'G14': 3187,  'G15': 3169,  'G16': 3172, 'G22': 14123, 'G23': 14129, 'G24': 14131,
    'G32': 1560,  'G33': 1537,  'G34': 1541, 'G35': 8000,  'G36': 7996,  'G37': 8009,
    'G43': 7027,  'G44': 7022,  'G45': 7020, 'G48': 6000,  'G49': 6000,  'G50': 5988
}

def read_graph(file_path):
    with open(file_path, 'r') as f:
        lines = f.readlines()
    header = lines[0].strip().split()
    n = int(header[0])
    m = int(header[1])
    edges = []
    adj = [[] for _ in range(n + 1)]
    for line in lines[1:]:
        if line.strip():
            u, v, w = map(int, line.strip().split())
            edges.append((u, v, w))
            adj[u].append((v, w))
            adj[v].append((u, w))
    return n, m, edges, adj

def compute_cut_weight_fast(side, edges):
    """Fast cut weight computation using boolean array side[v]."""
    cut = 0
    for u, v, w in edges:
        if side[u] != side[v]:
            cut += w
    return cut

# 1. Randomized Algorithm
def randomized_maxcut(n, edges, runs=10):
    total = 0
    for _ in range(runs):
        side = [bool(random.getrandbits(1)) for _ in range(n + 1)]
        cut = compute_cut_weight_fast(side, edges)
        total += cut
    return total / runs

# 2. Fast Greedy Algorithm (O(m))
def greedy_maxcut(n, edges, adj):
    u0, v0, _ = max(edges, key=lambda x: x[2])

    X = {u0}
    Y = {v0}

    assigned = [False] * (n + 1)
    assigned[u0] = True
    assigned[v0] = True

    sigmaX = [0] * (n + 1)
    sigmaY = [0] * (n + 1)

    for nei, w in adj[u0]:
        sigmaX[nei] += w

    for nei, w in adj[v0]:
        sigmaY[nei] += w

    while len(X) + len(Y) < n:
        best = None
        bestGain = -float('inf')

        for v in range(1, n + 1):
            if assigned[v]:
                continue

            gain = max(sigmaX[v], sigmaY[v])

            if gain > bestGain:
                bestGain = gain
                best = v

        if best is None:
            for v in range(1, n + 1):
                if not assigned[v]:
                    best = v
                    break

        if sigmaY[best] >= sigmaX[best]:
            X.add(best)
            assigned[best] = True
            for nei, w in adj[best]:
                if not assigned[nei]:
                    sigmaX[nei] += w
        else:
            Y.add(best)
            assigned[best] = True
            for nei, w in adj[best]:
                if not assigned[nei]:
                    sigmaY[nei] += w

    side = [False] * (n + 1)
    for v in X:
        side[v] = True

    return compute_cut_weight_fast(side, edges)


# 3. Fast Semi-Greedy Construction (O(m))
def semi_greedy_construction(n, edges, adj, alpha=0.5):
    max_edge = max(edges, key=lambda x: x[2])
    u0, v0, _ = max_edge

    assigned = [False] * (n + 1)
    assigned[u0] = True
    assigned[v0] = True

    side = [False] * (n + 1)
    side[u0] = True  

    sigmaX = [0] * (n + 1)
    sigmaY = [0] * (n + 1)

    for nei, w in adj[u0]:
        sigmaX[nei] += w

    for nei, w in adj[v0]:
        sigmaY[nei] += w

    remaining = n - 2

    while remaining:
        wmin = float("inf")
        wmax = -float("inf")

        candidates = []

        for v in range(1, n + 1):
            if assigned[v]:
                continue

            g = max(sigmaX[v], sigmaY[v])
            candidates.append((v, g))

            if g < wmin:
                wmin = g
            if g > wmax:
                wmax = g

        mu = wmin + alpha * (wmax - wmin)

        rcl = [c for c in candidates if c[1] >= mu]
        
        if not rcl:
            rcl = candidates

        v, _ = random.choice(rcl)

        if sigmaY[v] >= sigmaX[v]:
            side[v] = True  # put in X
            assigned[v] = True
            for nei, w in adj[v]:
                if not assigned[nei]:
                    sigmaX[nei] += w
        else:
            side[v] = False  # put in Y
            assigned[v] = True
            for nei, w in adj[v]:
                if not assigned[nei]:
                    sigmaY[nei] += w

        remaining -= 1

    return side

def semi_greedy_avg(n, edges, adj, alpha=0.5, runs=5):
    total = 0
    for _ in range(runs):
        side = semi_greedy_construction(n, edges, adj, alpha)
        total += compute_cut_weight_fast(side, edges)
    return total / runs

# 4. incremental Local Search
def local_search(side, edges, adj, n):

    side = side[:]

    while True:

        best_gain = 0
        best_v = -1

        for v in range(1, n+1):

            inside = 0
            outside = 0

            for nei,w in adj[v]:

                if side[nei]==side[v]:
                    inside += w
                else:
                    outside += w

            gain = inside - outside

            if gain > best_gain:
                best_gain = gain
                best_v = v

        if best_gain<=0:
            break

        side[best_v] = not side[best_v]

    return compute_cut_weight_fast(side,edges), side

def local_search_first_improvement(side, edges, adj, n):
    side = side[:]
    vertices=list(range(1, n+1))
    random.shuffle(vertices)
    ptr=0
    consecutive_no_improv=0

    while consecutive_no_improv < n:
        v=vertices[ptr]
        inside = 0
        outside = 0
        for nei, w in adj[v]:
            if side[nei] == side[v]:
                inside += w
            else:
                outside += w
        gain = inside - outside
        if gain > 0:
            side[v]= not side[v]
            consecutive_no_improv = 0
        else: consecutive_no_improv += 1

        ptr = (ptr+1)%n
    return compute_cut_weight_fast(side, edges)

def local_search_avg(n, edges, adj, runs=5):
    total = 0
    for _ in range(runs):
        random_side = [bool(random.getrandbits(1)) for _ in range(n + 1)]
        weight, _ = local_search(random_side, edges, adj, n)
        total += weight
    return total / runs

# 5. GRASP Algorithm
def grasp_maxcut(n, edges, adj, max_iter=50, alpha=0.5, mode='first'):
    best_weight = -float('inf')
    start_time=time.time()
    for _ in range(max_iter):
        init_side = semi_greedy_construction(n, edges, adj, alpha=alpha)
        # local search phase
        # weight, _ = local_search(init_side, edges, adj, n)
        if mode == 'first':
            weight = local_search_first_improvement(init_side, edges, adj, n)
        else:
            weight = local_search_first_improvement(init_side, edges, adj, n)

        if weight > best_weight:
            best_weight = weight
    elapse = time.time()-start_time
    return best_weight, elapse

def run_on_graph(graph_path):
    n, m, edges, adj = read_graph(graph_path)
    results = {}

    results['Randomized'] = randomized_maxcut(n, edges, runs=10)
    results['Greedy'] = greedy_maxcut(n, edges, adj)
    results['SemiGreedy'] = semi_greedy_avg(n, edges, adj, alpha=0.5, runs=5)

    ls_runs = 5
    results['LocalSearch'] = local_search_avg(n, edges, adj, runs=ls_runs)

    grasp_iters = 50
    results['GRASP'] = grasp_maxcut(n, edges, adj, max_iter=grasp_iters, alpha=0.5)

    return n, m, results, ls_runs, grasp_iters

if __name__ == "__main__":
    graphs_dir = r'E:\3-1\318\GRASP\graph_GRASP\set1'
    output_csv_path = r'E:\3-1\318\GRASP\2205063.csv'

    if not os.path.exists(graphs_dir):
        print(f"Error: Directory not found -> {graphs_dir}")
        sys.exit(1)

    graphs = sorted([f for f in os.listdir(graphs_dir) if f.endswith('.rud')])
    csv_data = []

    print(f"Found {len(graphs)} graph files. Running optimized GRASP setup...\n")

    for i, g in enumerate(graphs, 1):
        name = g.split('.')[0].upper()
        path = os.path.join(graphs_dir, g)
        print(f"[{i}/{len(graphs)}] Processing {name}...")

        """n, m, res, ls_iters, grasp_iters = run_on_graph(path)
        known = KNOWN_BEST.get(name, '')

        row = [
            name, n, m,
            round(res['Randomized'], 2),
            round(res['Greedy'], 2),
            round(res['SemiGreedy'], 2),
            ls_iters,
            round(res['LocalSearch'], 2),
            grasp_iters,
            round(res['GRASP'], 2),
            known
        ]
        csv_data.append(row)

    headers = [
        'Problem Name', '|V| or n', '|E| or m',
        'Simple Randomized', 'Simple Greedy', 'Semi-Greedy (alpha=0.5)',
        'Local Search Iterations', 'Local Search Average Value',
        'GRASP Iterations', 'GRASP Best Value',
        'Known Best Solution / Upper Bound'
    ]
"""
        n, m, edges, adj = read_graph(path)
        known = KNOWN_BEST.get(name, '')
        grasp_iters = 50

        # 1. First-Improvement GRASP
        best_cut_first, time_first = grasp_maxcut(
            n, edges, adj, max_iter=grasp_iters, alpha=0.5, mode='first'
        )

        # 2. Best-Improvement GRASP
        best_cut_best, time_best = grasp_maxcut(
            n, edges, adj, max_iter=grasp_iters, alpha=0.5, mode='best'
        )

        row = [
            name, n, m, grasp_iters,
            best_cut_first, round(time_first, 4),
            best_cut_best, round(time_best, 4),
            known
        ]
        csv_data.append(row)

    headers = [
        'Problem Name', '|V|', '|E|', 'GRASP Iterations',
        'First-Improvement Best Cut', 'First-Improvement Time (s)',
        'Best-Improvement Best Cut', 'Best-Improvement Time (s)',
        'Known Best'
    ]
    with open(output_csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(csv_data)

    print(f"\nResults generated instantly and saved to: {output_csv_path}")