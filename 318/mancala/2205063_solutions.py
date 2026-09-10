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
        self.nodes_expanded += 1

        if time.time() > self.deadline:
            raise TimeoutError

        if terminal:
            return utility(board, winner, self.player_id)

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
        choices=["human", "demo", "experiment", "solutions"],
        default="demo",
        help="human = play vs AI, demo = AI vs AI, experiment = experiments, solutions = exam Q&A"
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

    parser.add_argument(
        "--q",
        default="all",
        help="which exam question to run in --mode solutions (1..29 or all)"
    )

    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--verbose", action="store_true")

    parser.set_defaults(move_ordering=True)

    args = parser.parse_args()

    random.seed(args.seed)

    if args.mode == "human":
        demo_human_vs_ai()

    elif args.mode == "solutions":
        run_solution(args.q)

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


# #####################################################################
#
#   EXAM SOLUTIONS  -  every likely question, with a complete answer
#
#   Everything below is self-contained and reuses only the helpers that
#   already exist above:  STORES, PITS, TOTAL_STONES, HALF_STONES,
#   side_stones(), legal_moves(), apply_move(), finalize_copy(),
#   utility(), initial_board(), Mancala, run_experiment().
#
#   Run one question:     python 2205063_solutions.py --mode solutions --q 5
#   Run every question:   python 2205063_solutions.py --mode solutions --q all
#
#   In the real exam: copy the ONE question you were given (its heuristic
#   function + its qN() function) plus the SolutionSearch class, and
#   delete the rest.
#
# #####################################################################


# ---------------------------------------------------------------------
# shared feature extraction used by nearly every heuristic
# ---------------------------------------------------------------------
def features(board: List[int], player: int) -> Tuple[int, int, int, int]:
    """Return (Sm, So, Bm, Bo) for `player`.

    Sm = my store        So = opponent store
    Bm = stones in my six bins        Bo = stones in opponent's six bins
    """
    opponent = 1 - player
    return (
        board[STORES[player]],
        board[STORES[opponent]],
        side_stones(board, player),
        side_stones(board, opponent),
    )


def mobility(board: List[int], player: int) -> int:
    """Number of legal moves available to `player`."""
    return len(legal_moves(board, player))


def capture_opportunities(board: List[int], player: int) -> int:
    """Empty own pits whose opposite pit still holds stones."""
    count = 0
    for pit in PITS[player]:
        if board[pit] == 0 and board[12 - pit] > 0:
            count += 1
    return count


# ---------------------------------------------------------------------
# GENERIC SEARCH ENGINE
# ---------------------------------------------------------------------
# One class answers every search question on the sheets. Each question
# just plugs in a different evaluation function and flips a flag.
#
# eval_fn signature (all six arguments, ignore what you do not need):
#     eval_fn(board, player, remaining_depth,
#             last_player, last_extra, last_captured) -> float
#
# DEPTH CONVENTION: `depth` is the number of plies still to be searched
# BELOW the current node. The root is called with D and a leaf arrives
# with depth == 0, having been reached from a parent whose remaining
# depth was 1. So at a leaf, A2's "remaining depth = 1" branch applies.
# ---------------------------------------------------------------------
class SolutionSearch:

    def __init__(
        self,
        player_id: int,
        depth: int = 5,
        eval_fn=None,
        ordering: str = "none",          # "none" | "heuristic"
        use_pruning: bool = True,        # False -> plain minimax
        tie_break: str = "min",          # "min" | "random"
        verbose_ab: bool = False,        # print alpha/beta at every node
        time_limit: Optional[float] = None,
    ):
        self.player_id = player_id
        self.depth = depth
        self.eval_fn = eval_fn or eval_A2
        self.ordering = ordering
        self.use_pruning = use_pruning
        self.tie_break = tie_break
        self.verbose_ab = verbose_ab
        self.time_limit = time_limit

        self.nodes_expanded = 0
        self.cutoffs = 0
        self.leaf_evaluations = 0
        self.deadline = float("inf")
        self.timed_out = False

    # -- reset counters between runs ----------------------------------
    def reset(self) -> None:
        self.nodes_expanded = 0
        self.cutoffs = 0
        self.leaf_evaluations = 0
        self.timed_out = False

    # -- generate -> simulate -> evaluate -> sort ----------------------
    def children(self, board: List[int], player: int, depth: int):
        """Return [(order_score, move, apply_move_result), ...]."""
        out = []

        for move in legal_moves(board, player):
            result = apply_move(board, player, move)      # simulate

            if self.ordering == "heuristic":
                child_board, _, extra_turn, captured, _, _ = result
                # evaluate the resulting state with the SAME evaluation
                # function, always from the root player's perspective
                score = self.eval_fn(
                    child_board, self.player_id, depth - 1,
                    player, extra_turn, captured
                )
            else:
                score = 0.0

            out.append((score, move, result))

        if self.ordering == "heuristic":
            if player == self.player_id:
                out.sort(key=lambda c: (-c[0], c[1]))    # MAX: high -> low
            else:
                out.sort(key=lambda c: (c[0], c[1]))     # MIN: low  -> high

        return out

    # -- alpha-beta (or plain minimax when use_pruning is False) -------
    def alphabeta(
        self,
        board: List[int],
        player: int,
        depth: int,
        alpha: float,
        beta: float,
        last_player: Optional[int] = None,
        last_extra: bool = False,
        last_captured: int = 0,
        terminal: bool = False,
        winner: Optional[int] = None,
    ) -> float:

        self.nodes_expanded += 1

        if time.time() > self.deadline:
            raise TimeoutError

        if self.verbose_ab:
            a = "-inf" if alpha == float("-inf") else f"{alpha:.1f}"
            b = "+inf" if beta == float("inf") else f"{beta:.1f}"
            print(f"{'  ' * (self.depth - depth)}"
                  f"depth={depth} player={player} alpha={a} beta={b}")

        if terminal:
            return utility(board, winner, self.player_id)

        if depth <= 0:
            self.leaf_evaluations += 1
            return self.eval_fn(board, self.player_id, depth,
                                last_player, last_extra, last_captured)

        kids = self.children(board, player, depth)

        if not kids:
            final_board, final_winner = finalize_copy(board)
            return utility(final_board, final_winner, self.player_id)

        maximizing = (player == self.player_id)

        if maximizing:
            value = float("-inf")
            for _, _, (cb, nxt, extra, cap, cterm, cwin) in kids:
                value = max(value, self.alphabeta(
                    cb, nxt, depth - 1, alpha, beta,
                    player, extra, cap, cterm, cwin))
                alpha = max(alpha, value)
                if self.use_pruning and alpha >= beta:
                    self.cutoffs += 1
                    if self.verbose_ab:
                        print(f"{'  ' * (self.depth - depth)}PRUNED")
                    break
            return value

        value = float("inf")
        for _, _, (cb, nxt, extra, cap, cterm, cwin) in kids:
            value = min(value, self.alphabeta(
                cb, nxt, depth - 1, alpha, beta,
                player, extra, cap, cterm, cwin))
            beta = min(beta, value)
            if self.use_pruning and alpha >= beta:
                self.cutoffs += 1
                if self.verbose_ab:
                    print(f"{'  ' * (self.depth - depth)}PRUNED")
                break
        return value

    # -- root ---------------------------------------------------------
    def search(self, board: List[int], player: int,
               depth: Optional[int] = None) -> Tuple[int, float]:
        """Return (best_move, best_score)."""
        self.reset()
        depth = self.depth if depth is None else depth

        if self.time_limit:
            self.deadline = time.time() + self.time_limit
        else:
            self.deadline = float("inf")

        kids = self.children(board, player, depth)
        if not kids:
            return -1, 0.0

        maximizing = (player == self.player_id)
        best_score = float("-inf") if maximizing else float("inf")
        best_moves: List[int] = []

        alpha, beta = float("-inf"), float("inf")

        try:
            for _, move, (cb, nxt, extra, cap, cterm, cwin) in kids:
                score = self.alphabeta(
                    cb, nxt, depth - 1, alpha, beta,
                    player, extra, cap, cterm, cwin)

                better = score > best_score if maximizing else score < best_score

                if better:
                    best_score = score
                    best_moves = [move]
                elif score == best_score:
                    best_moves.append(move)

                if maximizing:
                    alpha = max(alpha, best_score)
                else:
                    beta = min(beta, best_score)

        except TimeoutError:
            self.timed_out = True
            if not best_moves:
                best_moves = [kids[0][1]]

        if self.tie_break == "random":
            best_move = random.choice(best_moves)
        else:
            best_move = min(best_moves)

        return best_move, best_score

    # -- iterative deepening ------------------------------------------
    def iterative_deepening(self, board: List[int], player: int,
                            time_limit: float = 1.0, max_depth: int = 30):
        """Return (best_move, best_score, deepest_completed_depth)."""
        deadline = time.time() + time_limit

        best_move = legal_moves(board, player)[0]
        best_score = 0.0
        deepest = 0
        total_nodes = 0

        for d in range(1, max_depth + 1):
            if time.time() >= deadline:
                break

            self.time_limit = None
            self.deadline = deadline

            try:
                self.reset()
                kids = self.children(board, player, d)
                maximizing = (player == self.player_id)
                score_best = float("-inf") if maximizing else float("inf")
                moves_best: List[int] = []
                alpha, beta = float("-inf"), float("inf")

                for _, move, (cb, nxt, extra, cap, cterm, cwin) in kids:
                    sc = self.alphabeta(cb, nxt, d - 1, alpha, beta,
                                        player, extra, cap, cterm, cwin)
                    better = sc > score_best if maximizing else sc < score_best
                    if better:
                        score_best, moves_best = sc, [move]
                    elif sc == score_best:
                        moves_best.append(move)
                    if maximizing:
                        alpha = max(alpha, score_best)
                    else:
                        beta = min(beta, score_best)

                best_move = min(moves_best)
                best_score = score_best
                deepest = d
                total_nodes += self.nodes_expanded

            except TimeoutError:
                self.timed_out = True
                break

        self.nodes_expanded = total_nodes
        return best_move, best_score, deepest

    # -- lets this class play a whole game if asked --------------------
    def choose_move(self, game: "Mancala") -> int:
        if game.game_over:
            return -1
        move, _ = self.search(game.board, game.current_player, self.depth)
        return move


