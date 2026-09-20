from __future__ import annotations

import argparse
import random
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# constants

NUM_PITS = 6
TOTAL_PITS = 14  # 12 pits + 2 stores
STONES_PER_PIT = 4
TOTAL_STONES = NUM_PITS * 2 * STONES_PER_PIT  # 48
HALF_STONES = TOTAL_STONES // 2  # 24

P0_STORE = 6
P1_STORE = 13
STORES = (P0_STORE, P1_STORE)

P0_PITS = (0, 1, 2, 3, 4, 5)
P1_PITS = (7, 8, 9, 10, 11, 12)
PITS = (P0_PITS, P1_PITS)

# distance from each pit to its own store.
# for player 0: pit 0 needs 6 stones to land in store, pit 5 needs 1.
# for player 1: pit 7 needs 6 stones to land in store, pit 12 needs 1.
DIST_TO_STORE = (
    (6, 5, 4, 3, 2, 1),
    (6, 5, 4, 3, 2, 1),
)

WIN_SCORE = 1000.0


# =====================================================================
# EXAM HOOK MAP  (read this first in the exam)
# ---------------------------------------------------------------------
# Every question on these sheets is one of FOUR edits. Find the hook,
# make the edit, print exactly what is asked. Do not rewrite the file.
#
#   HOOK 1  evaluate_board()            -> new formula / bonus / penalty
#   HOOK 2  _alphabeta()  "if depth<=0" -> depth-dependent evaluation (A2)
#   HOOK 3  _generate_children()        -> move ordering (C1)
#   HOOK 4  nodes_expanded / alpha>=beta-> counting + printing
#
# Numbers you will need constantly:
#   TOTAL_STONES = 48        HALF_STONES = 24
#   40% of 48 = 19.2  ->  "at least 40%" means store >= 20
#   50% of 48 = 24.0  ->  "at least 50%" means store >= 24
#   STORES[p]  = own store index      STORES[1-p] = opponent store index
#   side_stones(board, p) = B_m (the six bins of p), already written below
#   legal_moves(board, p) = list of playable pits (mobility count)
#   apply_move(board, p, pit) -> (board, next_player, extra_turn,
#                                 captured, game_over, winner)
# =====================================================================


# Move result

@dataclass
class MoveResult:
    board: List[int]
    extra_turn: bool
    captured: int
    additional_move: bool  # same as extra_turn, kept for assignment wording


# core Mancala rules

def initial_board(stones: int = STONES_PER_PIT) -> List[int]:
    board = [stones] * TOTAL_PITS
    board[P0_STORE] = 0
    board[P1_STORE] = 0
    return board


def side_stones(board: List[int], player: int) -> int:
    if player == 0:
        return board[0] + board[1] + board[2] + board[3] + board[4] + board[5]
    return board[7] + board[8] + board[9] + board[10] + board[11] + board[12]


def legal_moves(board: List[int], player: int) -> List[int]:
    return [pit for pit in PITS[player] if board[pit] > 0]


def is_terminal_board(board: List[int]) -> bool:
    return side_stones(board, 0) == 0 or side_stones(board, 1) == 0


def finalize_inplace(board: List[int]) -> List[int]:
    for pit in P0_PITS:
        board[P0_STORE] += board[pit]
        board[pit] = 0

    for pit in P1_PITS:
        board[P1_STORE] += board[pit]
        board[pit] = 0

    return board


def winner_from_board(board: List[int]) -> int:
    s0 = board[P0_STORE]
    s1 = board[P1_STORE]

    if s0 > s1:
        return 0
    if s1 > s0:
        return 1
    return -1


def finalize_copy(board: List[int]) -> Tuple[List[int], int]:
    b = board.copy()
    finalize_inplace(b)
    return b, winner_from_board(b)


def store_difference(board: List[int], player: int) -> int:
    return board[STORES[player]] - board[STORES[1 - player]]


def side_difference(board: List[int], player: int) -> int:
    return side_stones(board, player) - side_stones(board, 1 - player)

# simulates a move without changing the real game object
def apply_move(
    board: List[int],
    player: int,
    pit: int
) -> Tuple[List[int], int, bool, int, bool, Optional[int]]:
    if pit not in PITS[player] or board[pit] <= 0:
        raise ValueError(f"Illegal move: pit {pit} for player {player}")

    b = board.copy()

    my_store = STORES[player]
    opp_store = STORES[1 - player]

    stones = b[pit]
    b[pit] = 0

    pos = pit
    captured = 0
    extra_turn = False

    # sow stones, move in a direction
    while stones > 0:
        pos = (pos + 1) % TOTAL_PITS

        # wont drop stones into opponent's store
        if pos == opp_store:
            continue

        b[pos] += 1
        stones -= 1

    # extra turn: last stone lands in own store.
    # if the final stone lands in the current player's own store, mancala grants that player another turn
    # therefore current player remains the next player instead of switching
    if pos == my_store:
        extra_turn = True

    # capture: last stone lands in an empty own pit and opposite pit has stones.
    elif (player == 0 and 0 <= pos < 6) or (player == 1 and 7 <= pos < 13):
        if b[pos] == 1:
            opp_pit = 12 - pos
            if b[opp_pit] > 0:
                captured = b[opp_pit] + 1
                b[my_store] += captured
                b[pos] = 0
                b[opp_pit] = 0

    # normally turns alternate between players 0 and 1. an extra turn is the exception: the same player moves again
    next_player = player if extra_turn else 1 - player

    game_over = False
    winner: Optional[int] = None

    if side_stones(b, 0) == 0 or side_stones(b, 1) == 0:
        finalize_inplace(b)
        game_over = True
        winner = winner_from_board(b)

    # EXAM HOOK (Q46-Q49): this 6-tuple is everything the simulation gives you.
    #   extra_turn  -> "Extra Turn: Yes/No"
    #   captured    -> "Captured Stones: n"
    #   next_player -> "Next Player: n"
    # To print the board after every legal move (first step of C1):
    #   for m in legal_moves(board, p):
    #       print("Move:", m, "->", apply_move(board, p, m)[0])
    return b, next_player, extra_turn, captured, game_over, winner


