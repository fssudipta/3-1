#!/usr/bin/bash

#bvcs() {
#    bash "/run/media/sudipta/New Volume1/3-1/314 OS/offline 1/2205063.sh" "$@"
#}
usage(){
    cat<<EOF
Usage: bvcs <subcommand> [OPTIONS]

Subcommands:
    init                    Initialize a new BVCS repository
    add <file>...           Stage one or more files for the next commit
    status                  Show staged, modified, and untracked files
    commit -m <msg>         Save a snapshot of all staged files
    log                     Display the full commit history
    diff [file]             Compare working copy to the latest commit
    restore <file>          Restore a file from the latest commit
    help                    Show this help
EOF
}

check_repo() {
    if [ ! -d ".bvcs" ]; then
        echo "Error: Not a BVCS repository. Run 'init' first."
        exit 1
    fi
}

init_repo() {
    if [ -d ".bvcs" ]; then
        echo "Error: BVCS repository already exists."
        exit 1
    fi
    
    mkdir -p .bvcs/objects
    
    touch .bvcs/staging
    touch .bvcs/log
    touch .bvcs/HEAD
    
    echo "Initialized empty BVCS repository."
}

add_files(){
    if [ $# -eq 0 ]; then
        echo "Error: No files specified."
        exit 1
    fi

    for file in "$@"; do
        if [ ! -e "$file" ]; then
            echo "Error: '$file' not found."
            continue
        fi 
        
        if grep -q "^$file$" .bvcs/staging 2>/dev/null; then
            echo "Already staged: $file"
            continue
        fi

        echo "$file" >> .bvcs/staging
        echo "Staged: $file"
    done
}

show_status() {
    # Staged
    staged=()
    while IFS= read -r line || [ -n "$line" ]; do
        [ -n "$line" ] && staged+=("$line")
    done < .bvcs/staging 2>/dev/null

    head_id=$(cat .bvcs/HEAD 2>/dev/null || echo "")
    modified=()
    tracked=()

    if [ -n "$head_id" ]; then
        snapshot_dir=".bvcs/objects/$head_id/files"
        if [ -d "$snapshot_dir" ]; then
            while IFS= read -r f; do
                [ -n "$f" ] && tracked+=("$f")
            done < <(find "$snapshot_dir" -type f -printf '%P\n' 2>/dev/null | sort)

            for f in "${tracked[@]}"; do
                if printf '%s\n' "${staged[@]}" | grep -q "^$f$"; then
                    continue
                fi
                snap_file="$snapshot_dir/$f"
                if [ -f "$f" ] && ! cmp -s "$f" "$snap_file" 2>/dev/null; then
                    modified+=("$f")
                fi
            done
        fi
    fi

    # Untracked
    untracked=()
    while IFS= read -r file; do
        [ -z "$file" ] && continue
        if printf '%s\n' "${staged[@]}" | grep -q "^$file$"; then continue; fi
        if printf '%s\n' "${tracked[@]}" | grep -q "^$file$"; then continue; fi
        untracked+=("$file")
    done < <(find . -type f -not -path './.bvcs/*' 2>/dev/null | sed 's|^\./||' | sort)

    if [ ${#staged[@]} -eq 0 ] && [ ${#modified[@]} -eq 0 ] && [ ${#untracked[@]} -eq 0 ]; then
        echo "Nothing to commit, working tree clean."
        return
    fi

    #print handlers
    [ ${#staged[@]} -gt 0 ] && {
        echo "Staged for commit:"
        printf '\t%s\n' "${staged[@]}"
        echo
    }
    [ ${#modified[@]} -gt 0 ] && {
        echo "Modified (not staged):"
        printf '\t%s\n' "${modified[@]}"
        echo
    }
    [ ${#untracked[@]} -gt 0 ] && {
        echo "Untracked files:"
        printf '\t%s\n' "${untracked[@]}"
        echo
    }
}
#CHECK THE PATHS IT'S ALL WRONG
do_commit() {
    message=""
    if [ "$1" = "-m" ] && [ $# -ge 2 ]; then
        message="$2"
    else 
        echo "Error: Commit message required. Use -m \"message\"."
        exit 1
    fi
    if [ -z "$message" ]; then 
        echo "Error: Commit message required. Use -m \"message\"."
        exit 1
    fi 

    if [ ! -s .bvcs/staging ]; then
        echo "Error: Nothing to commit."
        exit 1
    fi

    if [ -s .bvcs/log ]; then
        last_id=$(wc -l < .bvcs/log)
        next_id=$(printf "%04d" $((last_id + 1)))
    else 
        next_id="0001"
    fi

    commit_dir=".bvcs/objects/$next_id"
    mkdir -p "$commit_dir/files"

    head_id=$(cat .bvcs/HEAD 2>/dev/null || echo "")
    if [ -n "$head_id" ]; then 
        prev_files=".bvcs/objects/$head_id/files"
        if [ -d "$prev_files" ]; then
            cp -r "$prev_files/." "$commit_dir/files/" 2>/dev/null || true
        fi
    fi

    num_files=$(wc -l < .bvcs/staging)

    while IFS= read -r file|| [ -n "$file" ]; do
        if [ -n "$file" ]; then
            dest="$commit_dir/files/$file"  #debugged
            mkdir -p "$(dirname "$dest")"
            cp "$file" "$dest"
        fi
    done < .bvcs/staging

    echo "$message" > "$commit_dir/message"
    date +"%Y-%m-%d %H:%M:%S" > "$commit_dir/timestamp"

    timestamp=$(cat "$commit_dir/timestamp")
    echo "$next_id|$timestamp|$message" >> .bvcs/log

    echo "$next_id" > .bvcs/HEAD

    > .bvcs/staging

    echo "[$next_id] $message"
    echo "$num_files file(s) committed."
}

show_log(){
    if [ ! -s .bvcs/log ]; then
        echo "No commits yet."
        return
    fi

    tac .bvcs/log | while IFS='|' read -r id ts msg; do
        echo "commit $id"
        echo "Date: $ts"
        echo "Message: $msg"
        echo
    done
}

show_diff() {
    head_id=$(cat .bvcs/HEAD 2>/dev/null || echo "")
    if [ -z "$head_id" ]; then
        echo "Error: No commits yet."
        exit 1
    fi
    snapshot_dir=".bvcs/objects/$head_id/files"
    if [ $# -eq 1 ]; then 
        file="$1"
        snap_file="$snapshot_dir/$file"
        if [ ! -f "$snap_file" ]; then
            echo "Error: '$file' is not tracked."
            exit 1
        fi
        if cmp -s "$file" "$snap_file" 2>/dev/null; then
            echo "$file: no changes."
        else
            diff -u --label "$snap_file" --label "$file" "$snap_file" "$file"
        fi
    else 
        tracked_files=()
        tmp_track=$(mktemp)
        find "$snapshot_dir" -type f -printf '%P\n' | sort > "$tmp_track"
        while IFS= read -r f; do
            if [ -n "$f" ]; then
                tracked_files+=("$f")
            fi
        done < "$tmp_track"
        rm -f "$tmp_track"
        for f in "${tracked_files[@]}"; do
            snap_file="$snapshot_dir/$f"
            if [ ! -f "$f" ] || cmp -s "$f" "$snap_file" 2>/dev/null; then
                echo "$f: no changes."
            else 
                diff -u --label "$snap_file" --label "$f" "$snap_file" "$f"     #debugged
            fi
        done
    fi
}

restore_file(){
    if [ $# -eq 0 ]; then 
        echo "Error: No file specified."
        exit 1
    fi
    file="$1"
    head_id=$(cat .bvcs/HEAD 2>/dev/null || echo "")
    if [ -z "$head_id" ]; then 
        echo "Error: no commits yet."
        exit 1
    fi

    snap_file=".bvcs/objects/$head_id/files/$file"
    if [ ! -f "$snap_file" ]; then 
        echo "Error: '$file' not found in commit $head_id."
        exit 1
    fi 
    echo -n "Restore '$file' from commit $head_id? [y/n]: "
    read -r ans
    if [[ "$ans" == [yY] ]]; then
        mkdir -p "$(dirname "$file")"
        cp "$snap_file" "$file"
        echo "Restored: $file"
    else 
        echo "Aborted"
    fi
}

if [ $# -eq 0 ]; then
    usage
    exit 0
fi

subcmd=$1
shift

case $subcmd in
    init)
        init_repo
        ;;
    help)
        usage
        ;;
    *)
        check_repo
        case $subcmd in
            add)
                add_files "$@"
                ;;
            status)
                show_status
                ;;
            commit)
                do_commit "$@"
                ;;
            log)
                show_log
                ;;
            diff)
                show_diff "$@"
                ;;
            restore)
                restore_file "$@"
                ;;
            *)
                echo "Error: Unknown subcommand '$subcmd'."
                exit 1
                ;;
        esac
        ;;
esac

