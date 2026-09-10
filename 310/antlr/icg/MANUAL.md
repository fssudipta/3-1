# ICG Working Manual — CSE 310 Assignment 4

> Skeleton reference for the intermediate code generator.
> Every `▸ NOTES:` line is a blank for you to fill in yourself.
> All line numbers refer to the files as they currently stand in this folder.

---

## 0. File map

| File | Lines | Role |
|---|---|---|
| `CSubset.g4` | 118 | Parser grammar. Matches `P1_Grammar.pdf` rule-for-rule. No embedded actions (spec requires this). |
| `Lexer.g4` | 178 | Token definitions, imported by `CSubset.g4`. |
| `main.cpp` | 204 | Driver: lex → parse → semantic check → ICG → optimize. |
| `MyVisitor.{h,cpp}` | 52 / 1094 | **Assignment 3** semantic analyser. Produces `log.txt` / `error.txt`. Not part of ICG. |
| `SymbolTable / ScopeTable / SymbolInfo` | 33/28/52 | Hashed symbol table used *only* by `MyVisitor`. **The code generator does not use these** — it keeps its own `map`s. |
| **`CodeGenVisitor.h`** | **54** | **Codegen state + all helper declarations.** |
| **`CodeGenVisitor.cpp`** | **640** | **The actual code generator.** |
| **`Optimizer.cpp`** | **183** | **Peephole pass. `code.asm` → `optimized_code.asm`.** |
| `run-script.sh` | — | antlr4 → g++ → run → `fasm` both outputs → execute both. |

▸ NOTES:

---

## 1. End-to-end workflow (`main.cpp`)

```
input.c
  │
  ├─ ifstream inputFile                          main.cpp:154
  ├─ ANTLRInputStream                            main.cpp:161
  ├─ CSubsetLexer          ──► token stream      main.cpp:162-163
  ├─ CSubsetParser                               main.cpp:164
  │     └─ removeErrorListeners + SilentErrorListener   main.cpp:167-171
  │        (suppresses ANTLR's console spew; we report errors ourselves)
  │
  ├─ parser.start()        ──► PARSE TREE        main.cpp:173
  │
  ├─ detectSyntaxErrors(tokens, ...)             main.cpp:36, called :176
  │     hand-rolled TOKEN-LEVEL checks (A3 leftovers):
  │       • malformed parameter lists
  │       • bad declaration lists
  │       • `op =` invalid-operand / missing-`;` recovery
  │
  ├─ visitor.visit(tree)   ──► SEMANTIC ANALYSIS main.cpp:191
  │     only if syntaxErrors == 0
  │
  └─ if (syntaxErrors == 0 && visitor.errorCount == 0)     main.cpp:194
        CodeGenVisitor cg;                                 main.cpp:196
        cg.generate(tree, "code.asm");                     main.cpp:197
        optimizeFile("code.asm", "optimized_code.asm");    main.cpp:198
```

**Key point for the viva:** ICG runs *only* on an error-free program. That is
spec §1 verbatim — "generate intermediate code for a source program **having no
error**."

▸ NOTES:

---

## 2. The "on the fly" mechanism  ← *spec §2.1, the requirement most likely to be probed*

### 2.1 What the spec demands

> "You must generate the code **on the fly** and write to some file. You are
> allowed to use **at most one temporary file** to store and process the
> generated code."

### 2.2 How this codebase satisfies it

There are exactly **two output streams** and **three emit helpers**:

```cpp
ofstream asmFile, codeFile;                                  // CodeGenVisitor.h:31
void emit(const string &s)      { codeFile << "\t" << s << "\n"; }   // :36
void emitLabel(const string &l) { codeFile << l << ":\n"; }          // :37
void comment(const string &s)   { codeFile << "; " << s << "\n"; }   // :38
```

Every instruction goes **straight into a file stream** the moment its parse-tree
node is visited. There is **no `vector<string>` of instructions**, no
`ostringstream`, no string accumulator anywhere in the generator. That is the
whole definition of on-the-fly.

### 2.3 Why one temp file is unavoidable

FASM needs the segments in this order:

```
format ELF executable 3
entry main
segment readable writeable      ← globals must be here
segment readable executable     ← code must be here
```