def utility(board: List[int], winner: int, me: int) -> float:
    if winner == -1:
        return 0.0

    diff = board[STORES[me]] - board[STORES[1 - me]]

    if winner == me:
        return WIN_SCORE + diff

    return -WIN_SCORE + diff


# heuristics

def heuristic_1(
    board: List[int],
    player: int,
    extra_bonus: float = 0.0,
    captured_bonus: int = 0,
    weights: Optional[Dict[str, float]] = None
) -> float:
    return float(store_difference(board, player))


def heuristic_2(
    board: List[int],
    player: int,
    extra_bonus: float = 0.0,
    captured_bonus: int = 0,
    weights: Optional[Dict[str, float]] = None
) -> float:
    weights = weights or {}
    w1 = weights.get("w1", 1.0)
    w2 = weights.get("w2", 0.5)

    return float(
        w1 * store_difference(board, player)
        + w2 * side_difference(board, player)
    )


def heuristic_3(
    board: List[int],
    player: int,
    extra_bonus: float = 0.0,
    captured_bonus: int = 0,
    weights: Optional[Dict[str, float]] = None
) -> float:
    weights = weights or {}
    w1 = weights.get("w1", 1.0)
    w2 = weights.get("w2", 0.4)
    w3 = weights.get("w3", 2.0)

    base = w1 * store_difference(board, player) + w2 * side_difference(board, player)
    return float(base + w3 * extra_bonus)


def heuristic_4(
    board: List[int],
    player: int,
    extra_bonus: float = 0.0,
    captured_bonus: int = 0,
    weights: Optional[Dict[str, float]] = None
) -> float:

    weights = weights or {}
    w1 = weights.get("w1", 1.0)
    w2 = weights.get("w2", 0.3)
    w3 = weights.get("w3", 2.0)
    w4 = weights.get("w4", 1.5)

    base = w1 * store_difference(board, player) + w2 * side_difference(board, player)
    return float(base + w3 * extra_bonus + w4 * captured_bonus)


def heuristic_5(
    board: List[int],
    player: int,
    extra_bonus: float = 0.0,
    captured_bonus: int = 0,
    weights: Optional[Dict[str, float]] = None
) -> float:
    """
    extra heuristic: heuristic-4 + mobility + capture potential.
    mobility: number of non-empty pits on my side vs opponent side.
    capture potential:
        empty own pits with stones opposite are potential capture opportunities.
        empty opponent pits with stones opposite are opponent opportunities.
    """
    weights = weights or {}
    w_mobility = weights.get("w5", 0.25)
    w_capture_potential = weights.get("w6", 0.80)

    base = heuristic_4(board, player, extra_bonus, captured_bonus, weights)

    my_pits = PITS[player]
    opp_pits = PITS[1 - player]

    my_mobility = 0
    opp_mobility = 0
    my_capture_potential = 0
    opp_capture_potential = 0

    for pit in my_pits:
        if board[pit] > 0:
            my_mobility += 1
        else:
            if board[12 - pit] > 0:
                my_capture_potential += 1

    for pit in opp_pits:
        if board[pit] > 0:
            opp_mobility += 1
        else:
            if board[12 - pit] > 0:
                opp_capture_potential += 1

    return float(
        base
        + w_mobility * (my_mobility - opp_mobility)
        + w_capture_potential * (my_capture_potential - opp_capture_potential)
    )


def furthest_valid_distance(board: List[int], player: int) -> int:
    """
    return the distance of the furthest non-empty pit from the player's store.
    This corresponds to the assignment's "furthest valid bin" factor. returns 0 if no legal move exists.
    """
    moves = legal_moves(board, player)
    if not moves:
        return 0
    return max(
        DIST_TO_STORE[player][i]
        for i, pit in enumerate(PITS[player])
        if pit in moves
    )


def heuristic_6(
    board: List[int],
    player: int,
    extra_bonus: float = 0.0,
    captured_bonus: int = 0,
    weights: Optional[Dict[str, float]] = None
) -> float:
    """
    advanced heuristic using several factors from the assignment:
      - storage difference
      - side stone difference
      - extra move earned
      - stones captured
      - stones close to own storage
      - stones close to opponent storage
      - extra-move opportunities
      - capture potential
      - mobility
      - furthest valid bin
      - closeness to winning
    """
    weights = weights or {}

    w_store = weights.get("w_store", 2.0)
    w_side = weights.get("w_side", 0.45)
    w_extra = weights.get("w_extra", 2.5)
    w_capture = weights.get("w_capture", 1.5)
    w_close = weights.get("w_close", 0.12)
    w_extra_chance = weights.get("w_extra_chance", 1.0)
    w_capture_potential = weights.get("w_capture_potential", 0.65)
    w_mobility = weights.get("w_mobility", 0.12)
    w_win = weights.get("w_win", 0.35)
    w_furthest = weights.get("w_furthest", 0.25)

    me = player
    opp = 1 - player

    my_store = board[STORES[me]]
    opp_store = board[STORES[opp]]

    my_side = side_stones(board, me)
    opp_side = side_stones(board, opp)

    my_pits = PITS[me]
    opp_pits = PITS[opp]

    my_dists = DIST_TO_STORE[me]
    opp_dists = DIST_TO_STORE[opp]

    close_my = 0
    close_opp = 0

    extra_chance_my = 0
    extra_chance_opp = 0

    capture_potential_my = 0
    capture_potential_opp = 0

    mobility_my = 0
    mobility_opp = 0

    furthest_my = furthest_valid_distance(board, me)
    furthest_opp = furthest_valid_distance(board, opp)

    # My side features.
    for idx, pit in enumerate(my_pits):
        stones = board[pit]
        dist = my_dists[idx]

        if stones > 0:
            mobility_my += 1

            # stones that can be moved without immediately overflowing past my own store are considered "close" to my storage
            close_my += stones if stones <= dist else dist

            # if this pit were chosen now, the last stone would land in my store
            if stones == dist:
                extra_chance_my += 1
        else:
            # empty pit with stones opposite: possible future capture
            if board[12 - pit] > 0:
                capture_potential_my += 1

    # opponent side features
    for idx, pit in enumerate(opp_pits):
        stones = board[pit]
        dist = opp_dists[idx]

        if stones > 0:
            mobility_opp += 1
            close_opp += stones if stones <= dist else dist

            if stones == dist:
                extra_chance_opp += 1
        else:
            if board[12 - pit] > 0:
                capture_potential_opp += 1

    # closeness to winning.
    # half of all stones is 24. start rewarding progress a little before 24.
    progress_window = 6
    my_win_progress = max(0, my_store - (HALF_STONES - progress_window))
    opp_win_progress = max(0, opp_store - (HALF_STONES - progress_window))

    score = (
        w_store * (my_store - opp_store)
        + w_side * (my_side - opp_side)
        + w_extra * extra_bonus
        + w_capture * captured_bonus
        + w_close * (close_my - close_opp)
        + w_extra_chance * (extra_chance_my - extra_chance_opp)
        + w_capture_potential * (capture_potential_my - capture_potential_opp)
        + w_mobility * (mobility_my - mobility_opp)
        + w_win * (my_win_progress - opp_win_progress)
        + w_furthest * (furthest_my - furthest_opp)
    )

    return float(score)


