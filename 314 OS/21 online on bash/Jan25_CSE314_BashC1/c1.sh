#! /usr/bin/bash
if [ $# -ne 1 ]; then
    echo "usage: $0 <heist_dir>"
    exit 1
fi

dir="$1"
mkdir -p "$dir/blueprints"
declare -A even_count
while IFS= read -r -d '' file; do
    city=$(basename "$(dirname "$file")")
    new_name="$city $(basename "$file")"
    cp "$file" "$dir/blueprints/$new_name"
    if [[ $(basename "$file") =~ Part\ ([0-9]+) ]]; then  
        num=${BASH_REMATCH[1]}
        if [ $((num % 2)) -eq 0 ]; then 
            category=$(echo "$file" | grep -oE '[^.]+$')
            even_count["$category"]=$((even_count["$category"] + 1))
        fi
    fi 
done < <(find "$dir" -name "Part *.dat" -type f -print0)

> "$dir/inventory_summary.txt"
for cat in $(printf '%s\n' "${!even_count[@]}" | sort); do
    echo "$cat: ${even_count["$cat"]}" >> "$dir/inventory_summary.txt"
done

echo "done"
cat "$dir/inventory_summary.txt"