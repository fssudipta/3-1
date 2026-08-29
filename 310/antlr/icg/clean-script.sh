#!/bin/bash

shopt -s extglob

# Only delete files that antlr4 generates + build/run artifacts.
for file in !(*.sh|*.g4|main.cpp|SymbolInfo.*|ScopeTable.*|SymbolTable.*|MyVisitor.*|MyErrorListener.*|CodeGenVisitor.*|Optimizer.*|input*.c|test*_i.c|loop.c|exp.c|func.c|recursion*_i.c|output.txt|*.pdf|compile_commands.json); do
    if [[ -f "$file" ]]; then
        rm -f "$file"
    fi
done

rm -f log.txt error.txt lexLogFile.txt compiler.out a.out \
      code.asm optimized_code.asm temp.asm code.bin opt.bin