# ---------------------------------------------------------------------
# test positions
# ---------------------------------------------------------------------
# a mid-game board where the OPPONENT of player 0 is near winning
# (store 20, and 20 >= 0.40 * 48 = 19.2).  Total stones = 48.
STATE_OPPONENT_NEAR_WIN = [3, 0, 2, 1, 4, 0, 12,
                           1, 2, 0, 3, 0, 0, 20]

# a mid-game board where PLAYER 0 is near winning (store 21)
STATE_I_AM_NEAR_WIN = [2, 1, 0, 3, 0, 1, 21,
                       0, 2, 1, 0, 3, 0, 14]

# a quiet mid-game board, nobody near winning
STATE_MIDGAME = [5, 0, 3, 2, 1, 4, 6,
                 2, 6, 1, 0, 4, 5, 9]


def show(board: List[int], player: int) -> None:
    top = " ".join(f"{board[i]:2d}" for i in range(12, 6, -1))
    bot = " ".join(f"{board[i]:2d}" for i in range(0, 6))
    print(f"        {top}")
    print(f"   {board[P1_STORE]:2d}                    {board[P0_STORE]:2d}")
    print(f"        {bot}")
    print(f"Player {player} to move   (total stones = {sum(board)})")


def banner(text: str) -> None:
    print()
    print("=" * 66)
    print(text)
    print("=" * 66)


# #####################################################################
#  PART A  -  EVALUATION FUNCTION QUESTIONS
# #####################################################################

# ---------------------------------------------------------------------
# Q1  (this is the real Section A2)
#
#   "Modify your Minimax or Alpha-Beta implementation so that the
#    evaluation heuristic changes according to the remaining search
#    depth.
#        remaining depth > 1 :  H = 2(Sm - So) + (Bm - Bo)
#        remaining depth = 1 :  H = 5(Sm - So) + 3(Bm - Bo)
#    Print the search depth, selected move, and final evaluation value."
# ---------------------------------------------------------------------
def eval_A2(board, player, remaining_depth,
            last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)

    if remaining_depth <= 1:                       # deepest level searched
        return 5.0 * (Sm - So) + 3.0 * (Bm - Bo)

    return 2.0 * (Sm - So) + 1.0 * (Bm - Bo)


def q1(board=None, player=0, depth=5) -> None:
    banner("Q1 / Section A2  -  Depth-Based Heuristic Weighting")
    board = board or initial_board()
    show(board, player)

    engine = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_A2)
    move, score = engine.search(board, player)

    print()
    print("Search Depth     :", depth)
    print("Selected Move    :", move)
    print("Final Evaluation :", round(score, 2))


