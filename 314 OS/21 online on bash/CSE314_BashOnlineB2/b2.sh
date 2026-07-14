#!/usr/bin/bash
# File Deduplicator
# qwen

# Check arguments
if [ $# -ne 1 ]; then
    echo "Usage: $0 <target_directory>"
    exit 1
fi

target_dir="$1"

if [ ! -d "$target_dir" ]; then
    echo "Error: Directory '$target_dir' not found."
    exit 1
fi

# Step 1: Collect all files and group them by size
declare -A size_groups
total_files=0

while IFS= read -r -d '' file; do
    ((total_files++))
    size=$(stat --format=%s "$file" 2>/dev/null)
    if [ -n "$size" ]; then
        size_groups["$size"]+="$file"$'\n'
    fi
done < <(find "$target_dir" -type f -print0)

# Step 2: For groups with more than one file of the same size,
# compute MD5 checksums and group by hash
declare -A hash_groups

for size in "${!size_groups[@]}"; do
    # Count how many files share this size
    count=0
    while IFS= read -r f; do
        [ -n "$f" ] && ((count++))
    done <<< "${size_groups[$size]}"
    
    # Only compute MD5 if there are multiple files with same size
    # (different sizes cannot be duplicates - saves computation!)
    if [ "$count" -gt 1 ]; then
        while IFS= read -r f; do
            [ -z "$f" ] && continue
            hash=$(md5sum "$f" | cut -d ' ' -f 1)
            hash_groups["$hash"]+="$f"$'\n'
        done <<< "${size_groups[$size]}"
    fi
done

# Step 3: Remove duplicates (keep the first file of each hash group)
duplicates_found=0
space_saved=0

for hash in "${!hash_groups[@]}"; do
    first_file=""
    while IFS= read -r f; do
        [ -z "$f" ] && continue
        if [ -z "$first_file" ]; then
            # First file with this hash - keep it
            first_file="$f"
        else
            # Duplicate - delete it
            file_size=$(stat --format=%s "$f" 2>/dev/null)
            rm -f "$f"
            ((duplicates_found++))
            ((space_saved += file_size))
        fi
    done <<< "${hash_groups[$hash]}"
done

# Step 4: Generate report
space_saved_mb=$(awk "BEGIN {printf \"%.2f\", $space_saved/1024/1024}")

{
    echo "Total files scanned: $total_files"
    echo "Duplicates found: $duplicates_found"
    echo "Space saved: $space_saved_mb MB"
} > "$target_dir/Report.txt"

echo "Deduplication complete. Report saved to $target_dir/Report.txt"
cat "$target_dir/Report.txt"