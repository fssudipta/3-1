# 3-1: Level 3, Term 1 (BUET CSE)

Coursework from my third year, first term: a compiler, an operating-system kernel, assembly, and a set of AI search experiments. Each folder is self-contained. The highlights are listed first.

<sub>Status: **complete** (term finished, Nov 2026). Course handouts belong to the department and are included only for context.</sub>

---

## Highlights

### A C-subset compiler · `310_compiler/` (CSE 310)

```
source.c ─► Lexer.g4 ─► CSubset.g4 ─► MyVisitor ───────────► CodeGenVisitor ─► code.asm
            (tokens)    (ANTLR4)      semantics, nested                          │
                                      scope tables                    Optimizer ◄┘
                                                                          │
                                                       optimized_code.asm ─► fasm ─► run
```

| Folder | What it is |
|---|---|
| `lexical analysis/` | Phase 1: a **Flex** lexer with a C++ symbol table; writes token and log files |
| `SymbolTableSpec/` | The scoped symbol table (hash table of scope tables) on its own |
| `antlr/…_P2/`, `antlr/icg/` | The **ANTLR4 (C++ target)** compiler: grammar, semantic visitor, x86 code generation, and a **peephole optimiser** that removes redundant `PUSH/POP` pairs and identity operations |

```bash
cd 310_compiler/antlr/icg
./run-script.sh input/<file>.c     # needs antlr4 (4.13.2), the ANTLR4 C++ runtime, g++, fasm
```
The script compiles, then **assembles and runs both** `code.asm` and `optimized_code.asm`, so you can check the optimiser kept the output identical.

> `antlr/antlr4/` is a vendored copy of the upstream ANTLR4 project, not my code.

### Operating systems · `314_OS/` (CSE 314)

| Folder | What it is |
|---|---|
| `xv6-offline2/` | **xv6-riscv** with ten new system calls: `history`, `trace`, `getAuditTrail`, `startStopwatch` / `readStopwatch`, `limitsyscall`, `setCipherKey` / `transformBuffer`, `setSeed` / `sample`, plus user programs to exercise them |
| `scheduling/` | A **lottery + two-level MLFQ** scheduler for xv6 (`settickets`, `getpinfo`, `setpriority`) |
| `ipc/` | A **pthreads** simulation in C++ with mutexes and semaphores and Poisson-distributed arrivals |
| `bash-offline1/` | Shell-scripting assignment and practice tasks |

```bash
cd 314_OS/scheduling/xv6-riscv && make qemu     # needs riscv64 toolchain + qemu-system-riscv64
cd 314_OS/ipc/<folder> && g++ -pthread <file>.cpp -o a.out && ./a.out input.txt output.txt
```

### Artificial intelligence · `318_AI/` (CSE 318)

| Folder | Problem | Approach |
|---|---|---|
| `A star/` | n-puzzle | A\* with Hamming, Manhattan, Euclidean, linear-conflict and a custom heuristic; inversion-count solvability check |
| `mancala/` | Mancala | Minimax + alpha-beta, move ordering, iterative deepening; six heuristics played against each other (`results/`) |
| `TSP/` | Travelling salesman | Greedy construction vs. **simulated annealing** with O(1) 2-opt deltas, on TSPLIB `eil51`, `eil76`, `kroA100/150/200`; four experiments (`experiments/`, `plots/`) |
| `localsearch/` | Max-Cut | Randomized, greedy and semi-greedy construction, local search, **GRASP** |

```bash
cd 318_AI/mancala && python3 <file>.py --mode demo --h1 h6 --h2 h4 --depth 5
cd 318_AI/TSP && python3 solver.py inputs/eil51.txt
```
<sub>Python 3 · NumPy · matplotlib</sub>

---

## Also here

- `316_MC/`: 30 numbered **8086 assembly** programs (moves → flags → jumps → loops → addressing modes → stack → procedures) and lab tasks.
- `TF analysis/`: study guides for CSE 301.

## Notes

- Built and tested on Linux (compiler, xv6, IPC) and with Python 3.10+ (AI).
- Some folders contain the original assignment PDF so the code has context. Please don't reuse this work for graded submissions.