# ---------------------------------------------------------------------
# Q2  "Modify the evaluation function so that the heuristic is only the
#      difference between the two stores.  H = Sm - So"
# ---------------------------------------------------------------------
def eval_store_only(board, player, remaining_depth,
                    last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, _, _ = features(board, player)
    return float(Sm - So)


def q2(board=None, player=0, depth=5) -> None:
    banner("Q2  -  Storage Difference Heuristic:  H = Sm - So")
    board = board or initial_board()

    engine = SolutionSearch(player_id=player, depth=depth,
                            eval_fn=eval_store_only)
    move, score = engine.search(board, player)

    print("Search Depth     :", depth)
    print("Selected Move    :", move)
    print("Final Evaluation :", round(score, 2))


# ---------------------------------------------------------------------
# Q3  "Define the evaluation as  H = 3(Sm - So) + 2(Bm - Bo)."
#     (any fixed-weight variant is the same three lines - just change
#      the two numbers)
# ---------------------------------------------------------------------
def eval_weighted(board, player, remaining_depth,
                  last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)
    return 3.0 * (Sm - So) + 2.0 * (Bm - Bo)


def q3(board=None, player=0, depth=5) -> None:
    banner("Q3  -  Weighted Heuristic:  H = 3(Sm - So) + 2(Bm - Bo)")
    board = board or initial_board()

    engine = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_weighted)
    move, score = engine.search(board, player)

    Sm, So, Bm, Bo = features(board, player)
    print("My Storage         :", Sm)
    print("Opponent Storage   :", So)
    print("My Bin Stones      :", Bm)
    print("Opponent Bin Stones:", Bo)
    print("Search Depth       :", depth)
    print("Selected Move      :", move)
    print("Final Evaluation   :", round(score, 2))


# ---------------------------------------------------------------------
# Q4  "Modify the heuristic so that a player receives +20 if their
#      storage contains at least 50% of the total stones."
#      50% of 48 = 24, so the test is  Sm >= 24.
# ---------------------------------------------------------------------
def eval_winning_bonus(board, player, remaining_depth,
                       last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)
    score = float(Sm - So)

    if Sm >= 0.50 * TOTAL_STONES:
        score += 20.0
    if So >= 0.50 * TOTAL_STONES:
        score -= 20.0

    return score


def q4(board=None, player=0, depth=5) -> None:
    banner("Q4  -  Winning-Position Bonus (+20 at >= 50% of all stones)")
    board = board if board is not None else STATE_I_AM_NEAR_WIN
    show(board, player)

    engine = SolutionSearch(player_id=player, depth=depth,
                            eval_fn=eval_winning_bonus)
    move, score = engine.search(board, player)

    Sm, So, _, _ = features(board, player)
    print()
    print("Threshold (50% of", TOTAL_STONES, "):", 0.50 * TOTAL_STONES)
    print("My Storage       :", Sm, "->", "bonus" if Sm >= 24 else "no bonus")
    print("Selected Move    :", move)
    print("Final Evaluation :", round(score, 2))


# ---------------------------------------------------------------------
# Q5  (this is the real Section C2)
#
#   "Modify your existing heuristic so that the AI becomes more
#    defensive when the opponent is close to winning.
#        H_new = H_old - P
#        P = 15 if the opponent's storage contains at least 40% of the
#            total stones, otherwise P = 0.
#    Print: Opponent Storage, Opponent Near Winning Yes/No,
#           Penalty Applied, Selected Move, Final Evaluation."
#
#   40% of 48 = 19.2, so "at least 40%" means a store of 20 or more.
# ---------------------------------------------------------------------
NEAR_WIN_FRACTION = 0.40
NEAR_WIN_PENALTY = 15.0


def near_win_penalty(board: List[int], player: int) -> float:
    """P = 15 when the opponent's store holds >= 40% of all stones."""
    opponent_store = board[STORES[1 - player]]
    if opponent_store >= NEAR_WIN_FRACTION * TOTAL_STONES:
        return NEAR_WIN_PENALTY
    return 0.0


def eval_C2(board, player, remaining_depth,
            last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)

    h_old = 2.0 * (Sm - So) + 1.0 * (Bm - Bo)     # your existing heuristic
    return h_old - near_win_penalty(board, player)


def q5(board=None, player=0, depth=5) -> None:
    banner("Q5 / Section C2  -  Opponent-Near-Win Penalty")
    board = board if board is not None else STATE_OPPONENT_NEAR_WIN
    show(board, player)

    engine = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_C2)
    move, score = engine.search(board, player)

    opponent_store = board[STORES[1 - player]]
    penalty = near_win_penalty(board, player)

    print()
    print("Opponent Storage      :", opponent_store)
    print("Opponent Near Winning :", "Yes" if penalty > 0 else "No")
    print("Penalty Applied       :", int(penalty))
    print("Selected Move         :", move)
    print("Final Evaluation      :", round(score, 2))


# ---------------------------------------------------------------------
# Q6  "If the current player's storage contains at least 40% of the
#      total stones, add a bonus of 15."
# ---------------------------------------------------------------------
def eval_own_near_win_bonus(board, player, remaining_depth,
                            last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)
    score = 2.0 * (Sm - So) + 1.0 * (Bm - Bo)

    if Sm >= NEAR_WIN_FRACTION * TOTAL_STONES:
        score += 15.0

    return score


def q6(board=None, player=0, depth=5) -> None:
    banner("Q6  -  Own-Near-Win Bonus (+15 at >= 40% of all stones)")
    board = board if board is not None else STATE_I_AM_NEAR_WIN
    show(board, player)

    engine = SolutionSearch(player_id=player, depth=depth,
                            eval_fn=eval_own_near_win_bonus)
    move, score = engine.search(board, player)

    Sm, _, _, _ = features(board, player)
    print()
    print("My Storage       :", Sm)
    print("I Am Near Winning:", "Yes" if Sm >= 0.40 * TOTAL_STONES else "No")
    print("Bonus Applied    :", 15 if Sm >= 0.40 * TOTAL_STONES else 0)
    print("Selected Move    :", move)
    print("Final Evaluation :", round(score, 2))


