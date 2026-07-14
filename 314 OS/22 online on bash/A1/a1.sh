#!/usr/bin/bash
if [ $# -ne 2 ]; then
    echo "usage: $0 <input_dir> <output_dir>"
    exit 1
fi

input_dir="$1"
output_dir="$2"

if [ ! -d "$input_dir" ]; then
    echo "error: input directory '$input_dir' not found"
    exit 1
fi

mkdir -p "$output_dir/Stark" "$output_dir/Targaryen" "$output_dir/Royal"

while IFS= read -r -d '' file; do
    winter_count=$(grep -i "winter" "$file" | wc -l)
    dragon_count=$(grep -i "dragon" "$file" | wc -l)
    throne_count=$(grep -i "throne" "$file" | wc -l)
    filename=$(basename "$file")
    total_score=$((winter_count + dragon_count + throne_count))
    new_name="${filename}_${total_score}"
    if [ "$winter_count" -gt "$dragon_count" ] && [ "$winter_count" -gt "$throne_count" ]; then
        dest="$output_dir/Stark"
    elif [ "$dragon_count" -gt "$winter_count" ] && [ "$dragon_count" -gt "$throne_count" ]; then
        dest="$output_dir/Targaryen"
    else
        dest="$output_dir/Royal"
    fi

    mv "$file" "$dest/$new_name"
    echo "Processed"
done < <(find "$input_dir" -type f -print0)

for folder in Stark Targaryen Royal; do
    i=0
    while IFS= read -r file; do
        mv "$file" "$output_dir/$folder/$i$(basename "$file")"
        ((i++))
    done < <(find "$output_dir/$folder" -type f -printf '%s %p\0' | sort -zn | cut -d' ' -f2-)
done