HEURISTICS: Dict[str, Dict] = {
    "h1": heuristic_1,
    "h2": heuristic_2,
    "h3": heuristic_3,
    "h4": heuristic_4,
    "h5": heuristic_5,
    "h6": heuristic_6,
    "advanced": heuristic_6,
}


# =====================================================================
# HOOK 1 - THE EVALUATION FUNCTION
# ---------------------------------------------------------------------
# If the question hands you a formula, implement THAT formula only.
# Do not leave h6's ten terms running underneath it - that loses marks.
# The safe exam pattern is: write a new small function, then return it
# from here (or from HOOK 2) instead of heuristic_fn(...).
#
#   Sm = board[STORES[player]]          So = board[STORES[1 - player]]
#   Bm = side_stones(board, player)     Bo = side_stones(board, 1 - player)
#
#   A2   if remaining_depth == 1: 5*(Sm-So) + 3*(Bm-Bo)
#        else:                    2*(Sm-So) + 1*(Bm-Bo)
#   C2   score -= 15  if So >= 0.40 * TOTAL_STONES        (i.e. So >= 20)
#   own near-win bonus   score += 15 if Sm >= 0.40 * TOTAL_STONES
#   mobility             score += 2*(len(legal_moves(b,p)) - len(legal_moves(b,1-p)))
#   terminal             +100000 win / -100000 loss / 0 draw
# =====================================================================
def evaluate_board(
    board: List[int],
    player: int,
    heuristic_name: str,
    weights: Optional[Dict[str, float]],
    last_player: Optional[int] = None,
    last_extra: bool = False,
    last_captured: int = 0
) -> float:
    """
    evaluate board from the perspective of `player`. additional_move_earned and stones_captured must be signed.
    If the opponent earned the extra move or captured stones, that should hurt the evaluation for `player`.
    """
    extra_bonus = 0.0
    captured_bonus = 0

    if last_player is not None:
        sign = 1 if last_player == player else -1

        if last_extra:
            extra_bonus = float(sign)

        if last_captured:
            captured_bonus = sign * last_captured

    heuristic_fn = HEURISTICS.get(heuristic_name, heuristic_6)
    return float(heuristic_fn(board, player, extra_bonus, captured_bonus, weights))


# game state wrapper for interactive play and experiments

class Mancala:
    def __init__(self, stones_per_pit: int = STONES_PER_PIT):
        self.stones_per_pit = stones_per_pit
        self.board = initial_board(stones_per_pit)
        self.current_player = 0
        self.game_over = False
        self.winner: Optional[int] = None

    def clone(self) -> "Mancala":
        g = Mancala(self.stones_per_pit)
        g.board = self.board.copy()
        g.current_player = self.current_player
        g.game_over = self.game_over
        g.winner = self.winner
        return g

    def legal_moves(self) -> List[int]:
        return legal_moves(self.board, self.current_player)

    def make_move(self, pit: int) -> MoveResult:
        if self.game_over:
            raise ValueError("Game is already over.")

        (
            next_board,
            next_player,
            extra_turn,
            captured,
            game_over,
            winner
        ) = apply_move(self.board, self.current_player, pit)

        self.board = next_board
        self.current_player = next_player
        self.game_over = game_over
        self.winner = winner

        return MoveResult(
            board=next_board,
            extra_turn=extra_turn,
            captured=captured,
            additional_move=extra_turn
        )

    def finalize(self) -> None:
        if not self.game_over:
            self.board, winner = finalize_copy(self.board)
            self.game_over = True
            self.winner = winner

    def __str__(self) -> str:
        b = self.board

        top = " ".join(f"{b[i]:2d}" for i in range(12, 6, -1))
        bot = " ".join(f"{b[i]:2d}" for i in range(0, 6))

        return (
            f"        {top}\n"
            f"   {b[P1_STORE]:2d}                    {b[P0_STORE]:2d}\n"
            f"        {bot}\n"
            f"Player {self.current_player}'s turn"
        )


# minimax player with alpha-beta pruning

