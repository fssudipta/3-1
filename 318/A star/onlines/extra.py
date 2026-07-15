import heapq
import time
import random
import os

# I'm getting out of memory fault, so i've decided to use this limit
NODE_LIMIT = 4000000

# paths, will change this in the lab
BASE_PATH = r"E:\3-1\318\A star"
INPUT_FILE = os.path.join(BASE_PATH, "sample_input.txt")
SAMPLE_OUTPUT_FILE = os.path.join(BASE_PATH, "sample_output.txt")
PUZZLES_FILE = os.path.join(BASE_PATH, "puzzles.txt")
METRICS_OUTPUT_FILE = os.path.join(BASE_PATH, "output.txt")

# double check
os.makedirs(BASE_PATH, exist_ok=True)


##base funcs##
def get_goal_positions(k):
    goal_pos = {}
    for val in range(1, k * k):
        idx = val - 1
        goal_pos[val] = (idx // k, idx % k)
    goal_pos[0] = (k - 1, k - 1)
    return goal_pos


def hamming(state, k, goal_pos):
    misplaced = 0
    for i, tile in enumerate(state):
        if tile != 0 and tile != i + 1:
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
    man_dist = manhattan(state, k, goal_pos)
    conflicts = 0

    # row_tiles and col_tiles basically holds the (tile_val, cur_row or cur_col)
    # row conflicts
    for r in range(k):
        row_tiles = []
        for c in range(k):
            tile = state[r * k + c]
            if tile != 0 and goal_pos[tile][0] == r:
                row_tiles.append((tile, c))
        n = len(row_tiles)
        for i in range(n):
            for j in range(i + 1, n):
                ti, ci = row_tiles[i]
                tj, cj = row_tiles[j]
                if goal_pos[ti][1] > goal_pos[tj][1]:
                    conflicts += 1
    # col conflicts
    for c in range(k):
        col_tiles = []
        for r in range(k):
            tile = state[r * k + c]
            if tile != 0 and goal_pos[tile][1] == c:
                col_tiles.append((tile, r))
        n = len(col_tiles)
        for i in range(n):
            for j in range(i + 1, n):
                ti, ri = col_tiles[i]
                tj, rj = col_tiles[j]
                if goal_pos[ti][0] > goal_pos[tj][0]:
                    conflicts += 1

    return man_dist + 2 * conflicts


def custom_heuristic(state, k, goal_pos):
    base = manhattan(state, k, goal_pos)
    bonus = 0
    if state[0] != 1 and state[0] != 0:
        bonus += 6
    if state[0] != 1:
        if state[1] == 2:
            bonus += 4
        if state[k] == k + 1:
            bonus += 4

    top_right = k - 1
    if state[top_right] != k and state[top_right] != 0:
        bonus += 3
    bottom_left = (k - 1) * k
    if state[bottom_left] != (k - 1) * k + 1 and state[bottom_left] != 0:
        bonus += 3

    for i in [1, k - 2, k, (k - 1) * k + 1, (k - 1) * k + (k - 2)]:
        if 0 < state[i] < k * k and state[i] == i + 1:
            bonus += 1

    return base + bonus


HEURISTICS = {
    "1": ("HD", "Hamming Distance", hamming),
    "2": ("ED", "Euclidean Distance", euclidean),
    "3": ("MD", "Manhattan Distance", manhattan),
    "4": ("LC", "Linear Conflict", linear_conflict),
    "5": ("CH", "Custom Heuristic", custom_heuristic),
}


##helpers
def count_inversions(state):
    tiles = [x for x in state if x != 0]
    inv = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inv += 1
    return inv


def is_solvable(state, k):
    inv = count_inversions(state)
    if k % 2 == 1:
        return inv % 2 == 0
    else:
        blank_idx = state.index(0)
        blankRow_fromBtm = k - (blank_idx // k)
        if blankRow_fromBtm % 2 == 0:
            return inv % 2 == 1
        else:
            return inv % 2 == 0


def get_neighbors(state, k):
    neighbors = []
    blank_idx = state.index(0)
    '''
    #if puzzle contains more than one 0
    blank_indices=[i for i, x in enumerate(state) if x==0]
    for blank_idx in blank_indices: existing thingd
    '''
    r, c = divmod(blank_idx, k)
    moves = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    # if diagonal
    # moves = [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]
    for dr, dc in moves:
        nr, nc = r + dr, c + dc
        if 0 <= nr < k and 0 <= nc < k:
            neighbor_idx = nr * k + nc
            # if state[neighbor_idx]==5: continue
            new_state = list(state)
            new_state[blank_idx], new_state[neighbor_idx] = (
                new_state[neighbor_idx],
                new_state[blank_idx],
            )
            '''
            teleport={(0,1):(2,2)}
            if (nr, nc) in teleport:
                tr,tc=teleport[(nr,nc)]
                t_idx=tr*k+tc
                new_state[neighbor_idx], new_state[t_idx]=new_state[t_idx], new_state[neighbor_idx]
                neighbor_idx=t_idx
            '''
            '''
            ICE = {(0,1), (0,2)}
            while (nr,nc) in ICE:
                nnr, nnc = nr+dr, nc+dc
                if not(0<=nnr<k and 0<=nnc<k): break
                nxt= nnr*k+nnc
                new_state[neighbor_idx], new_state[nxt] = new_state[nxt], new_state[neighbor_idx]
                neighbor_idx, nr, nc = nxt, nnr, nnc
            '''
            neighbors.append(tuple(new_state))
    '''
    extra = []
    if blank_idx == 0: extra = [k-1, (k-1)*k]
    elif blank_idx == k-1: extra = [0, k*k-1]
    elif blank_idx == (k-1)*k: extra = [0, k*k-1]
    elif blank_idx == k*k-1: extra = [k-1, (k-1)*k]

    for target_idx in extra:
        new_state = list(state)
        new_state[blank_idx], new_state[target_idx] = new_state[target_idx], new_state[blank_idx]
        neighbors.append(tuple(new_state))
    '''
    return neighbors


def format_board_output(state, k):
    return "\n".join(
        " ".join(str(state[r * k + c]) for c in range(k)) for r in range(k)
    )


##astars
def astar(start_state, k, heuristic_func, w=1.0):
    goal_state = tuple(list(range(1, k * k)) + [0])
    goal_pos = get_goal_positions(k)
    counter = 0
    open_list = []
    h_start = heuristic_func(start_state, k, goal_pos)
    heapq.heappush(open_list, (w * h_start, 0, counter, start_state))

    came_from = {start_state: None}
    g_cost = {start_state: 0}
    closed_set = set()
    """
    closed_set=(state, g%2)
    # Update function signature: get_neighbors(state, k, g)
    def get_neighbors(state, k, g):
        if g % 2 == 0: # Even: Horizontal only
            moves = [(0, -1), (0, 1)]
        else:          # Odd: Vertical only
            moves = [(-1, 0), (1, 0)]
    # ... proceed with standard neighbor generation
    """
    nodes_explored = 0

    while open_list:
        if nodes_explored >= NODE_LIMIT:
            return "OOM", None, nodes_explored

        f, g, _, current = heapq.heappop(open_list)
        if current in closed_set:
            continue
        closed_set.add(current)
        nodes_explored += 1
        if current == goal_state:
            #write current in goalstate if there are multiple goal states
            path = []
            while current is not None:
                path.append(current)
                current = came_from[current]
            path.reverse()
            return g, path, nodes_explored

        for neighbor in get_neighbors(current, k):
            if neighbor in closed_set:
                continue

            # if moving tile cost is diff this time
            """
            blank=current.index(0)
            moved_tile=neighbor[blank]
            tentative_g=g+moved_tile
            """
            '''
            checkerboard thing
            r=neighbor_idx//k
            c=neighbor_idx%k
            extra=3 if (r+c)%2 else 1
            tentative_g=g+extra
            '''
            """
            moved_tile=current[neighbor.index(0)]
            step_cost=moved_tile if (moved_tile!=0 and moved_tile%2==0) else 1
            tentative_g=g+step_cost
            """
            tentative_g = g + 1
            if tentative_g < g_cost.get(neighbor, float("inf")):
                g_cost[neighbor] = tentative_g
                h_val = heuristic_func(neighbor, k, goal_pos)
                f_val = tentative_g + w * h_val
                counter += 1
                heapq.heappush(open_list, (f_val, tentative_g, counter, neighbor))
                came_from[neighbor] = current

    return None, None, nodes_explored


##debugged


def run_tasks_1_and_2():
    print(f"Reading configuration cases from: {INPUT_FILE}")
    if not os.path.exists(INPUT_FILE):
        print(f"Error: Input file missing at location: {INPUT_FILE}")
        return

    with open(INPUT_FILE, "r") as f:
        tokens = f.read().split()
    if not tokens:
        print("Target sample input token file is blank.")
        return

    puzzles = []
    idx = 0
    while idx < len(tokens):
        k = int(tokens[idx])
        idx += 1
        tiles = []
        for _ in range(k * k):
            tiles.append(int(tokens[idx]))
            idx += 1
        puzzles.append((k, tuple(tiles)))

    with open(SAMPLE_OUTPUT_FILE, "w") as out_file:
        for p_idx, (k, start_state) in enumerate(puzzles, 1):
            print("\n" + "=" * 50)
            print(f"Processing Puzzle {p_idx} (Size k={k})")
            print("=" * 50)
            print(format_board_output(start_state, k))

            if not is_solvable(start_state, k):
                print("Result: Unsolvable")
                out_file.write(f"--- Puzzle {p_idx} (Size k={k}) ---\n")
                out_file.write("Unsolvable\n\n")
                continue

            while True:
                print("\nSelect a Heuristic Function for this puzzle:")
                for key in sorted(HEURISTICS.keys()):
                    _, h_long_name, _ = HEURISTICS[key]
                    print(f"  {key}. {h_long_name}")

                choice = input(f"Enter choice index (1-5): ").strip()
                if choice in HEURISTICS:
                    break
                print("Invalid input! Please select an index strictly between 1 and 5.")

            h_short, h_long_name, h_func = HEURISTICS[choice]
            print(f"Running search with: {h_long_name}...")

            start_time = time.perf_counter()
            cost, path, nodes = astar(start_state, k, h_func, w=1.0)
            end_time = time.perf_counter()
            execution_ms = (end_time - start_time) * 1000.0

            out_file.write(
                f"--- Puzzle {p_idx} (Size k={k}, Heuristic={h_long_name}) ---\n"
            )

            if cost == "OOM":
                out_file.write(f"Minimum number of moves = {cost}\n")
                out_file.write("Result: OOM Search Cutoff Met\n")
                out_file.write(f"Nodes Explored before OOM = {nodes}\n")
            else:
                out_file.write(f"Minimum number of moves = {cost}\n")
                out_file.write(f"Time taken = {execution_ms:.2f} ms\n")
                out_file.write(f"Nodes Explored = {nodes}\n")

                if isinstance(cost, int) and cost >= 10:
                    out_file.write(
                        "Note: Board configurations omitted because optimal solution moves >= 10.\n"
                    )
                elif path is not None:
                    for step_idx, board in enumerate(path):
                        out_file.write(format_board_output(board, k) + "\n")
                        if step_idx < len(path) - 1:
                            out_file.write("\n")
            out_file.write("\n")
            print(f"Puzzle {p_idx} processed. Result logged to sample_output.txt.")

    print(f"\nTasks 1 & 2 are done. Records output to: {SAMPLE_OUTPUT_FILE}")


def run_task_3():
    print("Executing Task 3: Generating 10 solvable 4x4 boards...")
    print("=" * 50)

    goal = tuple(list(range(1, 16)) + [0])
    puzzle_cases = []
    seen = {goal}

    while len(puzzle_cases) < 10:
        state = goal
        steps = random.randint(80, 140)
        last = None
        for _ in range(steps):
            nbrs = get_neighbors(state, 4)
            if last and len(nbrs) > 1:
                nbrs = [n for n in nbrs if n != last]
            state = random.choice(nbrs)
            last = state

        if state not in seen and is_solvable(state, 4):
            seen.add(state)
            puzzle_cases.append(state)

    with open(PUZZLES_FILE, "w") as p_file:
        for idx, board in enumerate(puzzle_cases, 1):
            p_file.write(f"## Puzzle {idx:02d} ##\n")
            p_file.write("4\n")
            p_file.write(format_board_output(board, 4) + "\n\n")
    print(f"Puzzles successfully written to: {PUZZLES_FILE}")

    weights = [1.0, 1.2, 2.0, 5.0]
    heuristic_keys = ["1", "2", "3", "4", "5"]

    with open(METRICS_OUTPUT_FILE, "w") as out_file:
        out_file.write(
            "                  3  Per-Input Empirical Results                         \n"
        )
        out_file.write("-" * 73)
        out_file.write("\n")

        for p_idx, board in enumerate(puzzle_cases, 1):
            out_file.write(f"3.{p_idx}  Input Configuration {p_idx}\n\n")
            # if nothing works, will be showing linear conflict
            # baseline_lc_func = HEURISTICS["4"][2]
            # true_optimal, _, _ = astar(board, 4, baseline_lc_func, w=1.0)

            out_file.write("Metric A: Nodes Explored (Search Complexity)\n\n")
            out_file.write(
                f"{'Heuristic':<20} {'w=1.0':<12} {'w=1.2':<12} {'w=2.0':<12} {'w=5.0':<12}\n"
            )
            out_file.write("-" * 68 + "\n")
            cost_map = {}
            for h_key in heuristic_keys:
                h_short, h_long, h_func = HEURISTICS[h_key]
                node_row = f"{h_long:<20}"
                cost_map[h_short] = []

                for w in weights:
                    cost, path, nodes = astar(board, 4, h_func, w=w)
                    if cost == "OOM" or nodes >= NODE_LIMIT - 1000:
                        node_row += f" {'OOM':<12}"
                        cost_map[h_short].append("OOM")
                    elif cost is None:
                        node_row += f" {'Failed':<12}"
                        cost_map[h_short].append("---")
                    else:
                        node_row += f" {nodes:<12,}"
                        cost_map[h_short].append(cost)

                out_file.write(node_row + "\n")

            out_file.write("\nMetric B: Solution Move Count (Path Optimality)\n\n")
            out_file.write(
                f"{'Heuristic':<20} {'w=1.0':<12} {'w=1.2':<12} {'w=2.0':<12} {'w=5.0':<12}\n"
            )
            out_file.write("-" * 68 + "\n")

            for h_key in heuristic_keys:
                h_short, h_long, _ = HEURISTICS[h_key]
                cost_row = f"{h_long:<20}"
                for val in cost_map[h_short]:
                    if val == "OOM":
                        cost_row += f" {'OOM':<12}"
                    else:
                        cost_row += f" {val:<12}"
                out_file.write(cost_row + "\n")
            out_file.write("=" * 68 + "\n")

    print(f"Task 3 metrics successfully written to: {METRICS_OUTPUT_FILE}")


def main():
    run_tasks_1_and_2()
    run_task_3()
    print(
        "\nProcessing complete! All analytical execution output files have been updated successfully."
    )


if __name__ == "__main__":
    main()
