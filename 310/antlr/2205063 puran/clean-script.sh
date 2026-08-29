#!/bin/bash

shopt -s extglob

# Only delete files that antlr4 generates.
for file in !(*.sh|*.g4|main.cpp|SymbolInfo.*|ScopeTable.*|SymbolTable.*|MyVisitor.*|MyErrorListener.*|input.c|input1.c|input2.c|input3.c|input4.c|input5.c|*.pdf|compile_commands.json); do
    if [[ -f "$file" ]]; then
        rm -f "$file"
    fi
done

rm -f log.txt error.txt lexLogFile.txt compiler.out a.out