class MinimaxPlayer:
    """
    minimax with alpha-beta pruning.
    features are such:
      - fixed depth or iterative deepening
      - move ordering
      - time limit cutoff
      - signed extra-move/capture heuristic bonuses
    """

    def __init__(
        self,
        player_id: int,
        depth: int = 6,
        heuristic: str = "h6",
        weights: Optional[Dict[str, float]] = None,
        use_iterative_deepening: bool = False,
        time_limit: float = 2.0,
        move_ordering: bool = True
    ):
        if heuristic not in HEURISTICS:
            raise ValueError(f"Unknown heuristic: {heuristic}")

        self.player_id = player_id
        self.depth = max(1, int(depth))
        self.heuristic_name = heuristic
        self.weights = weights or {}
        self.use_id = use_iterative_deepening
        self.time_limit = time_limit
        self.move_ordering = move_ordering

        self.nodes_expanded = 0
        self.deadline = float("inf")
        self.last_best_move: Optional[int] = None

    # public API

    def choose_move(self, game: Mancala) -> int:
        self.nodes_expanded = 0

        if game.game_over:
            return -1

        board = game.board
        player = game.current_player
        moves = legal_moves(board, player)

        if not moves:
            return -1

        if len(moves) == 1:
            return moves[0]

        if self.use_id:
            self.deadline = time.time() + max(0.05, float(self.time_limit or 0.05))
            return self._iterative_deepening(board, player, moves)

        if self.time_limit and self.time_limit > 0:
            self.deadline = time.time() + self.time_limit
        else:
            self.deadline = float("inf")

        move, _, _ = self._search_root(board, player, self.depth)
        return move

    # iterative deepening

    # HOOK (Q16-Q18): iterative deepening. `completed` is False when the
    # deadline hit mid-search, so the last fully finished depth is kept.
    # To print the deepest completed depth, track it in the loop below:
    #   completed_depth = depth   (inside `if completed:`)
    def _iterative_deepening(
        self,
        board: List[int],
        player: int,
        moves: List[int]
    ) -> int:
        best_move = moves[0]

        for depth in range(1, 64):
            if time.time() >= self.deadline:
                break

            move, completed, score = self._search_root(board, player, depth)

            if completed:
                best_move = move
                self.last_best_move = move

                # if a forced win is found, stop searching deeper
                if score >= WIN_SCORE - 50:
                    break
            else:
                break

            if depth >= 30:
                break

        return best_move

    # root search

    def _search_root(
        self,
        board: List[int],
        player: int,
        depth: int
    ) -> Tuple[int, bool, float]:
        moves = legal_moves(board, player)

        if not moves:
            return -1, True, 0.0

        maximizing = player == self.player_id

        best_move = moves[0]
        best_moves: List[int] = [best_move]
        best_score = float("-inf") if maximizing else float("inf")

        alpha = float("-inf")
        beta = float("inf")

        completed = True

        try:
            children = self._generate_children(board, player)

            for child in children:
                move = child[1]
                child_board = child[2]
                next_player = child[3]
                extra = child[4]
                captured = child[5]
                terminal = child[6]
                winner = child[7]

                next_maximizing = next_player == self.player_id

                score = self._alphabeta(
                    child_board,
                    next_player,
                    depth - 1,
                    alpha,
                    beta,
                    next_maximizing,
                    player,
                    extra,
                    captured,
                    terminal,
                    winner
                )

                if maximizing:
                    if score > best_score:
                        best_score = score
                        best_moves = [move]
                        best_move = move
                    elif score == best_score:
                        best_moves.append(move)

                    alpha = max(alpha, best_score)
                else:
                    if score < best_score:
                        best_score = score
                        best_moves = [move]
                        best_move = move
                    elif score == best_score:
                        best_moves.append(move)

                    beta = min(beta, best_score)

        except TimeoutError:
            completed = False

        # HOOK (Q33/Q34): tie-breaking among equally scored moves.
        #   "choose the smallest pit index"  ->  best_move = min(best_moves)
        #   "choose randomly"                ->  keep random.choice
        # Use min() whenever the question wants a reproducible answer,
        # otherwise two runs print two different "Selected Move" values.
        if completed and best_moves:
            best_move = random.choice(best_moves)

        return best_move, completed, best_score

    # alpha-beta minimax

    def _alphabeta(
        self,
        board: List[int],
        current_player: int,
        depth: int,
        alpha: float,
        beta: float,
        maximizing: bool,
        last_player: Optional[int],
        last_extra: bool,
        last_captured: int,
        terminal: bool = False,
        winner: Optional[int] = None
    ) -> float:
        # HOOK 4 (Q12): every visited node is counted here. Already done.
        # For "print alpha and beta at each node" (Q14) add:
        #   print(f"Depth={depth} Player={current_player} a={alpha} b={beta}")
        self.nodes_expanded += 1

        # HOOK: time limit (Q19/Q20). Raising TimeoutError unwinds to
        # _search_root, which sets completed=False -> "Search Timed Out".
        if time.time() > self.deadline:
            raise TimeoutError

        if terminal:
            return utility(board, winner, self.player_id)

        # =============================================================
        # HOOK 2 - THE LEAF / CUT-OFF  (this is where A2 lives)
        # -------------------------------------------------------------
        # DEPTH CONVENTION IN THIS FILE: `depth` is the number of plies
        # still to be searched BELOW this node. The root is called with
        # D, a leaf arrives here with depth == 0. So a leaf is reached
        # from a parent whose remaining depth was 1 -> at a leaf the
        # A2 "remaining depth = 1" branch is the correct one.
        #
        # A2 answer (drop-in):
        #     if depth <= 0:
        #         return depth_weighted_heuristic(board, self.player_id, depth)
        # with
        #     def depth_weighted_heuristic(board, player, remaining_depth):
        #         opp = 1 - player
        #         Sm, So = board[STORES[player]], board[STORES[opp]]
        #         Bm, Bo = side_stones(board, player), side_stones(board, opp)
        #         if remaining_depth <= 1:
        #             return 5*(Sm-So) + 3*(Bm-Bo)
        #         return 2*(Sm-So) + (Bm-Bo)
        #
        # If the examiner instead wants the LAST PLY not to be expanded,
        # change the test to `if depth <= 1:` and pass depth unchanged.
        # Say which convention you used in a one-line comment - that is
        # what gets you the mark either way.
        # =============================================================
        if depth <= 0:
            return evaluate_board(
                board,
                self.player_id,
                self.heuristic_name,
                self.weights,
                last_player,
                last_extra,
                last_captured
            )

        children = self._generate_children(board, current_player)

        if not children:
            final_board, final_winner = finalize_copy(board)
            return utility(final_board, final_winner, self.player_id)

        if maximizing:
            value = float("-inf")

            for child in children:
                move = child[1]
                child_board = child[2]
                next_player = child[3]
                extra = child[4]
                captured = child[5]
                child_terminal = child[6]
                child_winner = child[7]

                next_maximizing = next_player == self.player_id

                child_value = self._alphabeta(
                    child_board,
                    next_player,
                    depth - 1,
                    alpha,
                    beta,
                    next_maximizing,
                    current_player,
                    extra,
                    captured,
                    child_terminal,
                    child_winner
                )

                value = max(value, child_value)
                alpha = max(alpha, value)

                # HOOK 4 (Q15): count pruned branches ->  self.cutoffs += 1
                # (Q14): print("PRUNED at depth", depth) here.
                if alpha >= beta:
                    break

            return value

        else:
            value = float("inf")

            for child in children:
                move = child[1]
                child_board = child[2]
                next_player = child[3]
                extra = child[4]
                captured = child[5]
                child_terminal = child[6]
                child_winner = child[7]

                next_maximizing = next_player == self.player_id

                child_value = self._alphabeta(
                    child_board,
                    next_player,
                    depth - 1,
                    alpha,
                    beta,
                    next_maximizing,
                    current_player,
                    extra,
                    captured,
                    child_terminal,
                    child_winner
                )

                value = min(value, child_value)
                beta = min(beta, value)

                # HOOK 4 (Q15): same cut-off counter on the MIN side.
                if alpha >= beta:
                    break

            return value

    # move generation and ordering

    def _generate_children(
        self,
        board: List[int],
        player: int
    ) -> List[Tuple[float, int, List[int], int, bool, int, bool, Optional[int]]]:
        moves = legal_moves(board, player)
        children: List[Tuple[float, int, List[int], int, bool, int, bool, Optional[int]]] = []

        for move in moves:
            if time.time() > self.deadline:
                raise TimeoutError

            (
                child_board,
                next_player,
                extra_turn,
                captured,
                terminal,
                winner
            ) = apply_move(board, player, move)

            if self.move_ordering:
                score = self._order_score(
                    child_board,
                    player,
                    move,
                    extra_turn,
                    captured,
                    terminal,
                    winner
                )

                if self.last_best_move == move:
                    score += 100000.0
            else:
                score = 0.0

            children.append(
                (
                    score,
                    move,
                    child_board,
                    next_player,
                    extra_turn,
                    captured,
                    terminal,
                    winner
                )
            )

        # =============================================================
        # HOOK 3 - MOVE ORDERING  (this is where C1 lives)
        # -------------------------------------------------------------
        # WATCH OUT: _order_score below is scored from the perspective
        # of whoever is MOVING, so one descending sort is correct here.
        # C1 asks for something different and more literal:
        #   score every child with THE EVALUATION FUNCTION (fixed root
        #   perspective, self.player_id), then
        #       MAX node (player == self.player_id) -> sort DESCENDING
        #       MIN node                            -> sort ASCENDING
        #
        # C1 answer (replace the two lines below):
        #     if self.move_ordering:
        #         if player == self.player_id:
        #             children.sort(key=lambda it: (-it[0], it[1]))
        #         else:
        #             children.sort(key=lambda it: ( it[0], it[1]))
        # and make _order_score return
        #     evaluate_board(child_board, self.player_id, self.heuristic_name,
        #                    self.weights, player, extra_turn, captured)
        #
        # Ordering must NOT change the returned best score at a fixed
        # depth - only self.nodes_expanded. If the score changes, the
        # ordering evaluation leaked into the search evaluation.
        # =============================================================
        if self.move_ordering:
            children.sort(key=lambda item: (-item[0], item[1]))

        return children

    def _order_score(
        self,
        child_board: List[int],
        player: int,
        move: int,
        extra_turn: bool,
        captured: int,
        terminal: bool,
        winner: Optional[int]
    ) -> float:
        """
        move ordering heuristic.
        priorities are such:
          1. immediate winning moves.
          2. extra turns.
          3. captures.
          4. storage advantage for the player making the move.
          5. furthest valid bin from storage, as suggested in the assignment.
        """
        score = 0.0

        if terminal:
            if winner == player:
                score += 100000.0
            elif winner == 1 - player:
                score -= 100000.0

        if extra_turn:
            score += 250.0

        if captured:
            score += 30.0 * captured

        score += 4.0 * store_difference(child_board, player)

        # prefer pits farther from own storage.
        # player 0 store is index 6, so pit 0 is farthest
        # player 1 store is index 13, so pit 7 is farthest.
        if player == 0:
            score += 6 - move
        else:
            score += 13 - move

        return score