But **one** tree walk discovers globals and code *interleaved* (a global may be
declared between two functions). So:

- globals stream into `asmFile` (`code.asm`) — `CodeGenVisitor.cpp:198`
- instructions stream into `codeFile` (`temp.asm`) — the three helpers above
- at the end the two are concatenated — `CodeGenVisitor.cpp:151-153`

```cpp
void CodeGenVisitor::generate(...)                    // :144
{
    asmFile.open(path);                               // :146  code.asm
    codeFile.open("temp.asm");                        // :147  THE one temp file
    asmFile << "format ELF executable 3\n...";        // :148  header + data segment
    tree->accept(this);                               // :149  ← the whole traversal
    asmFile << "\nsegment readable executable\n";     // :150
    codeFile.close();                                 // :151
    ifstream t("temp.asm");
    asmFile << t.rdbuf();                             // :153  splice code segment in
    asmFile << OUTDEC_ASM;                            // :155  println procedure
    asmFile.close();
    remove("temp.asm");                               // :157  (delete this line to keep it)
}
```

`code.asm` and `optimized_code.asm` are the two required **outputs**, not temp
files. So the temp-file count is exactly **1**.

### 2.4 The pre-scan — why it is *not* a violation

`declWords` (:115), `stmtsWords` (:126), `stmtWords` (:131) walk a function's
subtree **before** emitting its body, to total up how many 4-byte slots the
locals need. Called at `:231`.

This is a **tree traversal, not a code buffer.** And it is precisely what *makes*
on-the-fly possible: the prologue needs `SUB ESP, N` emitted *before* the body,
and you cannot know `N` until you've seen every declaration in the body. Without
the pre-scan you would have to buffer the whole function body in memory and
patch the number in afterwards — *that* would break the requirement.

▸ NOTES:

---

## 3. Memory model

### 3.1 Stack frame layout

```
        HIGH ADDRESSES
        ┌────────────────────┐
        │ param N            │  [EBP + 8 + 4*(N-1)]
        │ ...                │
        │ param 2            │  [EBP + 12]
        │ param 1            │  [EBP + 8]     ← nextParam starts at 8
        ├────────────────────┤
        │ return address     │  [EBP + 4]     (pushed by CALL)
        ├────────────────────┤
        │ saved EBP          │  [EBP + 0]     ← EBP points here
        ├────────────────────┤
        │ local 1            │  [EBP - 4]     ← nextLocal starts at -4
        │ local 2            │  [EBP - 8]
        │ array a[0]         │  [EBP - k]
        │ array a[1]         │  [EBP - k - 4]
        │ ...                │
        ├────────────────────┤  ← ESP after  SUB ESP, space
        │ expression temps   │  (PUSH/POP scratch during expression eval)
        └────────────────────┘
        LOW ADDRESSES
```

Offsets are handed out in `visitVar_declaration` (`:202-204`) and, for params,
in `visitFunc_definition` (`:221-230`).

**Spec compliance:** every local and every parameter lives on the stack. The
data segment (`asmFile << ... dd ...`, `:198`) is written **only** when
`inFunction == false`, i.e. only for true globals. This is spec §2.1: *"You are
not allowed to declare any variable in the data segment to represent a local
variable."*

▸ NOTES:

### 3.2 Variable lookup

```cpp
struct VarInfo {                                   // CodeGenVisitor.h:11
    bool isArray, isGlobal, isParam;
    int size, offset;    // locals: byte offset of the scalar, or of element 0
};

map<string, VarInfo> globals, locals;              // CodeGenVisitor.h:32

bool findVar(name, out)                            // CodeGenVisitor.cpp:64
    → checks `locals` FIRST, then `globals`        // shadowing falls out of this
```

Scope handling: `visitCompound_statement` (`:253`) snapshots `locals` on entry
and restores it on exit, so a name declared in an inner `{ }` stops being
visible when the block ends. `nextLocal` is deliberately **not** restored — the
pre-scan sized the frame as the *sum* of all declarations, so offsets must keep
marching downward and never be reused.

▸ NOTES:

### 3.3 Register conventions (the one invariant to memorise)

