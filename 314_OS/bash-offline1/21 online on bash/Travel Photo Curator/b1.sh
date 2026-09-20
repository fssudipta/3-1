#! /usr/bin/bash
mkdir -p photos/morning photos/afternoon photos/evening
morning=0 
afternoon=0 
evening=0

for file in photos/IMG_*.jpg; do
    [ -e "$file" ] || continue
    filename=$(basename "$file")
    hour=$(echo "$filename" | grep -oE '[0-9]{6}' | cut -c1-2)
    if [ -z "$hour" ]; then
        echo "Warning: Could not extraxt hour from $filename"
        continue
    fi 
    if [ "$hour" -ge 0 ] && [ "$hour" -le 11 ]; then
        category="morning"
        ((morning++))
    elif [ "$hour" -ge 12 ] && [ "$hour" -le 17 ]; then
        category="afternoon"
        ((afternoon++))
    else 
        category="evening"
        ((evening++))
    fi
    new_name="${category}_${filename#IMG_}"
    mv "$file" "photos/$category/$new_name"
    echo "Moved: $filename to $category/$new_name"
done

cat > photos/counts.txt << EOF
Morning: $morning
Afternoon: $afternoon
Evening: $evening
EOF

