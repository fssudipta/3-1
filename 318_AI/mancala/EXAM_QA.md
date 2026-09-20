# Mancala online exam — 29 questions and their answers

Every answer below is implemented and runnable in `2205063_solutions.py`.

```
python 2205063_solutions.py --mode solutions --q 5      # one question
python 2205063_solutions.py --mode solutions --q all    # everything
```

Facts you need in all of them:

```python
TOTAL_STONES = 48       HALF_STONES = 24
40% of 48 = 19.2  ->  "at least 40%" means store >= 20
50% of 48 = 24.0  ->  "at least 50%" means store >= 24

Sm = board[STORES[player]]          So = board[STORES[1 - player]]
Bm = side_stones(board, player)     Bo = side_stones(board, 1 - player)
Mm = len(legal_moves(board, player))
apply_move(board, player, pit) -> (board, next_player, extra_turn,
                                   captured, game_over, winner)
```

**Depth convention.** `depth` is the number of plies still to search *below*
a node. The root gets `D`, a leaf arrives with `depth == 0`, reached from a
parent whose remaining depth was 1. So at a leaf, A2's "remaining depth = 1"
branch is the right one. If you prefer the other reading, change the cut-off
test to `if depth <= 1:` and say so in a comment.

---

## Part A — evaluation function

### Q1 — Section A2 (real sheet)
*Modify Minimax/Alpha-Beta so the evaluation changes with the remaining
depth: `2(Sm−So)+(Bm−Bo)` when remaining depth > 1, `5(Sm−So)+3(Bm−Bo)` when
remaining depth = 1. Print search depth, selected move, final evaluation.*

```python
def eval_A2(board, player, remaining_depth, *_):
    Sm, So, Bm, Bo = features(board, player)
    if remaining_depth <= 1:
        return 5.0 * (Sm - So) + 3.0 * (Bm - Bo)
    return 2.0 * (Sm - So) + 1.0 * (Bm - Bo)
```

Output: `Search Depth: 5 | Selected Move: 2 | Final Evaluation: 2.0`

### Q2 — storage difference only
*H = Sm − So.*

```python
return float(Sm - So)
```

### Q3 — fixed weights
*H = 3(Sm − So) + 2(Bm − Bo).* Same three lines, different constants. Any
"H = a(Sm−So) + b(Bm−Bo)" question is this one.

### Q4 — winning-position bonus
*+20 if your storage holds at least 50% of the total stones.*

```python
score = float(Sm - So)
if Sm >= 0.50 * TOTAL_STONES:   # Sm >= 24
    score += 20.0
if So >= 0.50 * TOTAL_STONES:
    score -= 20.0
```

### Q5 — Section C2 (real sheet)
*H_new = H_old − P, where P = 15 if the opponent's storage holds at least 40%
of the total stones. Print opponent storage, near-winning yes/no, penalty,
selected move, final evaluation.*

```python
def near_win_penalty(board, player):
    if board[STORES[1 - player]] >= 0.40 * TOTAL_STONES:   # >= 20
        return 15.0
    return 0.0

def eval_C2(board, player, remaining_depth, *_):
    Sm, So, Bm, Bo = features(board, player)
    h_old = 2.0 * (Sm - So) + 1.0 * (Bm - Bo)
    return h_old - near_win_penalty(board, player)
```

The penalty goes **inside** the heuristic, so it changes the search, not just
the printout.

### Q6 — own near-win bonus
*+15 if your own storage holds at least 40%.* Same shape, `Sm` instead of `So`,
`+=` instead of `-=`.

### Q7 — both at once
*+15 when you are near winning, −15 when the opponent is.*

### Q8 — mobility
*+2 per legal move you have, −2 per legal move the opponent has.*

```python
return 2.0 * (mobility(board, player) - mobility(board, 1 - player))
```

### Q9 — storage + mobility
*H = 3(Sm − So) + 2(Mm − Mo).*

### Q10 — capture potential
*+3 per capture available to you, −3 per capture available to the opponent*
(then combined with mobility).

```python
def capture_opportunities(board, player):
    return sum(1 for pit in PITS[player]
               if board[pit] == 0 and board[12 - pit] > 0)
```

### Q11 — extra turn and captures
*+10 for an extra turn, +5 per captured stone.* The sign matters: the bonus
belongs to whoever **made** the move.

```python
sign = 1.0 if last_player == player else -1.0
if last_extra:
    score += sign * 10.0
score += sign * 5.0 * last_captured
```

### Q12 — terminal evaluation
*+100000 win, −100000 loss, 0 draw, and treat "more than half the stones in a
store" as a win.* More than half of 48 is 25+.

---

## Part B — search

### Q13 — Section C1 (real sheet)
*Order moves by heuristic value: generate, simulate, evaluate, sort (MAX high
to low, MIN low to high), search. Count nodes with the original ordering and
with the new one. Same depth and same evaluation in both cases.*

