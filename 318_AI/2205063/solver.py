import sys
import time
import math
import random
from typing import List, Tuple, Optional


def readInput(filename: Optional[str] = None) -> Tuple[int, List[List[float]]]:
    # read N and the N*N cost matrix from a file or stdin
    data = (
        open(filename, encoding="utf-8").read() if filename else sys.stdin.read()
    ).split()
    if not data:
        raise ValueError("Empty input")

    # first token is  number of cities N
    it = iter(data)
    N = int(next(it))
    if N < 2:
        raise ValueError("N must be at least 2")

    # build the N*N cost matrix row by row
    cost = [[0.0] * N for _ in range(N)]
    for i in range(N):
        for j in range(N):
            try:
                cost[i][j] = float(next(it))
            except StopIteration:
                raise ValueError("Incomplete N * N cost matrix")
    return N, cost


def calculateTourCost(tour: List[int], cost: List[List[float]]) -> float:
    """Return complete tour cost, including the edge back to tour[0]."""
    if not tour:
        return 0.0
    # sum edges between consecutive cities
    total = sum(cost[tour[i]][tour[i + 1]] for i in range(len(tour) - 1))
    # add the return edge from last city back to first city
    return total + cost[tour[-1]][tour[0]]


def validateTour(tour: List[int], N: int) -> bool:
    """
    ekta valid tour e N ta city thake=be, city 0 thekei journey shuru hobe, shob city 
    ekbar i visit korbe, ar shob city er existence thakbe
    """
    return (
        len(tour) == N
        and tour[0] == 0
        and len(set(tour)) == N
        and sorted(tour) == list(range(N))
    )


# time complexity of greedyTSP is O(N^2) because for each of the N cities, 
# we scan through all N cities to find the nearest unvisited city.
def greedyTSP(
    N: int, cost: List[List[float]], start: int = 0
) -> Tuple[List[int], float]:
    # track which cities have been visited
    visited = [False] * N
    visited[start] = True
    tour = [start]
    current = start

    # build tour by repeatedly selecting nearest unvisited city
    for _ in range(N - 1):
        # need to visit N-1 more cities
        best_city = -1
        best_cost = float("inf")

        # Choose the cheapest edge from the current city to an unvisited city.
        # scan all the cities to find nearest unvisted one
        for city in range(N):
            if not visited[city] and cost[current][city] < best_cost:
                best_cost = cost[current][city]
                best_city = city

        if best_city == -1:
            raise RuntimeError("Could not construct a complete tour")

        # add selected city to tour
        tour.append(best_city)
        visited[best_city] = True
        current = best_city

    return tour, calculateTourCost(tour, cost)


def generateRandomTour(N: int) -> List[int]:
    """
    keep city 0 as it is, and then just shuffke the rest
    """
    rest = list(range(1, N))
    random.shuffle(rest)
    return [0] + rest


def generateNeighbor(tour: List[int]) -> Tuple[List[int], int, int]:
    """Generate the required 2-Opt/segment-reversal neighbor.

    The selected positions satisfy 1 <= i < j < N, so City 0 remains fixed.
    """
    N = len(tour)
    # too small for meaningful 2-opt
    if N <= 3:
        new_tour = tour[:]
        if N == 3:
            # swap cities at positions 1 and 2
            new_tour[1], new_tour[2] = new_tour[2], new_tour[1]
        return new_tour, 1, 2

    # select two random positions in range [1, N-1]
    i = random.randint(1, N - 2)        # start of segment to reverse
    j = random.randint(i + 1, N - 1)    # end of segment to reverse
    new_tour = tour[:]
    # reverse the segment from position i to position j 
    new_tour[i : j + 1] = reversed(new_tour[i : j + 1])
    return new_tour, i, j


def isSymmetric(cost: List[List[float]], tol: float = 1e-9) -> bool:
    """
    symmetric matrix has cost[i][j]==cost[j][i] for all i, j.
    symmetric TSP: 2-opt reversal changes only 2 edges
    assymetric TSP: 2-opt reversal changes internal edge directions
    parameters:
        cost: N*N cost matrix
        tol: tolerance for floating point comparison
    returns true if matrix is symmetric, false otherwise
    """
    n = len(cost)
    return all(
        abs(cost[i][j] - cost[j][i]) <= tol for i in range(n) for j in range(i + 1, n)
    )