| Register | Role |
|---|---|
| **EAX** | **The accumulator. Every `gen*` function leaves its result here.** This single rule is the contract that glues the whole generator together. |
| EBX | Scratch. Holds the right-hand operand popped off the stack; also the constant `4` when scaling an array index. |
| EDX | Clobbered by `MUL` / `IDIV`. Holds the remainder for `%` (`:552`). |
| ESI | Byte offset into an array. |
| ESP/EBP | Frame. **The stack is the temporary pool** — there is no register allocator, so every intermediate value is `PUSH`ed. |

▸ NOTES:

---

## 4. ARRAYS — where all the array work lives

*(You asked specifically for this. Arrays are touched in exactly four places.)*

### 4.1 Allocation — `visitVar_declaration`, `:183-208`

`collectDecls` (`:81`) flattens the left-recursive `declaration_list` into
`(name, elementCount)` pairs; `elementCount` is `1` for a scalar, `N` for
`ID[N]` (`:87`).

```cpp
v.isArray = d.second > 1;                  // :192
v.size    = d.second;                      // :193

if (!inFunction) {                         // GLOBAL  :194
    v.isGlobal = true;
    asmFile << d.first << " dd " << d.second << " dup(0)\n";   // :198
}
else {                                     // LOCAL   :200
    v.offset  = nextLocal;                 // :202  ← offset of ELEMENT 0
    nextLocal -= 4 * d.second;             // :203  ← reserve the whole block
}
```

So for `int a[5]` declared first in a function: `a.offset = -4`, and `nextLocal`
drops to `-24`. Element `i` lives at **`EBP - 4 - 4i`**.

▸ NOTES:

### 4.2 Array READ — `genLoadVariable`, `:431-459`

Entered whenever a `variable` is used as an r-value. Array branch is `:436`.

**Global array** (`:441-444`) — easy, FASM resolves the name to an absolute
address:
```
    <index expression>          ; EAX = i
    MOV EBX, 4
    MUL EBX                     ; EAX = 4i
    MOV EBX, EAX
    MOV EAX, [name+EBX]         ; base + index addressing
```

**Local array** (`:446-450`) — the tricky one:
```
    <index expression>          ; EAX = i
    MOV EBX, 4
    MUL EBX                     ; EAX = 4i
    ADD EAX, <-offset>          ; EAX = 4i + 4      (offset is -4, so we add 4)
    MOV ESI, EAX
    NEG ESI                     ; ESI = -(4i + 4)
    MOV EAX, [EBP+ESI]          ; = [EBP - 4 - 4i]  ✓ element i
```

**Why the `NEG` dance?** x86 has no `[EBP - ESI]` addressing mode — a scaled
index register is *always added* to the base. Locals live at *negative* offsets
from EBP. So you build the positive distance, negate the register, and add.

▸ NOTES:

### 4.3 Array WRITE — `genAssign`, `:394-427`

Array branch is `:397`. **Order matters here:**

```cpp
genLogic(r);                     // :399  RHS FIRST
emit("PUSH EAX");                // :400  park the value on the stack
genExpression(l->expression());  // :401  index — evaluated exactly once
emit("MOV EBX, 4");
emit("MUL EBX");                 // :403  EAX = 4i
... build ESI, same NEG trick as 4.2 ...          // :404-411
emit("POP EAX");                 // :412  retrieve the parked value
emit("MOV [EBP+ESI], EAX");      // :416  (or  [name+ESI]  for a global)
```

**Why RHS first, and why the `PUSH`?** Computing the index destroys EAX, EBX and
ESI — and the RHS may itself contain a function call that clobbers everything.
So the value is computed first and parked on the stack across the address
computation. The comment at `:399` says exactly this.

▸ NOTES:

### 4.4 Array `a[i]++` / `a[i]--` — `genFactor`, `:571-597`

Same ESI computation (`:578-588`), then the address string is built as a
`string` and reused three times:

```cpp
addr = v.isGlobal ? "[" + n + "+ESI]" : "[EBP+ESI]";     // :589
emit("PUSH dword " + addr);                              // :593  save OLD value
emit(INC/DEC + " dword " + addr);                        // :594  modify in place
emit("POP EAX");                                         // :595  result = OLD value
```

Postfix semantics: the *old* value is the result. Correct per C.

▸ NOTES:

### 4.5 Array limitations worth knowing

- **Arrays cannot be parameters** — and correctly so: `parameter_list` in
  `P1_Grammar.pdf` has no array alternative.
