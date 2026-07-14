#!/usr/bin/bash
# Website Link Integrity Checker
# qwen3.7-plus

# Check if at least one argument (directory) is provided
if [ $# -lt 1 ]; then
    echo "Usage: $0 <directory> [cache_file_path]"
    exit 1
fi

dir="$1"
cache_file="${2:-cache.txt}"

# Check if directory exists
if [ ! -d "$dir" ]; then
    echo "Error: Directory '$dir' not found."
    exit 1
fi

# Declare associative array for cache
declare -A cache

# Load existing cache if it exists
if [ -f "$cache_file" ]; then
    while IFS=: read -r filepath timestamp; do
        # Skip the "Last updated:" line
        if [[ "$filepath" != "Last updated" && -n "$filepath" ]]; then
            cache["$filepath"]="$timestamp"
        fi
    done < "$cache_file"
fi

# Initialize counters
total_scanned=0
files_checked=0
cache_hits=0
total_links=0
broken_links=0

# Arrays to store results
declare -A broken_counts

# Get scan time
scan_time=$(date +'%Y-%m-%d %H:%M:%S')

# Find all HTML files
while IFS= read -r -d '' html_file; do
    ((total_scanned++))
    
    # Get current modification timestamp
    current_mtime=$(stat --format=%Y "$html_file" 2>/dev/null)
    
    # Check if file is in cache and unchanged
    if [ -n "${cache[$html_file]}" ] && [ "${cache[$html_file]}" = "$current_mtime" ]; then
        ((cache_hits++))
        continue
    fi
    
    # File is new or modified - need to scan it
    ((files_checked++))
    
    # Count broken links in this file
    file_broken=0
    
    # Extract all href values from <a href="..."> tags
    while IFS= read -r link; do
        # Extract the href value using sed
        target=$(echo "$link" | sed 's/.*href="\([^"]*\)".*/\1/')
        
        # Skip external links (http, https, mailto, #)
        if [[ "$target" == http* || "$target" == mailto* || "$target" == \#* ]]; then
            continue
        fi
        
        ((total_links++))
        
        # Resolve the target path relative to the HTML file's directory
        html_dir=$(dirname "$html_file")
        target_path="$html_dir/$target"
        
        # Normalize the path (remove ./ and resolve ../)
        target_path=$(realpath -m "$target_path" 2>/dev/null)
        
        # Check if the target file exists
        if [ ! -f "$target_path" ]; then
            ((file_broken++))
            ((broken_links++))
        fi
    done < <(grep -o '<a[^>]*href="[^"]*"' "$html_file" 2>/dev/null)
    
    # Store broken count for this file
    broken_counts["$html_file"]=$file_broken
    
    # Update cache with current timestamp
    cache["$html_file"]="$current_mtime"
    
done < <(find "$dir" -type f -name "*.html" -print0)

# Generate report
{
    echo "Scan time: $scan_time"
    echo "Directory: $(realpath "$dir")"
    echo ""
    echo "BROKEN LINK COUNTS:"
    
    # Print broken link counts for each file
    for file in $(printf '%s\n' "${!broken_counts[@]}" | sort); do
        echo "$file: ${broken_counts[$file]}"
    done
    
    echo ""
    echo "STATISTICS:"
    echo "Total HTML files scanned: $total_scanned"
    echo "Files checked: $files_checked ($cache_hits from cache)"
    echo "Total internal links: $total_links"
    echo "Broken links: $broken_links"
    echo ""
    echo "CACHE SUMMARY:"
    echo "Cache hits: $cache_hits"
    echo "Cache misses: $files_checked"
} > report.txt

# Update cache file
{
    echo "Last updated: $scan_time"
    for file in $(printf '%s\n' "${!cache[@]}" | sort); do
        echo "$file:${cache[$file]}"
    done
} > "$cache_file"

echo "Report generated: report.txt"
cat report.txt