def compute_2opt_delta(
    tour: List[int], i: int, j: int, cost: List[List[float]]
) -> float:
    """
    only valid for symmetric tsp. for assymetric tsp, reversing internal 
    edges changes their direction, so we must recalculate the full cost.
    parameters: current tour, i: start position of reversed segment, 
                end position of reversed segment, cost matrix
    returns change in tour cost(new_cost-old_cost)
    """
    n = len(tour)
    # city before segment, first city in segment
    a, b = tour[i - 1], tour[i]
    # last city in segment, city after segment(wraps around if j=N-1)
    c, d = tour[j], tour[(j + 1) % n]

    # Cost of edges being removed
    removed = cost[a][b] + cost[c][d]
    # Cost of edges being added
    added = cost[a][c] + cost[b][d]

    # Net change in cost
    return added - removed


def simulatedAnnealing(
    N: int,
    cost: List[List[float]],
    initial_tour: Optional[List[int]] = None,
    T0: float = 1000.0,
    alpha: float = 0.995,
    Tmin: float = 0.001,
    iters_per_temp: int = 100,
    max_iters: int = 100000,
    seed: Optional[int] = None,
) -> dict:
    """
    start with initial solution, set initial temp T0, and then repeat until T < Tmin or max_iters reached:
        for iters_per_temp iterations:
            gen neighbor using 2-opt reversal
            compute cost difference delta = new_cost - current_cost
            if delta <= 0: accept neighbor as new current solution
            else: accept neighbor with probability exp(-delta/T)
            if accepted update current solution
        cool down temperature T = alpha * T
    return best solution found
    """
    # parameter validation
    if T0 <= 0 or Tmin <= 0:
        raise ValueError("T0 and Tmin must be positive")
    if not 0 < alpha < 1:
        raise ValueError("alpha must satisfy 0 < alpha < 1")
    if iters_per_temp <= 0 or max_iters <= 0:
        raise ValueError("Iteration limits must be positive")

    # Local RNG makes repeated experiments reproducible without changing the
    # global random state used by unrelated code.
    rng = random.Random(seed)

    # initialize current solution
    if initial_tour is None:
        # method 1: random initial tour
        rest = list(range(1, N))
        rng.shuffle(rest)
        current = [0] + rest
    else:
        # method 2: use provided initial tour
        current = initial_tour[:]

    if not validateTour(current, N):
        raise ValueError("Initial tour is invalid")

    # save initial state for reporting
    initial_copy = current[:]
    current_cost = calculateTourCost(current, cost)
    # track the best solution found so far
    best = current[:]
    best_cost = current_cost

    # initialize temperature and counters
    T = T0
    total_iters = 0
    accepted = 0
    worse_accepted = 0
    symmetric = isSymmetric(cost) # detect symmetry to enable O(1) delta optimization

    start_time = time.perf_counter()
    # main SA loop
    while T > Tmin and total_iters < max_iters:
        # perform iters_per_temp iterations at the current temperature
        for _ in range(iters_per_temp):
            # check if reached max_iters limit
            if total_iters >= max_iters:
                break

            # Use the required operation, but with a local RNG.
            if N <= 3:
                neighbor = current[:]
                i, j = 1, 2
                if N == 3:
                    neighbor[1], neighbor[2] = neighbor[2], neighbor[1]
            else:
                i = rng.randint(1, N - 2)
                j = rng.randint(i + 1, N - 1)
                neighbor = current[:]
                neighbor[i : j + 1] = reversed(neighbor[i : j + 1])

            if symmetric:
                delta = compute_2opt_delta(current, i, j, cost) #optimization
            else:
                # O(N) exact delta for asymmetric TSP
                # Reversing internal edges changes their direction,
                # so we must recalculate the full cost.
                neighbor_cost = calculateTourCost(neighbor, cost)
                delta = neighbor_cost - current_cost

            # delta <= 0: always accept.
            # delta > 0: accept with P = exp(-delta/T)
            if delta <= 0:
                accept = True
            else:
                probability = math.exp(-delta / T)
                accept = rng.random() < probability
                if accept:
                    worse_accepted += 1
            # if accepeted move to neighbor
            if accept:
                current = neighbor
                current_cost += delta # O(1) update using delta
                accepted += 1
                # update best solution if improved
                if current_cost < best_cost:
                    best = current[:]
                    best_cost = current_cost

            total_iters += 1 #count this iter

        # Tnew = alpha * Tcurrent.
        T *= alpha

    elapsed = time.perf_counter() - start_time

    return {
        "tour": best,
        "cost": best_cost,
        "initial_tour": initial_copy,
        "initial_cost": calculateTourCost(initial_copy, cost),
        "T0": T0,
        "alpha": alpha,
        "Tmin": Tmin,
        "iters_per_temp": iters_per_temp,
        "max_iters": max_iters,
        "total_iters": total_iters,
        "accepted": accepted,
        "worse_accepted": worse_accepted,
        "time": elapsed,
        "final_T": T,
    }


