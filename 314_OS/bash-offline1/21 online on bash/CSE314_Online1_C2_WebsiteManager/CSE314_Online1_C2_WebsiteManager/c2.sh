#!/usr/bin/bash
# Website Deployment Packager

if [ $# -ne 1 ]; then
    echo "Usage: $0 <website_dir>"
    exit 1
fi

src="$1"
deploy="deploy23"

rm -rf "$deploy"
mkdir -p "$deploy" "$deploy/assets/css" "$deploy/assets/js" "$deploy/assets/images"

# Copy files
find "$src" -type f \( -name "*.html" -o -name "*.htm" \) | while IFS= read -r file; do
    cp "$file" "$deploy/"
done

find "$src" -type f -name "*.css" | while IFS= read -r file; do
    cp "$file" "$deploy/assets/css/"
done

find "$src" -type f -name "*.js" | while IFS= read -r file; do
    cp "$file" "$deploy/assets/js/"
done

find "$src" -type f \( -name "*.jpg" -o -name "*.png" -o -name "*.gif" -o -name "*.svg" \) | while IFS= read -r file; do
    cp "$file" "$deploy/assets/images/"
done

for html in "$deploy"/*.html "$deploy"/*.htm; do
    [ -f "$html" ] || continue
    
    sed -i 's|href="[^"]*\([^/"]*\.css\)"|href="assets/css/\1"|g' "$html"
    sed -i 's|src="[^"]*\([^/"]*\.js\)"|src="assets/js/\1"|g' "$html"
    sed -i 's|src="[^"]*\([^/"]*\.\(jpg\|png\|gif\|svg\)\)"|src="assets/images/\1"|g' "$html"
done

echo "Deployment package created in $deploy/"