- **No bounds checking** — `a[99]` on `int a[3]` silently reads/writes garbage.
  Not required by the spec.
- **`println(arr)`** on a bare array name prints element 0 (falls into the
  non-array branch of `visitStatement`, `:283`).
- The index is **not** sign-checked; a negative index computes a valid-looking
  address above the array.

▸ NOTES:

---

## 5. Function calling convention

**Callee-cleanup (Pascal-style), not cdecl.**

### Caller side — `genFactor`, `:598-610`
```cpp
collectArgsRec(...)                     // :602  flatten args LEFT to RIGHT
for (it = a.rbegin(); it != a.rend(); ++it) {   // :603  push RIGHT to LEFT
    genLogic(*it);
    emit("PUSH EAX");                   // :606
}
emit("CALL " + name);                   // :608
```
Pushing right-to-left means the **first argument ends up at the lowest address**,
i.e. `[EBP+8]` — which matches `collectParams` handing out offsets left-to-right
from 8 (`:221-230`). The caller does **not** clean the stack.

### Callee side — `visitFunc_definition`, `:211-251`
```
name:                       ; :232
    PUSH EBP                ; :233
    MOV EBP, ESP            ; :234
    SUB ESP, <space>        ; :235   space = 4 * pre-scanned local words (:231)
    <body>                  ; :236
name_exit:                  ; :237   ← every `return` jumps here
    [main only: MOV EAX,1 / XOR EBX,EBX / INT 0x80]   ; :238-243  sys_exit
    ADD ESP, <space>        ; :244
    POP EBP                 ; :245
    RET <paramCount*4>      ; :246   ← CALLEE cleans the arguments
```

- **Return value in EAX** — allowed explicitly by spec §2.1.
- **`return`** (`:292-298`) evaluates the expression into EAX then
  `JMP <func>_exit`. The epilogue never touches EAX, so the value survives.
- **Recursion works** because every local and param is EBP-relative and the
  callee restores ESP itself. Test with `recursion1_i.c` / `recursion2_i.c`.
- **`main`** exits via `INT 0x80` (sys_exit) rather than returning to libc —
  there is no libc, this is a raw ELF executable.

▸ NOTES:

---

## 6. Expression code generation

### 6.1 The call chain (mirrors the grammar's precedence ladder)

```
genExpression   :383   expression        → assignment | logic
  genAssign     :394   variable = ...
  genLogic      :462   logic_expression  → && ||        (short-circuit)
    genRel      :484   rel_expression    → < > <= >= == !=
      genSimple :517   simple_expression → + -
        genTerm :531   term              → * / %
          genUnary  :554 unary_expression → unary+ unary- !
            genFactor :579 factor        → var, call, (e), const, ++, --
              genLoadVariable :431
```

Each level either handles its own operator or delegates one level down —
exactly the shape of the grammar in `P1_Grammar.pdf`.

▸ NOTES:

### 6.2 The binary-operator idiom (and its surprise)

Every binary operator uses the same four-step shape. Using `genSimple` (`:517`)
as the example:

```cpp
genTerm(c->term());                 // :507  RIGHT operand → EAX
emit("PUSH EAX");                   // :508  park it
genSimple(c->simple_expression());  // :509  LEFT operand → EAX
emit("POP EBX");                    // :510  right operand → EBX
emit("SUB EAX, EBX");               // :511  EAX = LEFT - RIGHT   ✓
```

**The surprise:** the **right** operand is generated *first*. It looks backwards,
but it is what puts LEFT in EAX and RIGHT in EBX at the moment of the operation,
which is the order `SUB` / `CMP` / `IDIV` need. Same pattern in `genRel`
(`:485-489`) and `genTerm` (`:521-524`).

Side-effect ordering is therefore right-to-left. C leaves this unspecified, so
it is not a bug — but it *is* the thing to be ready to explain.

▸ NOTES:

### 6.3 Arithmetic — `genTerm`, `:531-553`

```cpp
if (op == "*")  emit("MUL EBX");            // :541
else {
    emit("CDQ");                            // :544
    emit("IDIV EBX");                       // :545
    if (op == "%") emit("MOV EAX, EDX");    // :552  remainder is in EDX
}
```

