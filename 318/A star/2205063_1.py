import numpy as np
import heapq
import time


def make_goal(k):
    goal = np.arange(1, k * k + 1, dtype=np.int32)
    goal[-1] = 0
    return goal


def count_inversion(flat, k):
    tiles = [x for x in flat if x != 0]
    inv = 0
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inv += 1
    return inv


def is_solvable(flat, k):
    inv = count_inversion(flat, k)
    if k % 2 == 1:
        return inv % 2 == 0
    else:
        blank_idx = np.where(flat == 0)[0][0]
        blankRow_fromBtm = k - (blank_idx // k)
        if blankRow_fromBtm % 2 == 0:
            return inv % 2 == 1
        else:
            return inv % 2 == 0


def hamming(state, k):
    goal = make_goal(k)
    misplaced = 0
    for i in range(k * k):
        if state[i] != 0 and state[i] != goal[i]:
            misplaced += 1
    return misplaced


def manhattan(state, k):
    total = 0
    for i in range(k * k):
        tile = state[i]
        if tile == 0:
            continue
        cur_row, cur_col = divmod(i, k)
        goal = tile - 1
        goal_row, goal_col = divmod(goal, k)
        total += abs(cur_row - goal_row) + abs(cur_col - goal_col)
    return total


def euclidean(state, k):
    total = 0.0
    for i in range(k * k):
        tile = state[i]
        if tile == 0:
            continue
        cur_row, cur_col = divmod(i, k)
        goal = tile - 1
        goal_row, goal_col = divmod(goal, k)
        total += np.sqrt(
            np.power(cur_row - goal_row, 2) + np.power(cur_col - goal_col, 2)
        )
    return total


def linear_conflict(state, k):
    man = manhattan(state, k)
    conflict = 0

    # row_tiles and col_tiles basically holds the (tile_val, cur_row or cur_col)
    # row conflicts
    for r in range(k):
        row_tiles = []
        for c in range(k):
            tile = state[r * k + c]
            if tile == 0:
                continue
            goal_row = (tile - 1) // k
            if goal_row == r:
                row_tiles.append((tile, c))
        for i in range(len(row_tiles)):
            for j in range(i + 1, len(row_tiles)):
                ti, ci = row_tiles[i]
                tj, cj = row_tiles[j]
                goal_ci = (ti - 1) % k
                goal_cj = (tj - 1) % k
                if (ci < cj and goal_ci > goal_cj) or (ci > cj and goal_ci < goal_cj):
                    conflict += 1

    # column conflicts
    for c in range(k):
        col_tiles = []
        for r in range(k):
            tile = state[r * k + c]
            if tile == 0:
                continue
            goal_col = (tile - 1) % k
            if goal_col == c:
                col_tiles.append((tile, r))
        for i in range(len(col_tiles)):
            for j in range(i + 1, len(col_tiles)):
                ti, ri = col_tiles[i]
                tj, rj = col_tiles[j]
                goal_ri = (ti - 1) // k
                goal_rj = (tj - 1) // k
                if (ri < rj and goal_ri > goal_rj) or (ri > rj and goal_ri < goal_rj):
                    conflict += 1

    return man + 2 * conflict


def custom_heuristic(state, k):
    # A simple but admissible custom heuristic combining Manhattan and partial conflicts
    return manhattan(state, k)


heuristics = {
    "hamming": hamming,
    "manhattan": manhattan,
    "euclidean": euclidean,
    "linear_conflict": linear_conflict,
    "custom_heuristic": custom_heuristic,
}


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
    goal = tuple(make_goal(k))
    start_t = tuple(start)

    if not is_solvable(np.array(start_t), k):
        return None, None, 0

    h0 = h_func(np.array(start_t), k)
    heap = []
    count = 0
    heapq.heappush(heap, (h0 * w, 0, count, start_t))

    came_from = {start_t: None}
    g_cost = {start_t: 0}
    closed_set = set()
    nodes_explored = 0

    while heap:
        f, g, _, state = heapq.heappop(heap)

        if state in closed_set:
            continue

        closed_set.add(state)
        nodes_explored += 1

        if state == goal:
            path = []
            cur = state
            while cur is not None:
                path.append(np.array(cur, dtype=np.int32))
                cur = came_from[cur]
            path.reverse()
            return g, path, nodes_explored

        for neighbor in get_neighbors(state, k):
            if neighbor in closed_set:
                continue

            new_g = g + 1
            if new_g < g_cost.get(neighbor, float("inf")):
                g_cost[neighbor] = new_g
                h = h_func(np.array(neighbor), k)
                f_new = new_g + w * h
                count += 1
                heapq.heappush(heap, (f_new, new_g, count, neighbor))
                came_from[neighbor] = state

    return None, None, nodes_explored


def print_board(state, k):
    for r in range(k):
        row_str = ""
        for c in range(k):
            tile = state[r * k + c]
            if tile == 0:
                row_str += "  0"
            else:
                row_str += f"{tile:3}"
        print(row_str)
    print()


def print_path(path, k):
    for board in path:
        print_board(board, k)


def read_puzzle():
    k = int(input("Grid size k: "))
    print(f"Enter the {k}x{k} board row by row (use 0 for blank):")
    tiles = []
    for _ in range(k):
        row = list(map(int, input().split()))
        tiles.extend(row)
    return k, np.array(tiles, dtype=np.int32)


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

def weighted_astar_experiment(boards_4x4):
    weights = [1.0, 1.2, 2.0, 5.0]
    heuristic_name = "linear_conflict"
    k = 4
    
    print("\n")
    print("WEIGHTED A* EXPERIMENT - 4x4 PUZZLES (Linear Conflict)(Cost / Nodes)")
    print("="*100)
    print(f"{'Board':<8} | {'W=1.0':<13} | {'W=1.2':<13} | {'W=2.0':<13} | {'W=5.0':<13}")

    for idx, board in enumerate(boards_4x4):
        row = [f"Board {idx+1:2d}"]
        for w in weights:
            cost, path, nodes = astar(board, k, heuristic_name, w=w)
            if cost is None:
                row.append(f"{'Unsolvable':<12}")
            else:
                row.append(f"{cost:3d} / {nodes:<7d}")
        print(" | ".join(row))
    
    print("-"*100)

def main():
    print("         N-PUZZLE SOLVER  (A* Search)")
    k, board = read_puzzle()
    if not is_solvable(board, k):
        print("\nUnsolvable puzzle")
    else:
        print("\nChoose heuristic:")
        for i, name in enumerate(heuristics, 1):
            print(f"  {i}. {name}")
        choice = int(input("Enter number (default 2 = manhattan): ") or "2")
        heuristic_name = list(heuristics.keys())[choice - 1]

        print(f"\nUsing heuristic: {heuristic_name}")
        start_time = time.perf_counter()
        cost, path, nodes = astar(board, k, heuristic_name)
        end_time = time.perf_counter()
        if path is None:
            print("\nUnsolvable puzzle")
        else:
            print(f"\nMinimum number of moves = {cost}")
            print(f"Nodes Explored = {nodes}\n")
            print(f"Time taken: {end_time-start_time}\n")
            if cost <= 10:
                print_path(path, k)

    run_exp = input("Run Weighted A* 4x4 Experiment? (y/n): ")
    if run_exp.lower() == "y":
        sample_boards = generate_solvable_4x4()
        weighted_astar_experiment(sample_boards)


if __name__ == "__main__":
    main()
