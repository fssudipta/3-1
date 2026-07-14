#!/usr/bin/bash

if [ $# -ne 2 ]; then
    echo "usage: $0 <media_dir> <catalog.txt>"
    exit 1
fi

dir="$1"
out="$2"

if [ ! -d "$dir" ]; then
    echo "error: directory not found"
    exit 1
fi

declare -A artists

while IFS= read -r -d '' file; do
    name=$(basename "$file")
    base="${name%.*}"
    artist="unknown"
    title="unknown"
    if [[ "$base" =~ ^(.*)\ \([0-9]{4}\)\ -\ (.*)$ ]]; then
        title="${BASH_REMATCH[1]}"
        artist="${BASH_REMATCH[2]}"
        title="${title#"${title%%[![:space:]]*}"}"
        title="${title%"${title##*[![:space:]]}"}"
        artist="${artist#"${artist%%[![:space:]]*}"}"
        artist="${artist%"${artist##*[![:space:]]}"}"
    elif [[ "$base" =~ ^(.*)\ -\ (.*)$ ]]; then
        title="${BASH_REMATCH[2]}"
        artist="${BASH_REMATCH[1]}"
        title="${title#"${title%%[![:space:]]*}"}"
        title="${title%"${title##*[![:space:]]}"}"
        artist="${artist#"${artist%%[![:space:]]*}"}"
        artist="${artist%"${artist##*[![:space:]]}"}"
    fi

    artists["$artist"]+="$title"$'\n'
done < <(find "$dir" -type f \( -name "*.mp4" -o -name "*.mkv" \) -print0)

> "$out"

for artist in $(printf '%s\n' "${!artists[@]}" | sort); do
    echo "$artist" >> "$out"
    printf '%s' "${artists["$artist"]}" | sort | while IFS= read -r title; do
        if [ -n "$title" ]; then
            echo "  $title" >> "$out"
        fi
    done
done

echo "Catalog created: $out"