def printTour(tour: List[int]) -> str:
    """Format a tour and explicitly show the return to the start."""
    return " -> ".join(map(str, tour)) + f" -> {tour[0]}"


def printResults(
    N, greedy_tour, greedy_cost, greedy_time, sa_result, sa_init_tour=None
):
    if sa_init_tour is None:
        sa_init_tour = sa_result["initial_tour"]

    print("=" * 40)
    print("TRAVELLING SALESMAN PROBLEM")
    print("=" * 40)
    print(f"\nNumber of Cities: {N}")

    print("\n---------- GREEDY METHOD ----------")
    print(f"Tour:\n{printTour(greedy_tour)}")
    print(f"Total Cost: {greedy_cost:.4f}")
    print(f"Execution Time: {greedy_time:.6f} seconds")

    print("\n---------- SIMULATED ANNEALING ----------")
    print(f"Initial Solution:\n{printTour(sa_init_tour)}")
    print(f"Initial Cost: {sa_result['initial_cost']:.4f}")
    print(f"Best Tour Found:\n{printTour(sa_result['tour'])}")
    print(f"Best Cost: {sa_result['cost']:.4f}")
    print(f"Initial Temperature: {sa_result['T0']}")
    print(f"Cooling Rate: {sa_result['alpha']}")
    print(f"Total Iterations: {sa_result['total_iters']}")
    print(f"Accepted Moves: {sa_result['accepted']}")
    print(f"Worse Moves Accepted: {sa_result['worse_accepted']}")
    print(f"Execution Time: {sa_result['time']:.6f} seconds")

    print("\n---------- COMPARISON ----------")
    print(f"Greedy Cost: {greedy_cost:.4f}")
    print(f"Simulated Annealing Cost: {sa_result['cost']:.4f}")

    if abs(greedy_cost - sa_result["cost"]) < 1e-6:
        print("\nBest Method for This Run:")
        print("Both methods produced the same cost.")
    elif sa_result["cost"] < greedy_cost:
        improvement = (greedy_cost - sa_result["cost"]) / greedy_cost * 100
        print("\nBest Method for This Run: Simulated Annealing")
        print(f"Improvement: {improvement:.2f}%")
    else:
        print("\nBest Method for This Run: Greedy")

    print("=" * 40)


# Aliases 
read_input = readInput
calculate_tour_cost = calculateTourCost
greedy_tsp = greedyTSP
generate_random_tour = generateRandomTour
generate_neighbor = generateNeighbor
simulated_annealing = simulatedAnnealing
print_results = printResults
validate_tour = validateTour


if __name__ == "__main__":
    filename = sys.argv[1] if len(sys.argv) > 1 else None
    N, cost = readInput(filename)

    start = time.perf_counter()
    greedy_tour, greedy_cost = greedyTSP(N, cost, start=0)
    greedy_time = time.perf_counter() - start

    sa_result = simulatedAnnealing(
        N,
        cost,
        initial_tour=greedy_tour[:],
        T0=1000.0,
        alpha=0.995,
        Tmin=0.001,
        iters_per_temp=100,
        max_iters=100000,
        seed=42,
    )
    printResults(N, greedy_tour, greedy_cost, greedy_time, sa_result, greedy_tour)