# ---------------------------------------------------------------------
# Q7  "Add +15 when the current player is near winning and -15 when the
#      opponent is near winning."
# ---------------------------------------------------------------------
def eval_defensive(board, player, remaining_depth,
                   last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)
    score = 2.0 * (Sm - So) + 1.0 * (Bm - Bo)

    if Sm >= NEAR_WIN_FRACTION * TOTAL_STONES:
        score += 15.0
    if So >= NEAR_WIN_FRACTION * TOTAL_STONES:
        score -= 15.0

    return score


def q7(board=None, player=0, depth=5) -> None:
    banner("Q7  -  Combined Own Bonus (+15) and Opponent Penalty (-15)")
    board = board if board is not None else STATE_OPPONENT_NEAR_WIN
    show(board, player)

    engine = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_defensive)
    move, score = engine.search(board, player)

    Sm, So, _, _ = features(board, player)
    print()
    print("My Storage            :", Sm,
          "->", "+15" if Sm >= 0.40 * TOTAL_STONES else "+0")
    print("Opponent Storage      :", So,
          "->", "-15" if So >= 0.40 * TOTAL_STONES else "-0")
    print("Selected Move         :", move)
    print("Final Evaluation      :", round(score, 2))


# ---------------------------------------------------------------------
# Q8  "Give a bonus of +2 for each legal move available to the current
#      player and -2 for each legal move available to the opponent."
# ---------------------------------------------------------------------
def eval_mobility(board, player, remaining_depth,
                  last_player=None, last_extra=False, last_captured=0) -> float:
    my_moves = mobility(board, player)
    opp_moves = mobility(board, 1 - player)
    return 2.0 * (my_moves - opp_moves)


def q8(board=None, player=0, depth=5) -> None:
    banner("Q8  -  Mobility Heuristic:  H = 2(Mm - Mo)")
    board = board if board is not None else STATE_MIDGAME

    engine = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_mobility)
    move, score = engine.search(board, player)

    print("My Legal Moves      :", mobility(board, player))
    print("Opponent Legal Moves:", mobility(board, 1 - player))
    print("Selected Move       :", move)
    print("Final Evaluation    :", round(score, 2))


# ---------------------------------------------------------------------
# Q9  "H = 3(Sm - So) + 2(Mm - Mo)"   (storage + mobility)
# ---------------------------------------------------------------------
def eval_store_mobility(board, player, remaining_depth,
                        last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, _, _ = features(board, player)
    my_moves = mobility(board, player)
    opp_moves = mobility(board, 1 - player)
    return 3.0 * (Sm - So) + 2.0 * (my_moves - opp_moves)


def q9(board=None, player=0, depth=5) -> None:
    banner("Q9  -  Storage + Mobility:  H = 3(Sm - So) + 2(Mm - Mo)")
    board = board if board is not None else STATE_MIDGAME

    engine = SolutionSearch(player_id=player, depth=depth,
                            eval_fn=eval_store_mobility)
    move, score = engine.search(board, player)

    print("Selected Move    :", move)
    print("Final Evaluation :", round(score, 2))


# ---------------------------------------------------------------------
# Q10 "Give +3 for every possible capture available to the current
#      player and -3 for every capture available to the opponent."
#      (second half: combine it with mobility)
# ---------------------------------------------------------------------
def eval_capture_potential(board, player, remaining_depth,
                           last_player=None, last_extra=False, last_captured=0) -> float:
    mine = capture_opportunities(board, player)
    theirs = capture_opportunities(board, 1 - player)
    return 3.0 * (mine - theirs)


def eval_capture_and_mobility(board, player, remaining_depth,
                              last_player=None, last_extra=False, last_captured=0) -> float:
    mine = capture_opportunities(board, player)
    theirs = capture_opportunities(board, 1 - player)
    my_moves = mobility(board, player)
    opp_moves = mobility(board, 1 - player)
    return 3.0 * (mine - theirs) + 2.0 * (my_moves - opp_moves)


def q10(board=None, player=0, depth=5) -> None:
    banner("Q10 -  Capture Potential (+/-3), then combined with mobility")
    board = board if board is not None else STATE_MIDGAME

    e1 = SolutionSearch(player_id=player, depth=depth,
                        eval_fn=eval_capture_potential)
    m1, s1 = e1.search(board, player)

    e2 = SolutionSearch(player_id=player, depth=depth,
                        eval_fn=eval_capture_and_mobility)
    m2, s2 = e2.search(board, player)

    print("My Capture Chances      :", capture_opportunities(board, player))
    print("Opponent Capture Chances:", capture_opportunities(board, 1 - player))
    print()
    print("Capture only     -> Move:", m1, "| Evaluation:", round(s1, 2))
    print("Capture+Mobility -> Move:", m2, "| Evaluation:", round(s2, 2))


# ---------------------------------------------------------------------
# Q11 "Add +10 for an extra turn and +5 for every captured stone."
#
#     The sign matters: the bonus belongs to whoever MADE the move. If
#     the opponent earned the extra turn or the capture, it must HURT
#     the player being evaluated.
# ---------------------------------------------------------------------
def eval_extra_and_capture(board, player, remaining_depth,
                           last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)
    score = 2.0 * (Sm - So) + 1.0 * (Bm - Bo)

    if last_player is not None:
        sign = 1.0 if last_player == player else -1.0

        if last_extra:
            score += sign * 10.0

        score += sign * 5.0 * last_captured

    return score


def q11(board=None, player=0, depth=5) -> None:
    banner("Q11 -  Extra-Turn Bonus (+10) and Capture Bonus (+5 per stone)")
    board = board or initial_board()

    engine = SolutionSearch(player_id=player, depth=depth,
                            eval_fn=eval_extra_and_capture)
    move, score = engine.search(board, player)

    print("Selected Move    :", move)
    print("Final Evaluation :", round(score, 2))
    print()
    print("Immediate effect of each legal move:")
    for m in legal_moves(board, player):
        _, next_player, extra, captured, _, _ = apply_move(board, player, m)
        print(f"  pit {m}: extra turn = {'Yes' if extra else 'No':3s} | "
              f"captured = {captured} | next player = {next_player}")


# ---------------------------------------------------------------------
# Q12 "Return +100000 for a win, -100000 for a loss, 0 for a draw, and
#      treat a store holding more than half the stones as a win."
#      More than half of 48 is 25 or more.
# ---------------------------------------------------------------------
def eval_terminal(board, player, remaining_depth,
                  last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)

    if Sm > TOTAL_STONES / 2:
        return 100000.0
    if So > TOTAL_STONES / 2:
        return -100000.0

    if is_terminal_board(board):
        if Sm > So:
            return 100000.0
        if So > Sm:
            return -100000.0
        return 0.0

    return 2.0 * (Sm - So) + 1.0 * (Bm - Bo)


def q12(board=None, player=0, depth=5) -> None:
    banner("Q12 -  Terminal Evaluation: +100000 win / -100000 loss / 0 draw")
    board = board if board is not None else STATE_I_AM_NEAR_WIN
    show(board, player)

    engine = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_terminal)
    move, score = engine.search(board, player)

    print()
    print("Winning threshold: more than", TOTAL_STONES / 2, "stones in a store")
    print("Selected Move    :", move)
    print("Final Evaluation :", round(score, 2))