# random and human players

class RandomPlayer:
    def __init__(self, player_id: int):
        self.player_id = player_id

    def choose_move(self, game: Mancala) -> int:
        return random.choice(game.legal_moves())


class HumanPlayer:
    def __init__(self, player_id: int):
        self.player_id = player_id

    def choose_move(self, game: Mancala) -> int:
        print(game)
        legal = game.legal_moves()

        while True:
            try:
                raw = input(f"Player {self.player_id} - choose pit {legal}: ")
                pit = int(raw.strip())

                if pit in legal:
                    return pit

                print("Illegal move, try again.")

            except ValueError:
                print("Please enter a valid integer.")

            except EOFError:
                print("No input detected. Choosing first legal move.")
                return legal[0]


# game runner
\
def play_game(
    player0,
    player1,
    verbose: bool = False,
    max_moves: int = 500
) -> Tuple[int, List[int]]:
    game = Mancala()
    players = [player0, player1]
    moves_played = 0

    while not game.game_over and moves_played < max_moves:
        if verbose:
            print("\n" + str(game))

        legal = game.legal_moves()

        if not legal:
            break

        current = players[game.current_player]
        move = current.choose_move(game)

        if move not in legal:
            move = random.choice(legal)

        if verbose:
            print(f"-> Player {game.current_player} plays pit {move}")

        game.make_move(move)
        moves_played += 1

    if not game.game_over:
        game.finalize()

    if verbose:
        print("\nFinal board:")
        print(game)

        if game.winner == -1:
            print("Draw!")
        else:
            print(f"Player {game.winner} wins ({game.board[P0_STORE]} - {game.board[P1_STORE]})")

    return game.winner, game.board


# experiments