- **`MUL`** is fine for `*`: the low 32 bits of a product are identical for
  signed and unsigned operands.
- **`CDQ` + `IDIV`** is mandatory for `/` and `%`. 32-bit `IDIV EBX` divides the
  **64-bit** value `EDX:EAX` by EBX, so EDX must hold the sign extension of EAX
  first — which is exactly and only what `CDQ` (Convert Doubleword to Quadword)
  does: it copies bit 31 of EAX across all of EDX.
- Using the unsigned `XOR EDX,EDX` + `DIV` instead gives `-7/2 = 2147483644` and
  `-7%2 = 1` instead of `-3` and `-1`. It does not crash — it silently returns
  the wrong number.

▸ NOTES:

### 6.4 Boolean code — short-circuit, spec §2.1

**`genLogic`, `:462-482`** — `&&` / `||`:
```
    <left>                  ; EAX
    TEST EAX, EAX
    JE  Ls                  ; for &&   (JNE Ls for ||)   ← SHORT-CIRCUIT JUMP
    <right>                 ; only evaluated if needed
    TEST EAX, EAX           ; normalise any truthy value…
    MOV  EAX, 0             ; …MOV does not touch flags…
    SETNE AL                ; …to exactly 0 or 1
    JMP Ln
Ls: MOV EAX, 0              ; short-circuit result (1 for ||)
Ln:
```
The right operand is **never evaluated** when the left already decides the
answer — that is the short-circuiting the spec asks for. The `TEST/MOV/SETNE`
trio exists because C requires `&&`/`||` to yield exactly `0` or `1`
(`a = 5 && 3` must store `1`, not `3`).

**`genRel`, `:484-515`** — relational: `CMP` then a conditional jump to
`MOV EAX,1`, else `MOV EAX,0`. Operator → jump mapping at `:473-483`.

**`genUnary` `NOT`, `:547-558`** — same shape, inverted.

▸ NOTES:

### 6.5 `factor` — all seven alternatives, `genFactor` :579-640

| Alternative | Lines | Emits |
|---|---|---|
| `variable` | :581-585 | delegates to `genLoadVariable` |
| `variable INCOP` / `DECOP` | :571-597 | `PUSH` old, `INC`/`DEC` in place, `POP EAX` |
| `ID ( argument_list )` | :598-610 | args right-to-left, `CALL` |
| `( expression )` | :611-615 | delegates to `genExpression` |
| `CONST_INT` | :616-620 | `MOV EAX, <literal>` |
| `CONST_FLOAT` | :621-625 | `MOV EAX, <(int)truncated>` — spec §2.1 exempts floats |

▸ NOTES:

---

## 7. Statements — `visitStatement`, `:278-373`

Dispatch is by which token is present, checked in this order:

| # | Construct | Lines | Shape emitted |
|---|---|---|---|
| 1 | `var_declaration` | :280 | no code — just allocates the slot |
| 2 | `compound_statement` | :282 | recurse (with scope save/restore) |
| 3 | `println(ID)` | :286-290 | `PUSH EAX` / load var / `CALL OUTDEC` / `POP EAX` |
| 4 | `return expr;` | :292-298 | expr → EAX, `JMP <func>_exit` |
| 5 | `if-else` | :301-314 | `TEST`/`JE Le` … `JMP Lend` / `Le:` … / `Lend:` |
| 6 | `if` | :315-325 | `TEST`/`JE Lend` … `Lend:` |
| 7 | `while` | :326-338 | `Ls:` cond `JE Lend` body `JMP Ls` `Lend:` |
| 8 | `for` | :339-361 | init / `Ls:` cond `JE Lend` / body / increment / `JMP Ls` / `Lend:` |
| 9 | `expression_statement` | :355-359 | delegates to `genExprStmt` |

**Note on `for` (`:354`):** the condition is guarded by
`if (c->expression_statement(1)->expression())` — an *empty* condition
(`for(i=0;;i++)`) means "always true", so no test is emitted at all. Without the
guard it would `TEST` a stale EAX.

**`if-else` must be checked before `if`** (`:301` before `:315`) because
`c->IF()` is true for both alternatives.

▸ NOTES:

### 7.1 Labels