# #####################################################################
#  PART B  -  SEARCH QUESTIONS
# #####################################################################

# ---------------------------------------------------------------------
# Q13 (this is the real Section C1)
#
#   "Modify Alpha-Beta so that valid moves are searched in a
#    heuristic-based order.  For a maximizing player: generate all
#    valid moves, simulate each move, evaluate the resulting state with
#    your existing heuristic, sort from highest to lowest, search in
#    that order.  For a minimizing player: lowest to highest.
#    Count the nodes visited with the original ordering and with the
#    new ordering.  Print Best Move, Nodes Visited with Original
#    Ordering, Nodes Visited with New Ordering.
#    The same search depth and evaluation function must be used in
#    both cases."
# ---------------------------------------------------------------------
def q13(board=None, player=0, depth=5, eval_fn=None) -> None:
    banner("Q13 / Section C1  -  Heuristic-Based Move Ordering")
    board = board or initial_board()
    eval_fn = eval_fn or eval_A2

    # same depth, same evaluation function, only the ordering differs
    plain = SolutionSearch(player_id=player, depth=depth,
                           eval_fn=eval_fn, ordering="none")
    move_original, score_original = plain.search(board, player)

    ordered = SolutionSearch(player_id=player, depth=depth,
                             eval_fn=eval_fn, ordering="heuristic")
    move_new, score_new = ordered.search(board, player)

    print("Search Depth                        :", depth)
    print("Best Move                           :", move_new)
    print("Nodes Visited with Original Ordering:", plain.nodes_expanded)
    print("Nodes Visited with New Ordering     :", ordered.nodes_expanded)
    print()
    print("Evaluation (original ordering)      :", round(score_original, 2))
    print("Evaluation (new ordering)           :", round(score_new, 2))
    print("Same Best Move                      :",
          "Yes" if move_original == move_new else "No")


# ---------------------------------------------------------------------
# Q14 "Calculate the percentage reduction in nodes obtained by
#      heuristic move ordering, and report whether the selected move
#      changed."
# ---------------------------------------------------------------------
def q14(board=None, player=0, depth=5) -> None:
    banner("Q14 -  Node Reduction from Move Ordering")
    board = board or initial_board()

    plain = SolutionSearch(player_id=player, depth=depth,
                           eval_fn=eval_A2, ordering="none")
    move_original, score_original = plain.search(board, player)

    ordered = SolutionSearch(player_id=player, depth=depth,
                             eval_fn=eval_A2, ordering="heuristic")
    move_new, score_new = ordered.search(board, player)

    reduction = ((plain.nodes_expanded - ordered.nodes_expanded)
                 / plain.nodes_expanded * 100.0)

    print("Original Best Move :", move_original)
    print("New Best Move      :", move_new)
    print("Same Best Move     :", "Yes" if move_original == move_new else "No")
    print("Nodes (original)   :", plain.nodes_expanded)
    print("Nodes (new)        :", ordered.nodes_expanded)
    print(f"Node Reduction     : {reduction:.2f}%")
    print()
    print("Note: ordering changes how many nodes are visited, not the")
    print("minimax value. Both evaluations above are",
          round(score_original, 2), "and", round(score_new, 2))


# ---------------------------------------------------------------------
# Q15 "Implement ordinary Minimax without pruning and compare the
#      number of nodes with Alpha-Beta."
# ---------------------------------------------------------------------
def q15(board=None, player=0, depth=4) -> None:
    banner("Q15 -  Plain Minimax vs Alpha-Beta (node counts)")
    board = board or initial_board()

    mm = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_A2,
                        ordering="none", use_pruning=False)
    move_mm, score_mm = mm.search(board, player)

    ab = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_A2,
                        ordering="none", use_pruning=True)
    move_ab, score_ab = ab.search(board, player)

    abo = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_A2,
                         ordering="heuristic", use_pruning=True)
    move_abo, score_abo = abo.search(board, player)

    print("Search Depth                    :", depth)
    print("Minimax nodes                   :", mm.nodes_expanded)
    print("Alpha-Beta nodes                :", ab.nodes_expanded)
    print("Alpha-Beta + ordering nodes     :", abo.nodes_expanded)
    print()
    print("Minimax move / value            :", move_mm, "/", round(score_mm, 2))
    print("Alpha-Beta move / value         :", move_ab, "/", round(score_ab, 2))
    print("Alpha-Beta+ordering move / value:", move_abo, "/", round(score_abo, 2))
    print()
    print("All three return the same minimax value; only the node")
    print("counts differ, and Alpha-Beta nodes <= Minimax nodes.")
    print("If the printed moves differ, several moves share that same")
    print("optimal value and pruning simply reached a different one.")


# ---------------------------------------------------------------------
# Q16 "Count the number of pruned branches (alpha-beta cut-offs)."
# ---------------------------------------------------------------------
def q16(board=None, player=0, depth=5) -> None:
    banner("Q16 -  Counting Alpha-Beta Cut-Offs")
    board = board or initial_board()

    plain = SolutionSearch(player_id=player, depth=depth,
                           eval_fn=eval_A2, ordering="none")
    plain.search(board, player)

    ordered = SolutionSearch(player_id=player, depth=depth,
                             eval_fn=eval_A2, ordering="heuristic")
    ordered.search(board, player)

    print("Original ordering -> nodes:", plain.nodes_expanded,
          "| cut-offs:", plain.cutoffs,
          "| leaf evaluations:", plain.leaf_evaluations)
    print("New ordering      -> nodes:", ordered.nodes_expanded,
          "| cut-offs:", ordered.cutoffs,
          "| leaf evaluations:", ordered.leaf_evaluations)