```python
for move in legal_moves(board, player):
    result = apply_move(board, player, move)          # simulate
    child_board, _, extra, captured, _, _ = result
    score = self.eval_fn(child_board, self.player_id, # evaluate
                         depth - 1, player, extra, captured)
    out.append((score, move, result))

if player == self.player_id:
    out.sort(key=lambda c: (-c[0], c[1]))   # MAX: high -> low
else:
    out.sort(key=lambda c: ( c[0], c[1]))   # MIN: low  -> high
```

Output at depth 5 from the opening: best move 2, 649 nodes original ordering,
179 nodes new ordering.

Evaluate every child from the **root player's** perspective. That is what
makes "MIN sorts ascending" correct.

### Q14 — node reduction
```python
reduction = (nodes_original - nodes_new) / nodes_original * 100
```
72.42% at depth 5. Report whether the best move changed — it should not,
unless several moves tie.

### Q15 — plain minimax vs alpha-beta
Drop the `if alpha >= beta: break` and count. Depth 4 from the opening:
minimax 1168 nodes, alpha-beta 238, alpha-beta with ordering 70. Same value
every time.

### Q16 — count cut-offs
```python
if alpha >= beta:
    self.cutoffs += 1
    break
```

### Q17 — print alpha and beta
Print at the top of the recursion, and print `PRUNED` at the cut-off. Use
depth 2 or the output is unreadable.

### Q18 — iterative deepening
Search depth 1, 2, 3 … until the deadline, keep the last **completed** depth.

```python
for d in range(1, max_depth + 1):
    if time.time() >= deadline:
        break
    try:
        ... search at depth d ...
        best_move, deepest = move, d      # only on success
    except TimeoutError:
        break
```

### Q19 — time limit
`raise TimeoutError` when `time.time() > self.deadline`, catch it at the root,
print `Search Completed` or `Search Timed Out`.

### Q20 — dynamic depth
```python
remaining = side_stones(board, 0) + side_stones(board, 1)
depth = 3 if remaining > 30 else 5
```

### Q21 — tie-breaking
`best_move = min(best_moves)` for a reproducible answer;
`random.choice(best_moves)` for the random version. Your original code uses
`random.choice`, so two runs print two different moves — switch to `min`
before you demo anything.

---

## Part C — board simulation

### Q22 — simulate every legal move
Print the resulting board, extra turn, captured stones and next player for
each legal move. This is also steps 1–2 of C1.

```python
for move in legal_moves(board, player):
    child, next_player, extra, captured, over, winner = apply_move(board, player, move)
```

---

## Part D — experiments

### Q23 — heuristic tournament
`run_experiment(heuristic_a="h4", heuristic_b="h6", depth_a=4, depth_b=4, games=20)`,
then wins, draws, and `wins_a / games * 100`.

### Q24 — depth comparison
Same heuristic both sides, `depth_a=3, depth_b=5`. This measures search depth,
not heuristic quality.

### Q25 — ordering comparison
`move_ordering_a=False, move_ordering_b=True`. Should be near even — ordering
buys speed, not strength.

> Caveat in your original file: `run_experiment` reads `nodes_expanded` after
> the game, but `MinimaxPlayer.choose_move` resets it every move, so
> `avg_nodes` is the last move only. Use Q13/Q14 to compare node counts.

---

## Part E — combined (the hard variants)

### Q26 — A2 + C2
Depth-dependent weights, then subtract the near-win penalty.

```python
if remaining_depth <= 1:
    score = 5.0 * (Sm - So) + 3.0 * (Bm - Bo)
else:
    score = 2.0 * (Sm - So) + 1.0 * (Bm - Bo)
return score - near_win_penalty(board, player)
```

### Q27 — A2 + C1
The A2 heuristic both orders the moves and evaluates the leaves.

### Q28 — C1 + C2
The C2 heuristic both orders the moves and evaluates the leaves.

### Q29 — A2 + C1 + C2
All three. On the near-win test board at depth 5: opponent storage 20, near
winning Yes, penalty 15, selected move 4, evaluation −57.0, 309 nodes original
ordering vs 98 new, 68.28% reduction, same best move and same evaluation.

---

## The check that catches most mistakes

At a fixed depth, move ordering must change **only** the node count. If
`Final Evaluation` moves when you turn ordering on, your ordering score leaked
into the search. If the *move* changes but the value doesn't, two moves tie —
switch to `min(best_moves)` and it goes away.

## Traps

1. Don't leave `h6`'s ten weighted terms running under a formula the question
   gave you. Implement the given formula and nothing else.
2. `B_m` is the six **bins**, not the store — use `side_stones()`.
3. `random.choice(best_moves)` makes two runs disagree.
4. Apply bonuses and penalties inside the heuristic, not after the search.
5. Print exactly the labels the sheet lists, in that order. Free marks.
