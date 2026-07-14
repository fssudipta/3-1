#!/usr/bin/bash

# Check arguments
if [ $# -ne 2 ]; then
    echo "Usage: $0 <input_dir> <output_dir>"
    exit 1
fi

input_dir="$1"
output_dir="$2"

if [ ! -d "$input_dir" ]; then
    echo "Error: Input directory '$input_dir' not found."
    exit 1
fi

mkdir -p "$output_dir"

while IFS= read -r -d '' file; do
    month=$(date -r "$file" +"%b")
    mkdir -p "$output_dir/$month"
    filename=$(basename "$file")
    cp "$file" "$output_dir/$month/$filename"
    chmod -x "$output_dir/$month/$filename"

done < <(find "$input_dir" -type f -executable -print0)

echo "Forensic isolation complete."