# ---------------------------------------------------------------------
# Q17 "Modify Alpha-Beta to display the alpha and beta values at each
#      node, and print PRUNED when a branch is cut off."
#      Use a small depth or the output is unreadable.
# ---------------------------------------------------------------------
def q17(board=None, player=0, depth=2) -> None:
    banner("Q17 -  Printing Alpha and Beta at Every Node")
    board = board or initial_board()

    engine = SolutionSearch(player_id=player, depth=depth,
                            eval_fn=eval_A2, ordering="none",
                            verbose_ab=True)
    move, score = engine.search(board, player)

    print()
    print("Selected Move    :", move)
    print("Final Evaluation :", round(score, 2))
    print("Nodes Visited    :", engine.nodes_expanded)
    print("Cut-offs         :", engine.cutoffs)


# ---------------------------------------------------------------------
# Q18 "Instead of searching directly at depth D, search depth 1, 2, 3,
#      ... until the time limit, and print the deepest fully completed
#      depth."
# ---------------------------------------------------------------------
def q18(board=None, player=0, time_limit=1.0) -> None:
    banner("Q18 -  Iterative Deepening and Deepest Completed Depth")
    board = board or initial_board()

    engine = SolutionSearch(player_id=player, eval_fn=eval_A2,
                            ordering="heuristic")

    start = time.time()
    move, score, deepest = engine.iterative_deepening(
        board, player, time_limit=time_limit)
    elapsed = time.time() - start

    print("Time Limit              :", time_limit, "s")
    print("Deepest Completed Depth :", deepest)
    print("Selected Move           :", move)
    print("Final Evaluation        :", round(score, 2))
    print("Total Nodes Visited     :", engine.nodes_expanded)
    print(f"Elapsed                 : {elapsed:.3f} s")


# ---------------------------------------------------------------------
# Q19 "Stop the search after a fixed time and report whether the search
#      completed or timed out."
# ---------------------------------------------------------------------
def q19(board=None, player=0) -> None:
    banner("Q19 -  Time-Limited Search: completed or timed out")
    board = board or initial_board()

    #            depth, time limit
    settings = [(5, 5.00),          # easily finishes
                (14, 0.30)]         # cannot finish in time

    for depth, limit in settings:
        engine = SolutionSearch(player_id=player, depth=depth,
                                eval_fn=eval_A2, ordering="heuristic",
                                time_limit=limit)
        start = time.time()
        move, score = engine.search(board, player)
        elapsed = time.time() - start

        status = "Search Timed Out" if engine.timed_out else "Search Completed"

        if score in (float("inf"), float("-inf")):
            shown = "n/a"          # timed out before any root move finished
        else:
            shown = str(round(score, 2))

        print(f"depth {depth:<2d} limit {limit:>5.2f}s -> {status:16s} | "
              f"move {move} | evaluation {shown:>8s} | "
              f"nodes {engine.nodes_expanded:>7d} | {elapsed:.3f}s")

    print()
    print("On a timeout the search returns the best move found so far,")
    print("which is why iterative deepening is the safer way to use a")
    print("time limit: every completed depth leaves a usable answer.")


# ---------------------------------------------------------------------
# Q20 "Search at depth 3 in the early game and depth 5 when the number
#      of remaining stones on the board is low."
# ---------------------------------------------------------------------
def choose_depth(board: List[int]) -> int:
    """Stones still in play, i.e. not yet in either store."""
    remaining = side_stones(board, 0) + side_stones(board, 1)

    if remaining > 30:
        return 3
    return 5


def q20(board=None, player=0) -> None:
    banner("Q20 -  Dynamic Search Depth from the Remaining Stones")

    for state, label in ((initial_board(), "opening"),
                         (STATE_MIDGAME, "midgame"),
                         (STATE_OPPONENT_NEAR_WIN, "endgame")):
        remaining = side_stones(state, 0) + side_stones(state, 1)
        depth = choose_depth(state)

        engine = SolutionSearch(player_id=player, depth=depth,
                                eval_fn=eval_A2, ordering="heuristic")
        move, score = engine.search(state, player)

        print(f"{label:8s} | stones in play {remaining:2d} | depth {depth} "
              f"| move {move} | evaluation {round(score, 2):>8} "
              f"| nodes {engine.nodes_expanded}")


# ---------------------------------------------------------------------
# Q21 "If multiple moves have the same evaluation, select the smallest
#      pit index."   (and the opposite: pick randomly among them)
# ---------------------------------------------------------------------
def q21(board=None, player=0, depth=1) -> None:
    banner("Q21 -  Tie-Breaking Between Equally Valued Moves")
    board = board or initial_board()

    # show the value of every root move so the tie is visible
    print("Value of each legal move (H = Sm - So, depth", depth, "):")
    for move in legal_moves(board, player):
        child, _, _, _, _, _ = apply_move(board, player, move)
        print(f"  pit {move}: {eval_store_only(child, player, 0):.1f}")

    deterministic = SolutionSearch(player_id=player, depth=depth,
                                   eval_fn=eval_store_only, tie_break="min")
    move_min, score_min = deterministic.search(board, player)

    print()
    print("Deterministic (smallest pit index):")
    print("  Selected Move   :", move_min)
    print("  Final Evaluation:", round(score_min, 2))
    print("  Five repeat runs:",
          [deterministic.search(board, player)[0] for _ in range(5)])

    randomised = SolutionSearch(player_id=player, depth=depth,
                                eval_fn=eval_store_only, tie_break="random")
    picks = [randomised.search(board, player)[0] for _ in range(5)]

    print()
    print("Random tie-breaking, five runs   :", picks)
    print("Use the deterministic version in an exam so the move you")
    print("print matches the move you explain.")


# #####################################################################
#  PART C  -  BOARD / MOVE SIMULATION QUESTIONS
# #####################################################################

# ---------------------------------------------------------------------
# Q22 "Print the resulting board after every possible move, together
#      with whether an extra turn was earned, how many stones were
#      captured, and who moves next."
#      (This is also step 1 and 2 of C1.)
# ---------------------------------------------------------------------
def q22(board=None, player=0) -> None:
    banner("Q22 -  Simulate Every Legal Move")
    board = board if board is not None else STATE_MIDGAME
    show(board, player)

    print()
    print("Legal Moves:", legal_moves(board, player))
    print()

    for move in legal_moves(board, player):
        child, next_player, extra, captured, over, winner = apply_move(
            board, player, move)

        print("Move                :", move)
        print("  Resulting Board   :", child)
        print("  Extra Turn        :", "Yes" if extra else "No")
        print("  Captured Stones   :", captured)
        print("  Next Player       :", next_player)
        print("  Game Over         :", "Yes" if over else "No")
        print("  Heuristic Value   :",
              round(eval_A2(child, player, 1), 2))
        print()


