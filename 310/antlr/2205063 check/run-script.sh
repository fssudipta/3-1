#!/bin/bash

# Generate Lexer + Parser + BaseVisitor + abstract CSubsetVisitor
antlr4 -v 4.13.2 -Dlanguage=Cpp -visitor -no-listener CSubset.g4

# Compile everything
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