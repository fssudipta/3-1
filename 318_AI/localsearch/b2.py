import sys
import csv
import os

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

# ---------------------------------------------------------
# Single-Run Greedy Construction given a Seed Edge
# ---------------------------------------------------------
def single_greedy_construction(n, edges, adj, seed_edge):
    u0, v0, _ = seed_edge

    assigned = [False] * (n + 1)
    assigned[u0] = True
    assigned[v0] = True

    side = [False] * (n + 1)
    side[u0] = True  # u0 in X (True), v0 in Y (False)

    sigmaX = [0] * (n + 1)
    sigmaY = [0] * (n + 1)

    for nei, w in adj[u0]:
        sigmaX[nei] += w

    for nei, w in adj[v0]:
        sigmaY[nei] += w

    remaining = n - 2

    while remaining:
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
            side[best] = True  # Place in X
            assigned[best] = True
            for nei, w in adj[best]:
                if not assigned[nei]:
                    sigmaX[nei] += w
        else:
            side[best] = False  # Place in Y
            assigned[best] = True
            for nei, w in adj[best]:
                if not assigned[nei]:
                    sigmaY[nei] += w

        remaining -= 1

    return side

# ---------------------------------------------------------
# Local Search (Best-Improvement)
# ---------------------------------------------------------
def local_search(side, edges, adj, n):
    side = side[:]
    while True:
        best_gain = 0
        best_v = -1

        for v in range(1, n + 1):
            inside = 0
            outside = 0
            for nei, w in adj[v]:
                if side[nei] == side[v]:
                    inside += w
                else:
                    outside += w

            gain = inside - outside
            if gain > best_gain:
                best_gain = gain
                best_v = v

        if best_gain <= 0:
            break

        side[best_v] = not side[best_v]

    return compute_cut_weight_fast(side, edges), side

# ---------------------------------------------------------
# Section B2: Multi-Start Greedy Algorithm
# ---------------------------------------------------------
def multi_start_greedy(n, edges, adj, T=1):
    # 1. Sort all edges by weight in decreasing order
    sorted_edges = sorted(edges, key=lambda x: x[2], reverse=True)
    
    # 2. Take top T edges
    top_t_edges = sorted_edges[:min(T, len(sorted_edges))]
    
    best_pre_ls_cut = -float('inf')
    best_post_ls_cut = -float('inf')

    # Run greedy construction for each top T seed edge
    for edge in top_t_edges:
        # Construct initial cut
        init_side = single_greedy_construction(n, edges, adj, edge)
        pre_ls_cut = compute_cut_weight_fast(init_side, edges)

        # Run local search on initial cut
        post_ls_cut, _ = local_search(init_side, edges, adj, n)

        if pre_ls_cut > best_pre_ls_cut:
            best_pre_ls_cut = pre_ls_cut
        if post_ls_cut > best_post_ls_cut:
            best_post_ls_cut = post_ls_cut

    return best_pre_ls_cut, best_post_ls_cut

# ---------------------------------------------------------
# Main Execution & Reporting
# ---------------------------------------------------------
if __name__ == "__main__":
    graphs_dir = r'E:\3-1\318\GRASP\graph_GRASP\set1'
    output_csv_path = r'E:\3-1\318\GRASP\B2_Comparison_2205063.csv'

    if not os.path.exists(graphs_dir):
        print(f"Error: Directory not found -> {graphs_dir}")
        sys.exit(1)

    graphs = sorted([f for f in os.listdir(graphs_dir) if f.endswith('.rud')])
    # Select at least 6 benchmark graphs
    selected_graphs = graphs[:6]

    csv_data = []

    print(f"Running Section B2 Multi-Start Greedy Comparison on {len(selected_graphs)} graphs...\n")

    for i, g in enumerate(selected_graphs, 1):
        name = g.split('.')[0].upper()
        path = os.path.join(graphs_dir, g)
        print(f"[{i}/{len(selected_graphs)}] Processing {name}...")

        n, m, edges, adj = read_graph(path)
        known = KNOWN_BEST.get(name, '')

        # Single-Seed Greedy (T = 1)
        pre_t1, post_t1 = multi_start_greedy(n, edges, adj, T=1)

        # Multi-Start Greedy (T = 5)
        pre_t5, post_t5 = multi_start_greedy(n, edges, adj, T=5)

        # Multi-Start Greedy (T = 10)
        pre_t10, post_t10 = multi_start_greedy(n, edges, adj, T=10)

        # Multi-Start Greedy (T = 20)
        pre_t20, post_t20 = multi_start_greedy(n, edges, adj, T=20)

        row = [
            name, n, m,
            pre_t1, post_t1,
            pre_t5, post_t5,
            pre_t10, post_t10,
            pre_t20, post_t20,
            known
        ]
        csv_data.append(row)

    headers = [
        'Problem Name', '|V|', '|E|',
        'Single Greedy (Pre-LS)', 'Single Greedy (Post-LS)',
        'Multi Greedy T=5 (Pre-LS)', 'Multi Greedy T=5 (Post-LS)',
        'Multi Greedy T=10 (Pre-LS)', 'Multi Greedy T=10 (Post-LS)',
        'Multi Greedy T=20 (Pre-LS)', 'Multi Greedy T=20 (Post-LS)',
        'Known Best'
    ]

    # Export comparison table
    with open(output_csv_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(csv_data)

    print(f"\nComparison Table saved successfully to: {output_csv_path}")