# #####################################################################
#  PART D  -  EXPERIMENT QUESTIONS
# #####################################################################

# ---------------------------------------------------------------------
# Q23 "Compare two heuristics over N games and print wins, draws and
#      the win rate."
#      Uses the run_experiment() harness already in this file, which
#      alternates sides so the first-move advantage cancels out.
# ---------------------------------------------------------------------
def q23(games=20, depth=4) -> None:
    banner(f"Q23 -  h4 vs h6 over {games} games at depth {depth}")

    result = run_experiment(
        heuristic_a="h4",
        heuristic_b="h6",
        depth_a=depth,
        depth_b=depth,
        games=games,
    )

    print("h4 wins  :", result["wins_a"])
    print("h6 wins  :", result["wins_b"])
    print("Draws    :", result["draws"])
    print(f"h4 win rate: {result['wins_a'] / result['games'] * 100:.2f}%")
    print(f"h6 win rate: {result['wins_b'] / result['games'] * 100:.2f}%")
    print(f"Average nodes per game: {result['avg_nodes']:.0f}")


# ---------------------------------------------------------------------
# Q24 "Compare the same heuristic at depth 3 against depth 5."
#      Same heuristic on both sides, so this measures search depth and
#      not heuristic quality.
# ---------------------------------------------------------------------
def q24(games=20) -> None:
    banner(f"Q24 -  h4 at depth 3 vs h4 at depth 5 over {games} games")

    result = run_experiment(
        heuristic_a="h4", heuristic_b="h4",
        depth_a=3, depth_b=5,
        games=games,
    )

    print("depth 3 wins:", result["wins_a"])
    print("depth 5 wins:", result["wins_b"])
    print("Draws       :", result["draws"])
    print(f"depth 5 win rate: {result['wins_b'] / result['games'] * 100:.2f}%")


# ---------------------------------------------------------------------
# Q25 "Compare Alpha-Beta with move ordering off against move ordering
#      on, over N games."
# ---------------------------------------------------------------------
def q25(games=20, depth=4) -> None:
    banner(f"Q25 -  No move ordering vs move ordering, {games} games")

    result = run_experiment(
        heuristic_a="h4", heuristic_b="h4",
        depth_a=depth, depth_b=depth,
        move_ordering_a=False,
        move_ordering_b=True,
        games=games,
    )

    print("no ordering wins  :", result["wins_a"])
    print("with ordering wins:", result["wins_b"])
    print("Draws             :", result["draws"])
    print(f"Average nodes per game: {result['avg_nodes']:.0f}")
    print()
    print("Careful: run_experiment() reads nodes_expanded AFTER the game,")
    print("and MinimaxPlayer resets that counter on every choose_move(),")
    print("so this figure is the last move only, not the whole game.")
    print("Q13/Q14 are the correct place to compare node counts.")
    print()
    print("Both sides play the same heuristic at the same depth, so the")
    print("result should be near even. Ordering buys speed, not strength.")


# #####################################################################
#  PART E  -  COMBINED QUESTIONS  (the hard variants)
# #####################################################################

# ---------------------------------------------------------------------
# Q26  A2 + C2
#
#   "Use the depth-dependent heuristic from A2 and additionally
#    subtract 15 when the opponent's storage holds at least 40% of the
#    total stones."
# ---------------------------------------------------------------------
def eval_A2_C2(board, player, remaining_depth,
               last_player=None, last_extra=False, last_captured=0) -> float:
    Sm, So, Bm, Bo = features(board, player)

    if remaining_depth <= 1:
        score = 5.0 * (Sm - So) + 3.0 * (Bm - Bo)
    else:
        score = 2.0 * (Sm - So) + 1.0 * (Bm - Bo)

    return score - near_win_penalty(board, player)


def q26(board=None, player=0, depth=5) -> None:
    banner("Q26 -  A2 + C2: depth-based weights with near-win penalty")
    board = board if board is not None else STATE_OPPONENT_NEAR_WIN
    show(board, player)

    engine = SolutionSearch(player_id=player, depth=depth, eval_fn=eval_A2_C2)
    move, score = engine.search(board, player)

    penalty = near_win_penalty(board, player)

    print()
    print("Search Depth          :", depth)
    print("Opponent Storage      :", board[STORES[1 - player]])
    print("Opponent Near Winning :", "Yes" if penalty > 0 else "No")
    print("Penalty Applied       :", int(penalty))
    print("Selected Move         :", move)
    print("Final Evaluation      :", round(score, 2))


# ---------------------------------------------------------------------
# Q27  A2 + C1
#
#   "Use the depth-dependent heuristic from A2 to order moves in
#    Alpha-Beta, and report the node counts."
# ---------------------------------------------------------------------
def q27(board=None, player=0, depth=5) -> None:
    print()
    print("Q27 -  A2 + C1: the depth-based A2 heuristic is what orders")
    print("       the moves AND what evaluates the leaves.")
    q13(board=board, player=player, depth=depth, eval_fn=eval_A2)


# ---------------------------------------------------------------------
# Q28  C1 + C2
#
#   "Use the C2 defensive heuristic to order moves in Alpha-Beta."
# ---------------------------------------------------------------------
def q28(board=None, player=0, depth=5) -> None:
    print()
    print("Q28 -  C1 + C2: the defensive C2 heuristic is what orders")
    print("       the moves AND what evaluates the leaves.")
    board = board if board is not None else STATE_OPPONENT_NEAR_WIN
    q13(board=board, player=player, depth=depth, eval_fn=eval_C2)


