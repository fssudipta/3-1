#!/bin/bash

g++ -std=c++17 -fsanitize=address 2205063_symbol_table.cpp -o done

if [ $? -eq 0 ]; then
    ./done sample_input.txt output.txt
else
    exit 1
fi