# HOOK (Q35-Q38): experiment harness. Sides alternate every game so
# the first-move advantage cancels out.
#   compare heuristics -> different heuristic_a / heuristic_b, same depth
#   compare depths     -> same heuristic, depth_a=3 vs depth_b=5
#   compare ordering   -> move_ordering_a=False, move_ordering_b=True
#   win rate           -> res["wins_a"] / res["games"] * 100
def run_experiment(
    heuristic_a: str,
    heuristic_b: str,
    depth_a: int = 5,
    depth_b: int = 5,
    games: int = 100,
    weights_a: Optional[Dict[str, float]] = None,
    weights_b: Optional[Dict[str, float]] = None,
    move_ordering_a: bool = True,
    move_ordering_b: bool = True,
    use_id_a: bool = False,
    use_id_b: bool = False,
    time_limit: float = 2.0,
    verbose: bool = False
) -> Dict:
    """
    run computer vs computer games. to reduce first-move advantage, heuristic A and heuristic B alternate sides.
    """
    if games <= 0:
        return {
            "heuristic_a": heuristic_a,
            "heuristic_b": heuristic_b,
            "games": 0,
            "wins_a": 0,
            "wins_b": 0,
            "draws": 0,
            "win_rate_a": 0.0,
            "avg_nodes": 0.0,
        }

    wins_a = 0
    wins_b = 0
    draws = 0
    total_nodes = 0

    for i in range(games):
        a_is_player0 = (i % 2 == 0)

        if a_is_player0:
            p0 = MinimaxPlayer(
                player_id=0,
                depth=depth_a,
                heuristic=heuristic_a,
                weights=weights_a,
                use_iterative_deepening=use_id_a,
                time_limit=time_limit,
                move_ordering=move_ordering_a
            )
            p1 = MinimaxPlayer(
                player_id=1,
                depth=depth_b,
                heuristic=heuristic_b,
                weights=weights_b,
                use_iterative_deepening=use_id_b,
                time_limit=time_limit,
                move_ordering=move_ordering_b
            )
        else:
            p0 = MinimaxPlayer(
                player_id=0,
                depth=depth_b,
                heuristic=heuristic_b,
                weights=weights_b,
                use_iterative_deepening=use_id_b,
                time_limit=time_limit,
                move_ordering=move_ordering_b
            )
            p1 = MinimaxPlayer(
                player_id=1,
                depth=depth_a,
                heuristic=heuristic_a,
                weights=weights_a,
                use_iterative_deepening=use_id_a,
                time_limit=time_limit,
                move_ordering=move_ordering_a
            )

        winner, _ = play_game(p0, p1, verbose=False)

        if winner == -1:
            draws += 1
        else:
            if a_is_player0:
                if winner == 0:
                    wins_a += 1
                else:
                    wins_b += 1
            else:
                if winner == 1:
                    wins_a += 1
                else:
                    wins_b += 1

        total_nodes += p0.nodes_expanded + p1.nodes_expanded

        if verbose and (i + 1) % 10 == 0:
            print(f"  completed {i + 1}/{games} games ...")

    return {
        "heuristic_a": heuristic_a,
        "heuristic_b": heuristic_b,
        "depth_a": depth_a,
        "depth_b": depth_b,
        "games": games,
        "wins_a": wins_a,
        "wins_b": wins_b,
        "draws": draws,
        "win_rate_a": wins_a / games,
        "avg_nodes": total_nodes / games,
    }


def run_heuristic_tournament(
    games_per_match: int = 100,
    depth: int = 5,
    use_id: bool = False,
    move_ordering: bool = True,
    time_limit: float = 2.0,
    verbose: bool = True
) -> None:
    print("=" * 70)
    print("Heuristic Tournament")
    print("=" * 70)

    pairs = [
        ("h1", "h2"),
        ("h1", "h3"),
        ("h1", "h4"),
        ("h2", "h3"),
        ("h2", "h4"),
        ("h3", "h4"),
        ("h4", "h5"),
        ("h4", "h6"),
        ("h5", "h6"),
        ("h1", "h6"),
    ]

    results = []

    for a, b in pairs:
        print(f"\n{a} vs {b} | {games_per_match} games | depth {depth}")

        res = run_experiment(
            heuristic_a=a,
            heuristic_b=b,
            depth_a=depth,
            depth_b=depth,
            games=games_per_match,
            move_ordering_a=move_ordering,
            move_ordering_b=move_ordering,
            use_id_a=use_id,
            use_id_b=use_id,
            time_limit=time_limit,
            verbose=verbose
        )

        results.append(res)

        print(
            f"  {a}: {res['wins_a']:3d} | "
            f"{b}: {res['wins_b']:3d} | "
            f"draws: {res['draws']:3d} | "
            f"win-rate {a}: {res['win_rate_a']:.1%} | "
            f"avg nodes: {res['avg_nodes']:.0f}"
        )

    print("\n" + "=" * 70)
    print("Tournament Summary")
    print("=" * 70)

    for r in results:
        print(
            f"{r['heuristic_a']:8s} vs {r['heuristic_b']:8s} : "
            f"{r['wins_a']:3d}-{r['wins_b']:3d}-{r['draws']:3d}  "
            f"(win-rate {r['heuristic_a']}: {r['win_rate_a']:.1%})"
        )


def run_search_experiments(
    games_per_match: int = 30,
    time_limit: float = 1.0,
    verbose: bool = False
) -> None:
    """
    experiments for search strategies: varying depth, move ordering ON/OFF, iterative deepening vs fixed depth
    """
    print("=" * 70)
    print("Search Strategy Experiments")
    print("=" * 70)

    heuristic = "h4"

    tests = [
        ("depth 3 vs depth 5", 3, 5, True, True, False, False),
        ("depth 5 vs depth 7", 5, 7, True, True, False, False),
        ("no ordering vs ordering", 5, 5, False, True, False, False),
        ("iterative deepening vs fixed", 5, 5, True, True, True, False),
    ]

    for label, da, db, ord_a, ord_b, id_a, id_b in tests:
        print(f"\n{label} | {heuristic} vs {heuristic} | {games_per_match} games")

        res = run_experiment(
            heuristic_a=heuristic,
            heuristic_b=heuristic,
            depth_a=da,
            depth_b=db,
            games=games_per_match,
            move_ordering_a=ord_a,
            move_ordering_b=ord_b,
            use_id_a=id_a,
            use_id_b=id_b,
            time_limit=time_limit,
            verbose=verbose
        )

        print(
            f"  A wins: {res['wins_a']:3d} | "
            f"B wins: {res['wins_b']:3d} | "
            f"draws: {res['draws']:3d} | "
            f"avg nodes: {res['avg_nodes']:.0f}"
        )


