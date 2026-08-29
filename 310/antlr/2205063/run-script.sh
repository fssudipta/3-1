#!/bin/bash

# Generate Lexer + Parser + BaseVisitor + abstract CSubsetVisitor
antlr4 -v 4.13.2 -Dlanguage=Cpp -visitor -no-listener CSubset.g4

# Compile everything (semantic visitor + CodeGenVisitor + optimizer + main)
g++ -std=c++17 -w \
    -I/usr/local/include/antlr4-runtime \
    *.cpp \
    -L/usr/local/lib/ -lantlr4-runtime -pthread \
    -o compiler.out

# Run
if [ $# -eq 0 ]; then
    echo "Usage: ./run-script.sh <input.c>"
    exit 1
fi

LD_LIBRARY_PATH=/usr/local/lib ./compiler.out "$1"

# ---- ICG verification: assemble both outputs and run them ----
if [ -f code.asm ]; then
    echo "----- code.asm -----"
    if fasm code.asm code.bin > /dev/null 2>&1; then
        chmod +x code.bin
        ./code.bin
    else
        echo "fasm failed on code.asm"
    fi

    echo "----- optimized_code.asm -----"
    if fasm optimized_code.asm opt.bin > /dev/null 2>&1; then
        chmod +x opt.bin
        ./opt.bin
    else
        echo "fasm failed on optimized_code.asm"
    fi
fi