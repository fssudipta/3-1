import heapq
import os
import time
import numpy as np

# A safety limit to simulate "out of memory" / search limits on weak heuristics (e.g. Hamming)
NODE_LIMIT = 500000

# ==========================================
# 1. HEURISTIC & SETUP FUNCTIONS
# ==========================================

def make_goal(k):
    # Returns goal as a pure Python tuple for speed and hashing
    goal = list(range(1, k * k)) + [0]
    return tuple(goal)


def count_inversion(flat, k):
    # Flattened conversion to plain list for fast indexing [cite: 83, 84]
    tiles = [x for x in flat if x != 0]
    inv = 0
    n = len(tiles)
    for i in range(n):
        for j in range(i + 1, n):
            if tiles[i] > tiles[j]:
                inv += 1
    return inv


def is_solvable(flat, k):
    inv = count_inversion(flat, k)
    if k % 2 == 1:
        return inv % 2 == 0  # Odd grid rules [cite: 94]
    else:
        blank_idx = flat.index(0)
        blankRow_fromBtm = k - (blank_idx // k)  # Even grid rules [cite: 95]
        if blankRow_fromBtm % 2 == 0:
            return inv % 2 == 1  # [cite: 97]
        else:
            return inv % 2 == 0  # [cite: 98]


def hamming(state, k, goal_pos=None):
    misplaced = 0
    for i in range(k * k - 1):
        if state[i] != 0 and state[i] != i + 1:
            misplaced += 1
    if state[-1] != 0:
        misplaced += 1
    return misplaced


def manhattan(state, k, goal_pos):
    total = 0
    for i, tile in enumerate(state):
        if tile == 0:
            continue
        cur_row, cur_col = i // k, i % k
        goal_row, goal_col = goal_pos[tile]
        total += abs(cur_row - goal_row) + abs(cur_col - goal_col)
    return total


def euclidean(state, k, goal_pos):
    total = 0.0
    for i, tile in enumerate(state):
        if tile == 0:
            continue
        cur_row, cur_col = i // k, i % k
        goal_row, goal_col = goal_pos[tile]
        total += ((cur_row - goal_row) ** 2 + (cur_col - goal_col) ** 2) ** 0.5
    return total


def linear_conflict(state, k, goal_pos):
    man = manhattan(state, k, goal_pos)
    conflict = 0

    # Row conflicts [cite: 47, 49, 50]
    for r in range(k):
        row_tiles = []
        row_offset = r * k
        for c in range(k):
            tile = state[row_offset + c]
            if tile != 0 and goal_pos[tile][0] == r:
                row_tiles.append((tile, c))
        
        n_row = len(row_tiles)
        for i in range(n_row):
            for j in range(i + 1, n_row):
                ti, ci = row_tiles[i]
                tj, cj = row_tiles[j]
                if goal_pos[ti][1] > goal_pos[tj][1]:
                    conflict += 1

    # Column conflicts [cite: 47]
    for c in range(k):
        col_tiles = []
        for r in range(k):
            tile = state[r * k + c]
            if tile != 0 and goal_pos[tile][1] == c:
                col_tiles.append((tile, r))
                
        n_col = len(col_tiles)
        for i in range(n_col):
            for j in range(i + 1, n_col):
                ti, ri = col_tiles[i]
                tj, rj = col_tiles[j]
                if goal_pos[ti][0] > goal_pos[tj][0]:
                    conflict += 1

    return man + 2 * conflict  


def custom_heuristic(state, k, goal_pos):
    score = manhattan(state, k, goal_pos)
    if state[0] != 0 and state[0] != 1:
        if state[1] == 2 or state[k] == k + 1:
            score += 2
    tr_idx = k - 1
    if state[tr_idx] != 0 and state[tr_idx] != k:
        if state[tr_idx - 1] == k - 1 or state[tr_idx + k] == 2 * k:
            score += 2
    return score


heuristics = {
    "hamming": hamming,
    "manhattan": manhattan,
    "euclidean": euclidean,
    "linear_conflict": linear_conflict,
    "custom_heuristic": custom_heuristic,
}

# ==========================================
# 2. CORE SEARCH LOGIC & NEIGHBORS
# ==========================================

def get_neighbors(state, k):
    flat = list(state)
    blank = flat.index(0)
    row, col = divmod(blank, k)
    neighbor = []
    moves = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    for dr, dc in moves:
        nr, nc = row + dr, col + dc
        if 0 <= nr < k and 0 <= nc < k:
            new_flat = flat[:]
            swap = nr * k + nc
            new_flat[blank], new_flat[swap] = new_flat[swap], new_flat[blank]
            neighbor.append(tuple(new_flat))
    return neighbor


def astar(start, k, heuristic_name="manhattan", w=1.0):
    h_func = heuristics[heuristic_name]
    goal = make_goal(k)
    start_t = tuple(start)

    if not is_solvable(start_t, k):
        return None, None, 0

    goal_pos = {}
    for i in range(k * k):
        tile = goal[i]
        if tile != 0:
            goal_pos[tile] = (i // k, i % k)

    h0 = h_func(start_t, k, goal_pos) if heuristic_name != "hamming" else h_func(start_t, k)
    start_blank = start_t.index(0)
    
    heap = []
    count = 0
    heapq.heappush(heap, (h0 * w, 0, count, start_t, start_blank))

    came_from = {start_t: None}
    g_cost = {start_t: 0}
    closed_set = set()
    nodes_explored = 0

    while heap:
        if nodes_explored > NODE_LIMIT:
            return "TIMEOUT", None, nodes_explored

        f, g, _, state, blank_idx = heapq.heappop(heap)

        if state in closed_set:
            continue

        closed_set.add(state)
        nodes_explored += 1

        if state == goal:
            path = []
            cur = state
            while cur is not None:
                path.append(cur)
                cur = came_from[cur]
            path.reverse()
            return g, path, nodes_explored

        # Inline unpacking for performance optimization loops
        row, col = blank_idx // k, blank_idx % k
        
        # Branch moves explicitly to avoid unnecessary copies
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            if 0 <= nr < k and 0 <= nc < k:
                swap_idx = nr * k + nc
                new_flat = list(state)
                new_flat[blank_idx], new_flat[swap_idx] = new_flat[swap_idx], new_flat[blank_idx]
                neighbor = tuple(new_flat)

                if neighbor in closed_set:
                    continue

                new_g = g + 1
                if new_g < g_cost.get(neighbor, float("inf")):
                    g_cost[neighbor] = new_g
                    h = h_func(neighbor, k, goal_pos) if heuristic_name != "hamming" else h_func(neighbor, k)
                    f_new = new_g + w * h
                    count += 1
                    heapq.heappush(heap, (f_new, new_g, count, neighbor, swap_idx))
                    came_from[neighbor] = state

    return None, None, nodes_explored

# ==========================================
# 3. PRINTING AND PRESENTATION FUNCTIONS
# ==========================================

def format_board_string(state, k):
    lines = []
    for r in range(k):
        row_tiles = [str(state[r * k + c]) for c in range(k)]
        lines.append(" ".join(row_tiles))
    return "\n".join(lines)


def print_board(state, k):
    print(format_board_string(state, k) + "\n")


def print_path(path, k):
    for board in path:
        print_board(board, k)


def generate_solvable_4x4():
    k = 4
    goal = make_goal(k)
    boards = []
    seen = set()
    while len(boards) < 10:
        curr = tuple(goal)
        steps = np.random.randint(20, 45)  
        for _ in range(steps):
            nbrs = get_neighbors(curr, k)
            curr = nbrs[np.random.choice(len(nbrs))]
        
        curr_tuple = curr
        if curr_tuple not in seen and curr_tuple != tuple(goal):
            seen.add(curr_tuple)
            boards.append(np.array(curr_tuple, dtype=np.int32))
    return boards

def weighted_astar_experiment(boards_4x4, out_file):
    weights = [1.0, 1.2, 2.0, 5.0]
    target_heuristics = ["hamming", "euclidean", "manhattan", "linear_conflict"]
    k = 4
    
    out_file.write("\n\n" + "="*60 + "\n")
    out_file.write("TASK 3: WEIGHTED A* EXPERIMENTAL EVALUATION METRICS REPORT\n")
    out_file.write("="*60 + "\n\n")

    for idx, board in enumerate(boards_4x4):
        out_file.write(f"--- Input Configuration {idx + 1} ---\n")
        
        # 1. Metric A Table Generation
        out_file.write("Metric A: Nodes Explored (Search Complexity)\n")
        out_file.write(f"{'Heuristic':<18} {'w=1.0':<10} {'w=1.2':<10} {'w=2.0':<10} {'w=5.0':<10}\n")
        out_file.write("-" * 60 + "\n")
        
        results = {}
        for h_name in target_heuristics:
            results[h_name] = {}
            row_str = f"{h_name:<18}"
            for w in weights:
                cost, path, nodes = astar(board, k, h_name, w=w)
                results[h_name][w] = (cost, nodes)
                
                if cost == "TIMEOUT":
                    row_str += f" {'OOM':<10}"
                elif cost is None:
                    row_str += f" {'---':<10}"
                else:
                    row_str += f" {nodes:<10d}"
            out_file.write(row_str + "\n")
            
        out_file.write("\n")
        
        # 2. Metric B Table Generation
        out_file.write("Metric B: Solution Move Count (Path Optimality)\n")
        out_file.write(f"{'Heuristic':<18} {'w=1.0':<10} {'w=1.2':<10} {'w=2.0':<10} {'w=5.0':<10}\n")
        out_file.write("-" * 60 + "\n")
        
        for h_name in target_heuristics:
            row_str = f"{h_name:<18}"
            for w in weights:
                cost, nodes = results[h_name][w]
                if cost == "TIMEOUT":
                    row_str += f" {'---':<10}"
                elif cost is None:
                    row_str += f" {'---':<10}"
                else:
                    row_str += f" {cost:<10d}"
            out_file.write(row_str + "\n")
            
        out_file.write("\n" + "="*40 + "\n\n")


def main():
    input_path = r"E:\3-1\318\A star\sample_input.txt"
    output_path = r"E:\3-1\318\A star\output.txt"
    
    if not os.path.exists(input_path):
        print(f"Error: Input file could not be found at: {input_path}")
        return

    with open(input_path, "r") as f:
        content = f.read().split()
        
    if not content:
        print("Input file is empty.")
        return

    puzzles = []
    idx = 0
    while idx < len(content):
        k = int(content[idx])
        idx += 1
        tiles = []
        for _ in range(k * k):
            tiles.append(int(content[idx]))
            idx += 1
        puzzles.append((k, tuple(tiles)))

    heuristic_list = list(heuristics.keys())

    with open(output_path, "w") as out_file:
        for p_idx, (k, start_board) in enumerate(puzzles):
            print("\n" + "="*50)
            print(f"Processing Puzzle {p_idx + 1}: Grid Size Detected k = {k}")
            print("="*50)
            print("Initial Configuration:")
            for r in range(k):
                print(" ".join(str(start_board[r*k + c]) for c in range(k)))
            
            if not is_solvable(start_board, k):
                print("Unsolvable")
                out_file.write(f"--- Puzzle {p_idx + 1} (Size k={k}) ---\n")
                out_file.write("Unsolvable\n\n")
                continue

            active_heuristics = []
            '''
            if k == 4:
                print(f"\nGrid size is 4x4. Automatically testing ALL {len(heuristic_list)} heuristics...")
                active_heuristics = heuristic_list
            else:
                print("\nChoose heuristic method:")
                for choice_i, name in enumerate(heuristic_list, 1):
                    print(f"  {choice_i}. {name}")
             
                try:
                    choice = int(input(f"Enter choice index (1-{len(heuristic_list)}): "))
                    if not (1 <= choice <= len(heuristic_list)):
                        choice = 2
                except ValueError:
                    choice = 2
                    
                selected_heuristic = heuristic_list[choice - 1]
                print(f"Selected: {selected_heuristic}. Processing data...")
                active_heuristics = [selected_heuristic]
            '''
            print("\nChoose heuristic method:")
            for choice_i, name in enumerate(heuristic_list, 1):
                print(f"  {choice_i}. {name}")
            try:
                choice = int(input(f"Enter choice index (1-{len(heuristic_list)}): "))
                if not (1 <= choice <= len(heuristic_list)):
                    choice = 2
            except ValueError:
                choice = 2
                    
            selected_heuristic = heuristic_list[choice - 1]
            print(f"Selected: {selected_heuristic}. Processing data...")
            active_heuristics = [selected_heuristic]
            out_file.write(f"--- Puzzle {p_idx + 1} (Size k={k}) ---\n")
            
            for h_name in active_heuristics:
                if k == 4:
                    print(f" -> Solving with {h_name}...")
                
                out_file.write(f"Method Used: {h_name}\n")
                
                start_time = time.perf_counter()
                cost, path, nodes = astar(start_board, k, heuristic_name=h_name)
                end_time = time.perf_counter()
                
                if cost == "TIMEOUT":
                    out_file.write("Result: Out of memory / Search Limit Exceeded\n")
                    out_file.write(f"Nodes Explored before timeout = {nodes}\n\n")
                elif path is None:
                    out_file.write("Unsolvable puzzle\n\n")
                else:
                    out_file.write(f"Minimum number of moves = {cost}\n")
                    out_file.write(f"Nodes Explored = {nodes}\n")
                    out_file.write(f"Time taken: {end_time - start_time:.6f} seconds\n\n")
                    
                    if cost >= 10:
                        out_file.write("Note: Board configurations omitted because optimal solution moves >= 10.\n")
                    else:
                        for step_idx, board in enumerate(path):
                            out_file.write(format_board_string(board, k) + "\n")
                            if step_idx < len(path) - 1:
                                out_file.write("\n")
                    out_file.write("\n" + "-"*30 + "\n\n")
            
            out_file.write("\n" + "="*40 + "\n\n")
        
        print("\nRunning Task 3: Comprehensive Weighted A* experimental calculations (10 Solvable 4x4 Boards)...")
        sample_4x4_boards = generate_solvable_4x4()
        weighted_astar_experiment(sample_4x4_boards, out_file)
        
    print(f"\nProcessing complete! Evaluation metrics report saved directly to '{output_path}'.")


if __name__ == "__main__":
    main()