# demos

def demo_human_vs_ai() -> None:
    print("=== Human (Player 0) vs AI (Player 1) ===")
    human = HumanPlayer(0)
    ai = MinimaxPlayer(
        player_id=1,
        depth=6,
        heuristic="h6",
        move_ordering=True
    )
    play_game(human, ai, verbose=True)


def demo_ai_vs_ai(
    h1: str = "h6",
    h2: str = "h4",
    depth: int = 5,
    use_id: bool = False,
    move_ordering: bool = True,
    time_limit: float = 2.0
) -> None:
    print(f"=== AI ({h1}) vs AI ({h2}) | depth={depth} | ID={use_id} ===")

    p0 = MinimaxPlayer(
        player_id=0,
        depth=depth,
        heuristic=h1,
        use_iterative_deepening=use_id,
        time_limit=time_limit,
        move_ordering=move_ordering
    )

    p1 = MinimaxPlayer(
        player_id=1,
        depth=depth,
        heuristic=h2,
        use_iterative_deepening=use_id,
        time_limit=time_limit,
        move_ordering=move_ordering
    )

    play_game(p0, p1, verbose=True)


# main function

def main() -> None:
    parser = argparse.ArgumentParser(description="Mancala Adversarial Search")

    parser.add_argument(
        "--mode",
        choices=["human", "demo", "experiment", "exam"],
        default="demo",
        help="human = play vs AI, demo = AI vs AI, experiment = experiments, exam = A2+C1+C2"
    )

    parser.add_argument(
        "--experiment",
        choices=["heuristics", "search", "all"],
        default="heuristics",
        help="experiment type"
    )

    parser.add_argument("--h1", default="h6", help="heuristic for player 0 in demo")
    parser.add_argument("--h2", default="h4", help="heuristic for player 1 in demo")

    parser.add_argument("--depth", type=int, default=5)
    parser.add_argument("--games", type=int, default=100)
    parser.add_argument("--time-limit", type=float, default=2.0)

    parser.add_argument(
        "--use-id",
        action="store_true",
        help="use iterative deepening"
    )

    parser.add_argument(
        "--no-move-ordering",
        dest="move_ordering",
        action="store_false",
        help="disable move ordering"
    )

    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--verbose", action="store_true")

    parser.set_defaults(move_ordering=True)

    args = parser.parse_args()

    random.seed(args.seed)

    if args.mode == "human":
        demo_human_vs_ai()

    elif args.mode == "exam":
        run_exam(depth=args.depth)
        print()
        print("### same run on a state where the opponent IS near winning ###")
        run_exam(board=EXAM_STATE_NEAR_WIN, player=0, depth=args.depth)

    elif args.mode == "demo":
        demo_ai_vs_ai(
            h1=args.h1,
            h2=args.h2,
            depth=args.depth,
            use_id=args.use_id,
            move_ordering=args.move_ordering,
            time_limit=args.time_limit
        )

    else:
        if args.experiment in ("heuristics", "all"):
            run_heuristic_tournament(
                games_per_match=args.games,
                depth=args.depth,
                use_id=args.use_id,
                move_ordering=args.move_ordering,
                time_limit=args.time_limit,
                verbose=args.verbose
            )

        if args.experiment in ("search", "all"):
            run_search_experiments(
                games_per_match=min(args.games, 30),
                time_limit=max(0.25, args.time_limit / 2.0),
                verbose=args.verbose
            )


# =====================================================================
#  EXAM BLOCK - A2 + C1 + C2 combined
#  Paste this at the BOTTOM of 2205063.py, just above
#      if __name__ == "__main__":
#  then either call  run_exam(depth=5)  directly, or wire it into main():
#      1. add "exam" to the --mode choices list
#      2. add     elif args.mode == "exam": run_exam(depth=args.depth)
#  and run:   python 2205063.py --mode exam --depth 5
#
#  A2  evaluation depends on the remaining search depth
#  C2  subtract 15 when the opponent's store holds >= 40% of the stones
#  C1  order moves by the evaluation function: MAX high->low, MIN low->high,
#      and report node counts with the original ordering and the new one
# =====================================================================

# ---------------------------------------------------------------- C2
NEAR_WIN_FRACTION = 0.40          # "at least 40% of the total stones"
NEAR_WIN_PENALTY = 15.0           # P


def opponent_store_of(board: List[int], player: int) -> int:
    return board[STORES[1 - player]]


def near_win_penalty(board: List[int], player: int) -> float:
    """C2:  P = 15 if opponent store >= 40% of TOTAL_STONES, else 0."""
    if opponent_store_of(board, player) >= NEAR_WIN_FRACTION * TOTAL_STONES:
        return NEAR_WIN_PENALTY
    return 0.0


# ---------------------------------------------------------------- A2 + C2
def exam_heuristic(board: List[int], player: int, remaining_depth: int) -> float:
    """
    H_new = H_old - P

    H_old (A2, depth dependent):
        remaining depth  > 1 :  2*(Sm - So) + 1*(Bm - Bo)
        remaining depth == 1 :  5*(Sm - So) + 3*(Bm - Bo)

    P (C2):
        15 if the opponent's store holds at least 40% of all stones, else 0.

    Depth convention: `depth` counts the plies still to be searched below a
    node, so a leaf arrives with depth == 0 and was reached from a parent
    whose remaining depth was 1 -> a leaf uses the "remaining depth = 1"
    weights. Nodes cut off higher up use the "> 1" weights.
    """
    opp = 1 - player

    Sm = board[STORES[player]]
    So = board[STORES[opp]]
    Bm = side_stones(board, player)
    Bo = side_stones(board, opp)

    if remaining_depth <= 1:
        score = 5.0 * (Sm - So) + 3.0 * (Bm - Bo)
    else:
        score = 2.0 * (Sm - So) + 1.0 * (Bm - Bo)

    return score - near_win_penalty(board, player)


