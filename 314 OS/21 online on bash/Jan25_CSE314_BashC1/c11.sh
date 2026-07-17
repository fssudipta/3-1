#!/usr/bin/bash

if [ $# -ne 1 ]; then
    echo "jhamela"
    exit 1
fi
dir="$1"
mkdir -p "$dir/blueprints"
declare -A even
while IFS= read -r -d '' file; do 
    city=$(basename "$(dirname "$file")")
    newn="$city $(basename "$file")"
    cp "$file" "$dir/blueprints/$newn"
    if [[ $(basename "$file") =~ Part\ ([0-9]+) ]]; then
        num=${BASH_REMATCH[1]}
        if [ $((num % 2)) -eq 0 ]; then
            cate=$(echo "$file" | grep -oE '[^.]+$')
            even["$cate"]=$((even["$cate"] + 1))
        fi 
    fi
done < <(find "$dir" -name "Part *.dat" -type f -print0)

> "$dir/somoory.txt"
for cat in $(printf '%s\n' "${!even[@]}" | sort); do
    echo "$cat: ${even["$cat"]}" >> "$dir/somoory.txt"
done
echo "done"