`newLabel()` (`CodeGenVisitor.h:39`) returns `L0, L1, L2, …` from a single
counter that runs across the **whole program** — labels are never reused, so
nested control flow can never collide. Function labels are the function's own
name; exits are `<name>_exit`. `OUTDEC`'s internal labels are fixed strings.

▸ NOTES:

### 7.2 Line annotation — spec §2.1

Every statement emits `; Line N: <kind>` before its code, via `comment()`.
Sources of the number: `c->getStart()->getLine()`. See `:281`, `:294`, `:303`,
`:317`, `:328`, `:341`, `:357`, and `:188` for declarations.

▸ NOTES:

---

## 8. `println` — the `OUTDEC` procedure, `:6-60`

A hand-written signed-decimal printer, appended verbatim to `code.asm` at
`:155`. Input: the value in **EAX**.

```
OUTDEC:                     :7
    PUSH EBX/ECX/EDX/ESI    :8-11   save everything it touches
    OR EAX, EAX / JGE       :12-13  negative?
      NEG EAX                       make positive
      print '-' via sys_write       :16-24
OUTDEC_POSITIVE:            :26
    XOR ECX,ECX / MOV EBX,10        digit counter, radix
OUTDEC_DIGIT_LOOP:          :28     repeatedly DIV by 10,
    XOR EDX,EDX / DIV EBX           push each remainder digit
    ADD DL, 30h                     → ASCII
    PUSH EDX / INC ECX
    TEST EAX,EAX / JNZ              until quotient is 0
OUTDEC_PRINT_LOOP:          :40     pop digits back off (reversing them)
    sys_write one char at a time    :42-44   (EAX=4, EBX=1, ECX=ESP, EDX=1)
OUTDEC_NEWLINE:             :49     write '\n'
    POP ESI/EDX/ECX/EBX     :56-59  restore
    RET
```

Note `OUTDEC` uses **unsigned `DIV`** — correct here, because the sign was
stripped by `NEG` at `:15` before the loop.

Call site (`:286-290`) brackets the call with `PUSH EAX` / `POP EAX` so
`println` never disturbs an expression in progress.

▸ NOTES:

---

## 9. Peephole optimizer — `Optimizer.cpp`, spec §2.2

`optimizeFile(in, out)` (`:40`) reads `code.asm` into `vector<string> L`, marks
lines `dead[]`, records rewrites in `repl[]`, then writes `optimized_code.asm`.
Dead lines are emitted **commented out** with a leading `"; "` (`:182`) rather
than deleted — so you can see what the optimizer removed.

> This whole-file read is *not* an on-the-fly violation: the spec places
> optimization "after intermediate code is generated", and a peephole pass needs
> a sliding window by definition.

### Pass 1 — jump-target reference counts, `:52-62`
Counts how many times each label is the target of a `J*` instruction. Needed so
labels are only deleted when provably unreferenced.

### Pass 2 — the pattern matcher, `:64-164`

| # | Lines | Pattern | Action | Spec ex. |
|---|---|---|---|---|
| A | :70-79 | `ADD/SUB r, 0` | delete | (iii) |
| B | :83-102 | `MOV EAX,c` / `PUSH EAX` / `MOV EAX,X` / `POP EBX` / `ADD\|SUB EAX,EBX` | collapse 5 lines → `MOV EAX,X` + `ADD/SUB EAX,c`; if `c==0` the op vanishes too | (iii) |
| C | :103-118 | same window ending `MUL EBX` | collapse; if `c==1` the multiply vanishes | (iii) |
| D | :120-130 | same window ending `CDQ` / `IDIV EBX` | collapse to 4 lines | — |
| E | :138-148 | `PUSH r` / `POP r`, same register | delete both | (ii) |
| F | :150-156 | `MOV A,B` / `MOV B,A` | delete the second | **(i)** |
| G | :157-163 | `MOV r,1` / `MUL r` | delete both | (iv) |

### Pass 3 — redundant labels, `:167-172`
Two consecutive label lines → drop the first, **but only if its reference count
is 0**. This is spec example (iv) done safely (the naive version would break any
jump that targeted the deleted label).

### Helpers
`tr` :4 (trim) · `isReg` :13 · `isLabelLine` :15 · `isNum` :17 ·
`mov` :28 (parses `MOV a, b` into its two operands)