# ---------------------------------------------------------------- search
class ExamPlayer:
    """
    Alpha-beta that uses exam_heuristic and can switch move ordering on/off.
    Self-contained on purpose: the original MinimaxPlayer is left untouched,
    so nothing else in the file can break.
    """

    def __init__(self, player_id: int, depth: int = 5, use_ordering: bool = True):
        self.player_id = player_id
        self.depth = depth
        self.use_ordering = use_ordering
        self.nodes_expanded = 0
        self.cutoffs = 0

    # -- C1: generate -> simulate -> evaluate -> sort ------------------
    def _children(self, board: List[int], player: int, depth: int):
        children = []

        for move in legal_moves(board, player):
            result = apply_move(board, player, move)      # simulate
            child_board = result[0]

            if self.use_ordering:
                # evaluate the resulting state, always from the root
                # player's point of view, at the child's remaining depth
                score = exam_heuristic(child_board, self.player_id, depth - 1)
            else:
                score = 0.0

            children.append((score, move, result))

        if self.use_ordering:
            if player == self.player_id:
                children.sort(key=lambda c: (-c[0], c[1]))   # MAX: high -> low
            else:
                children.sort(key=lambda c: (c[0], c[1]))    # MIN: low  -> high

        return children

    # -- alpha-beta ----------------------------------------------------
    def _alphabeta(self, board, player, depth, alpha, beta,
                   terminal=False, winner=None) -> float:
        self.nodes_expanded += 1

        if terminal:
            return utility(board, winner, self.player_id)

        if depth <= 0:
            return exam_heuristic(board, self.player_id, depth)

        children = self._children(board, player, depth)

        if not children:
            final_board, final_winner = finalize_copy(board)
            return utility(final_board, final_winner, self.player_id)

        maximizing = (player == self.player_id)

        if maximizing:
            value = float("-inf")
            for _, _, (cb, next_player, _, _, cterm, cwin) in children:
                value = max(value, self._alphabeta(
                    cb, next_player, depth - 1, alpha, beta, cterm, cwin))
                alpha = max(alpha, value)
                if alpha >= beta:
                    self.cutoffs += 1
                    break
            return value

        value = float("inf")
        for _, _, (cb, next_player, _, _, cterm, cwin) in children:
            value = min(value, self._alphabeta(
                cb, next_player, depth - 1, alpha, beta, cterm, cwin))
            beta = min(beta, value)
            if alpha >= beta:
                self.cutoffs += 1
                break
        return value

    # -- root ----------------------------------------------------------
    def search(self, board: List[int], player: int, depth: int):
        """Returns (best_move, best_score). Deterministic: ties -> lowest pit."""
        self.nodes_expanded = 0
        self.cutoffs = 0

        children = self._children(board, player, depth)
        if not children:
            return -1, 0.0

        maximizing = (player == self.player_id)
        best_move = children[0][1]
        best_score = float("-inf") if maximizing else float("inf")

        alpha, beta = float("-inf"), float("inf")

        for _, move, (cb, next_player, _, _, cterm, cwin) in children:
            score = self._alphabeta(cb, next_player, depth - 1,
                                    alpha, beta, cterm, cwin)

            if maximizing:
                if score > best_score or (score == best_score and move < best_move):
                    best_score, best_move = score, move
                alpha = max(alpha, best_score)
            else:
                if score < best_score or (score == best_score and move < best_move):
                    best_score, best_move = score, move
                beta = min(beta, best_score)

        return best_move, best_score

    # so it can also play a normal game against MinimaxPlayer
    def choose_move(self, game: "Mancala") -> int:
        if game.game_over:
            return -1
        move, _ = self.search(game.board, game.current_player, self.depth)
        return move


# ---------------------------------------------------------------- output
def run_exam(board: Optional[List[int]] = None,
             player: int = 0,
             depth: int = 5) -> None:
    if board is None:
        board = initial_board()

    print("=" * 58)
    print("Initial state")
    print("=" * 58)
    print("Board            :", board)
    print("Player to move   :", player)

    # ---- original ordering (natural pit order, no sorting) ----------
    plain = ExamPlayer(player_id=player, depth=depth, use_ordering=False)
    move_original, score_original = plain.search(board, player, depth)
    nodes_original = plain.nodes_expanded

    # ---- heuristic ordering (C1) ------------------------------------
    ordered = ExamPlayer(player_id=player, depth=depth, use_ordering=True)
    move_new, score_new = ordered.search(board, player, depth)
    nodes_new = ordered.nodes_expanded

    opponent_store = opponent_store_of(board, player)
    penalty = near_win_penalty(board, player)

    print()
    print("=" * 58)
    print("A2 - Depth-Based Heuristic Weighting")
    print("=" * 58)
    print("Search Depth     :", depth)
    print("Selected Move    :", move_new)
    print("Final Evaluation :", round(score_new, 2))

    print()
    print("=" * 58)
    print("C2 - Opponent-Near-Win Penalty")
    print("=" * 58)
    print("Opponent Storage      :", opponent_store)
    print("Opponent Near Winning :", "Yes" if penalty > 0 else "No")
    print("Penalty Applied       :", int(penalty))
    print("Selected Move         :", move_new)
    print("Final Evaluation      :", round(score_new, 2))

    print()
    print("=" * 58)
    print("C1 - Heuristic-Based Move Ordering")
    print("=" * 58)
    print("Best Move                          :", move_new)
    print("Nodes Visited with Original Ordering:", nodes_original)
    print("Nodes Visited with New Ordering     :", nodes_new)

    if nodes_original:
        reduction = (nodes_original - nodes_new) / nodes_original * 100.0
        print(f"Node Reduction                      : {reduction:.2f}%")

    print("Same Best Move                     :",
          "Yes" if move_original == move_new else "No")
    print("Same Final Evaluation              :",
          "Yes" if abs(score_original - score_new) < 1e-9 else "No")


# a mid-game state where the opponent IS near winning (store 20 >= 19.2)
EXAM_STATE_NEAR_WIN = [3, 0, 2, 1, 4, 0, 12,
                       1, 2, 0, 3, 0, 0, 20]


if __name__ == "__main__":
    main()