# ---------------------------------------------------------------------
# Q29  A2 + C1 + C2   (the full combination)
#
#   "Implement depth-dependent evaluation, an opponent-near-win
#    penalty, and heuristic move ordering. Print the search depth,
#    opponent storage, whether the opponent is near winning, the
#    penalty, the selected move, the final evaluation, and the node
#    counts under both orderings."
# ---------------------------------------------------------------------
def q29(board=None, player=0, depth=5) -> None:
    banner("Q29 -  A2 + C1 + C2 combined")
    board = board if board is not None else STATE_OPPONENT_NEAR_WIN
    show(board, player)

    plain = SolutionSearch(player_id=player, depth=depth,
                           eval_fn=eval_A2_C2, ordering="none")
    move_original, score_original = plain.search(board, player)

    ordered = SolutionSearch(player_id=player, depth=depth,
                             eval_fn=eval_A2_C2, ordering="heuristic")
    move_new, score_new = ordered.search(board, player)

    penalty = near_win_penalty(board, player)
    reduction = ((plain.nodes_expanded - ordered.nodes_expanded)
                 / plain.nodes_expanded * 100.0)

    print()
    print("Search Depth                        :", depth)
    print("Opponent Storage                    :", board[STORES[1 - player]])
    print("Opponent Near Winning               :", "Yes" if penalty > 0 else "No")
    print("Penalty Applied                     :", int(penalty))
    print("Selected Move                       :", move_new)
    print("Final Evaluation                    :", round(score_new, 2))
    print("Best Move                           :", move_new)
    print("Nodes Visited with Original Ordering:", plain.nodes_expanded)
    print("Nodes Visited with New Ordering     :", ordered.nodes_expanded)
    print(f"Node Reduction                      : {reduction:.2f}%")
    print("Same Best Move                      :",
          "Yes" if move_original == move_new else "No")
    print("Same Final Evaluation               :",
          "Yes" if abs(score_original - score_new) < 1e-9 else "No")


# ---------------------------------------------------------------------
# dispatcher
# ---------------------------------------------------------------------
SOLUTIONS = {
    "1": q1, "2": q2, "3": q3, "4": q4, "5": q5, "6": q6, "7": q7,
    "8": q8, "9": q9, "10": q10, "11": q11, "12": q12, "13": q13,
    "14": q14, "15": q15, "16": q16, "17": q17, "18": q18, "19": q19,
    "20": q20, "21": q21, "22": q22, "23": q23, "24": q24, "25": q25,
    "26": q26, "27": q27, "28": q28, "29": q29,
}

# questions that play many full games; slow, so excluded from "all"
SLOW = {"23", "24", "25"}


def run_solution(which: str = "all") -> None:
    if which == "all":
        for key in sorted(SOLUTIONS, key=int):
            if key in SLOW:
                continue
            SOLUTIONS[key]()
        print()
        print("(Q23, Q24 and Q25 play full games; run them individually,")
        print(" e.g. python 2205063_solutions.py --mode solutions --q 23)")
        return

    if which not in SOLUTIONS:
        print("Unknown question:", which)
        print("Available:", ", ".join(sorted(SOLUTIONS, key=int)))
        return

    SOLUTIONS[which]()


if __name__ == "__main__":
    main()

"""
 49  initial_board(stones)
 56  side_stones(board, player)                 <- this is B_m / B_o
 62  legal_moves(board, player)
 66  is_terminal_board(board)
 70  finalize_inplace(board)
 82  winner_from_board(board)
 93  finalize_copy(board)
 99  store_difference(board, player)
103  side_difference(board, player)
107  apply_move(board, player, pit)             <- the simulator
168  utility(board, winner, me)

182  heuristic_1(board, player, extra_bonus, captured_bonus, weights)
192  heuristic_2(...)
209  heuristic_3(...)
225  heuristic_4(...)
243  heuristic_5(...)
292  furthest_valid_distance(board, player)
307  heuristic_6(...)
438  evaluate_board(board, player, heuristic_name, weights,
                    last_player, last_extra, last_captured)

 40  class MoveResult
469  class Mancala
       470 __init__   477 clone   485 legal_moves
       488 make_move  513 finalize  519 __str__
535  class MinimaxPlayer
       545 __init__
       572 choose_move(game)
       602 _iterative_deepening(board, player, moves)
       633 _search_root(board, player, depth)
       712 _alphabeta(board, current_player, depth, alpha, beta, maximizing,
                      last_player, last_extra, last_captured, terminal, winner)
       825 _generate_children(board, player)
       880 _order_score(child_board, player, move, extra_turn, captured,
                        terminal, winner)
928  class RandomPlayer      929 __init__  932 choose_move
936  class HumanPlayer       937 __init__  940 choose_move

 964  play_game(player0, player1, verbose, max_moves)
1012  run_experiment(heuristic_a, heuristic_b, depth_a, depth_b, games, ...)
1124  run_heuristic_tournament(games_per_match, depth, use_id, ...)
1190  run_search_experiments(games_per_match, time_limit, verbose)
1238  demo_human_vs_ai()
1250  demo_ai_vs_ai(h1, h2, depth, use_id, move_ordering, time_limit)
1283  main()

1392  features(board, player)              -> (Sm, So, Bm, Bo)
1407  mobility(board, player)
1412  capture_opportunities(board, player)
1698  show(board, player)
1707  banner(text)
2344  choose_depth(board)                  (used by Q20)
1855  near_win_penalty(board, player)      (the C2 rule, used by Q5/Q7/Q26/Q29)
2644  run_solution(which)                  (dispatcher)

1436  class SolutionSearch
        1438 __init__(player_id, depth, eval_fn, ordering, use_pruning,
                      tie_break, verbose_ab, time_limit)
        1465 reset()
        1472 children(board, player, depth)      <- C1 lives here
        1501 alphabeta(board, player, depth, alpha, beta,
                       last_player, last_extra, last_captured, terminal, winner)
        1570 search(board, player, depth)
        1623 iterative_deepening(board, player, time_limit, max_depth)
        1674 choose_move(game)

1728  eval_A2                   Q1  / Section A2
1756  eval_store_only           Q2
1780  eval_weighted             Q3
1808  eval_winning_bonus        Q4
1863  eval_C2                   Q5  / Section C2
1894  eval_own_near_win_bonus   Q6
1927  eval_defensive            Q7
1962  eval_mobility             Q8
1985  eval_store_mobility       Q9
2010  eval_capture_potential    Q10
2017  eval_capture_and_mobility Q10
2052  eval_extra_and_capture    Q11
2091  eval_terminal             Q12
2529  eval_A2_C2                Q26 / Q29

1738 q1    1762 q2    1786 q3    1821 q4    1871 q5
1905 q6    1940 q7    1969 q8    1993 q9    2026 q10
2068 q11   2110 q12   2142 q13   2172 q14   2203 q15
2237 q16   2262 q17   2283 q18   2307 q19   2353 q20
2375 q21   2416 q22   2450 q23   2474 q24   2493 q25
2541 q26   2566 q27   2578 q28   2595 q29
"""