▸ NOTES:

---

## 10. Spec §2.1 requirement → implementation map

*(Use this as the viva checklist.)*

| Requirement | Where | Status |
|---|---|---|
| Same grammar as Assignment 3 | `CSubset.g4` | matches `P1_Grammar.pdf` rule-for-rule |
| Visitor pattern, **no embedded actions** | `CodeGenVisitor : CSubsetBaseVisitor` | `.g4` contains zero `{...}` action blocks |
| Assembles under FASM | `run-script.sh` | verify with `fasm code.asm` |
| **On the fly, ≤1 temp file** | §2 above | streams direct; `temp.asm` only |
| Short-circuit boolean code | `genLogic` :462 | right operand skipped via jump |
| Locals on the stack, none in data segment | `:200-205` vs `:194-199` | data segment guarded by `!inFunction` |
| Params on the stack; return in a register | `:221-230`, `:246` | `RET N`, value in EAX |
| Recursion supported | EBP-relative frames | `recursion1_i.c`, `recursion2_i.c` |
| Line-number annotation | `comment()` calls | see §7.2 |
| `println(ID)` procedure | `OUTDEC` :6 | called at :288 |
| Floats not required | `:623` truncates | spec exempts |
| Peephole optimization | `Optimizer.cpp` | 7 patterns, all four spec examples |
| Two outputs | `main.cpp:197-198` | `code.asm`, `optimized_code.asm` |

▸ NOTES:

---

## 11. Building, running, testing

```bash
./run-script.sh input/test1_i.c
```
which does: `antlr4 -Dlanguage=Cpp -visitor -no-listener CSubset.g4` →
`g++ -std=c++17 *.cpp -lantlr4-runtime` → run → `fasm code.asm code.bin` →
`./code.bin` → same for `optimized_code.asm`.

### Test-file coverage

| File | Exercises |
|---|---|
| `test1_i.c` | `%`, `&&`, `||`, `!`, `++`, unary `-`, globals |
| `test2_i.c` | `if`/`else`, `!`, `return` |
| `test3_i.c` | `for`, `while`, `++`, `--` |
| `test4_i.c` | `float` / `void` |
| `test5_i.c` | `for`, `while`, `if`/`else`, `%`, `++`, `--` |
| `test6_i.c` | **arrays** (global `w[10]` + local `x[10]`), `&&`, `||` |
| `test7_i.c` | `&&`, `||`, `if`/`else` |
| `exp.c` | **local array**, `%`, `&&`, `++`, `if`/`else` |
| `func.c` | function calls with parameters |
| `recursion1_i.c`, `recursion2_i.c` | **recursion** |
| `loop.c` | `for`, `while`, `++`, `--` |

### Paths no test file reaches — write your own before submitting

- a variable declared in a **nested `{ }` block** (shadowing)
- an **anonymous parameter**: `int f(int a, int)`
- an **empty `for` condition**: `for(i=0;;i++)`
- an empty function body `{}` / an empty argument list
- **division or modulo by/of a negative number** — no existing test does this,
  so the `CDQ`/`IDIV` path is unverified by the supplied inputs

▸ NOTES:

---

## 12. Known limitations / likely viva questions

1. **Evaluation order is right-to-left** for binary operators (§6.2).
   Unspecified in C, so not a bug — but be ready to explain it.
2. **`float` is compiled as `int`** — `CONST_FLOAT` truncates (`:623`), float
   variables get a 4-byte int slot. Spec §2.1 explicitly exempts floats.
3. **No array bounds checking.**
4. **No register allocator** — every temporary goes through the stack. Simple
   and always correct, but verbose. This is what the peephole pass exists to
   clean up.
5. **`findVar` ignores its own return value** at the call sites (`:280`, `:396`,
   `:433`, `:574`). Safe *only* because ICG runs exclusively on programs that
   already passed semantic analysis; an undeclared name would silently produce
   `[EBP+0]` (the saved EBP).
6. **`MUL EBX` clobbers EDX** — harmless here because nothing keeps a live value
   in EDX across an array-index computation, but worth knowing.
7. **Optimizer comments dead lines rather than deleting them** (`:182`) — the
   removal is real (they no longer assemble as instructions), but the file shows
   its own history.

▸ NOTES:
