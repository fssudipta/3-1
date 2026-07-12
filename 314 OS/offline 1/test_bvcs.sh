#!/usr/bin/env bash
# ==============================================================================
# chmod +x test_bvcs.sh 2205063.sh
# ./test_bvcs.sh "/run/media/sudipta/New Volume/3-1/314 OS/offline 1/2205063.sh"
# ==============================================================================

# Ensure target script path is provided
if [ -z "$1" ]; then
    echo -e "\033[1;31mError: Missing target script path.\033[0m"
    echo "Usage: $0 <path_to_your_bvcs_implementation.sh>"
    exit 1
fi

BVCS_SCRIPT=$(realpath "$1")

if [ ! -f "$BVCS_SCRIPT" ]; then
    echo -e "\033[1;31mError: Script file '$1' not found.\033[0m"
    exit 1
fi

# Define a function wrapper to reliably call your script without alias expansion issues
bvcs() {
    bash "$BVCS_SCRIPT" "$@"
}

# UI Formatting helpers
print_header() {
    echo -e "\n\033[1;35m========================================================================="
    echo -e " $1"
    echo -e "=========================================================================\033[0m"
}

print_cmd() {
    echo -e "\033[1;34m$ \033[0m$1"
}

# ------------------------------------------------------------------------------
# TASK 1: SCAFFOLDING & REPOSITORY INITIALIZATION
# ------------------------------------------------------------------------------
print_header "Task 1 Checkpoint: Scaffolding & Repository Initialization"

rm -rf /tmp/bvcs_task1 && mkdir /tmp/bvcs_task1 && cd /tmp/bvcs_task1 || exit

print_cmd "bvcs init"
bvcs init

print_cmd "ls -a .bvcs/"
ls -a .bvcs/

print_cmd "bvcs init (error path testing)"
bvcs init

print_cmd "(cd /tmp && bvcs status)"
(cd /tmp && bvcs status)

print_cmd "bvcs banana (unknown subcommand testing)"
bvcs banana


# ------------------------------------------------------------------------------
# TASK 2: STAGING FILES
# ------------------------------------------------------------------------------
print_header "Task 2 Checkpoint: Staging Files"

rm -rf /tmp/bvcs_task2 && mkdir /tmp/bvcs_task2 && cd /tmp/bvcs_task2 || exit

print_cmd "bvcs init"
bvcs init

print_cmd "bvcs add (no args error testing)"
bvcs add

print_cmd "echo 'hello' > greet.txt && echo 'world' > world.txt"
echo "hello" > greet.txt && echo "world" > world.txt

print_cmd "bvcs add greet.txt world.txt"
bvcs add greet.txt world.txt

print_cmd "bvcs add greet.txt (duplicate staging warning check)"
bvcs add greet.txt

print_cmd "bvcs add ghost.txt (non-existent file testing)"
bvcs add ghost.txt

print_cmd "cat .bvcs/staging"
cat .bvcs/staging


# ------------------------------------------------------------------------------
# TASK 3: CHECKING STATUS
# ------------------------------------------------------------------------------
print_header "Task 3 Checkpoint: Checking Status"

rm -rf /tmp/bvcs_task3 && mkdir /tmp/bvcs_task3 && cd /tmp/bvcs_task3 || exit

print_cmd "bvcs init"
bvcs init

print_cmd "bvcs status (clean working tree verification)"
bvcs status

print_cmd "echo 'hello' > greet.txt && echo 'world' > world.txt"
echo "hello" > greet.txt && echo "world" > world.txt

print_cmd "bvcs add greet.txt world.txt"
bvcs add greet.txt world.txt

print_cmd "echo '# Notes' > notes.md"
echo "# Notes" > notes.md

print_cmd "bvcs status"
bvcs status

print_cmd "Manually forging an object-store snapshot for state validation..."
mkdir -p .bvcs/objects/0001/files
cp greet.txt world.txt .bvcs/objects/0001/files/
echo "0001" > .bvcs/HEAD
> .bvcs/staging
echo "goodbye" >> greet.txt

print_cmd "bvcs add world.txt"
bvcs add world.txt

print_cmd "bvcs status (staged, modified, and untracked together)"
bvcs status


# ------------------------------------------------------------------------------
# TASK 4: MAKING A COMMIT
# ------------------------------------------------------------------------------
print_header "Task 4 Checkpoint: Making a Commit"

rm -rf /tmp/bvcs_task4 && mkdir /tmp/bvcs_task4 && cd /tmp/bvcs_task4 || exit

print_cmd "bvcs init"
bvcs init

print_cmd "echo ' hello ' > greet.txt && echo ' world ' > world.txt"
echo " hello " > greet.txt && echo " world " > world.txt

print_cmd "bvcs add greet.txt world.txt"
bvcs add greet.txt world.txt

print_cmd "bvcs commit (missing -m parameter test)"
bvcs commit

print_cmd "bvcs commit -m 'Initial commit'"
bvcs commit -m "Initial commit"

print_cmd "cat .bvcs/HEAD"
cat .bvcs/HEAD

print_cmd "cat .bvcs/log"
cat .bvcs/log

print_cmd "cat .bvcs/staging (should be truncated clean)"
cat .bvcs/staging

print_cmd "ls .bvcs/objects/0001/files/"
ls .bvcs/objects/0001/files/

print_cmd "bvcs status"
bvcs status

print_cmd "echo ' updated ' >> greet.txt"
echo " updated " >> greet.txt

print_cmd "bvcs status"
bvcs status

print_cmd "bvcs commit -m 'empty' (empty staging area test)"
bvcs commit -m "empty"


# ------------------------------------------------------------------------------
# TASK 5: VIEWING HISTORY
# ------------------------------------------------------------------------------
print_header "Task 5 Checkpoint: Viewing History (Logs)"

rm -rf /tmp/bvcs_task5 && mkdir /tmp/bvcs_task5 && cd /tmp/bvcs_task5 || exit

print_cmd "bvcs init"
bvcs init

print_cmd "bvcs log (no history state)"
bvcs log

print_cmd "echo ' hello ' > greet.txt && echo ' world ' > world.txt"
echo " hello " > greet.txt && echo " world " > world.txt

print_cmd "bvcs add greet.txt world.txt"
bvcs add greet.txt world.txt

print_cmd "bvcs commit -m 'Initial commit'"
bvcs commit -m "Initial commit"

print_cmd "bvcs add world.txt && bvcs commit -m 'Second commit'"
bvcs add world.txt && bvcs commit -m "Second commit"

print_cmd "bvcs log"
bvcs log


# ------------------------------------------------------------------------------
# TASK 6: VIEWING DIFFERENCES
# ------------------------------------------------------------------------------
print_header "Task 6 Checkpoint: Viewing Differences (Diff)"

rm -rf /tmp/bvcs_task6 && mkdir /tmp/bvcs_task6 && cd /tmp/bvcs_task6 || exit

print_cmd "bvcs init"
bvcs init

print_cmd "bvcs diff (no historic snapshots test)"
bvcs diff

print_cmd "echo ' hello ' > greet.txt && echo ' world ' > world.txt"
echo " hello " > greet.txt && echo " world " > world.txt

print_cmd "bvcs add greet.txt world.txt"
bvcs add greet.txt world.txt

print_cmd "bvcs commit -m 'Initial commit'"
bvcs commit -m "Initial commit"

print_cmd "bvcs add world.txt && bvcs commit -m 'Second commit'"
bvcs add world.txt && bvcs commit -m "Second commit"

print_cmd "echo ' goodbye ' >> greet.txt"
echo " goodbye " >> greet.txt

print_cmd "bvcs diff greet.txt"
bvcs diff greet.txt

print_cmd "bvcs diff world.txt"
bvcs diff world.txt

print_cmd "bvcs diff ghost.txt"
bvcs diff ghost.txt


# ------------------------------------------------------------------------------
# TASK 7: RESTORING FILES
# ------------------------------------------------------------------------------
print_header "Task 7 Checkpoint: Restoring Files"

rm -rf /tmp/bvcs_task7 && mkdir /tmp/bvcs_task7 && cd /tmp/bvcs_task7 || exit

print_cmd "bvcs init"
bvcs init

print_cmd "bvcs restore (missing argument check)"
bvcs restore

print_cmd "bvcs restore greet.txt (empty repository execution check)"
bvcs restore greet.txt

print_cmd "echo ' hello ' > greet.txt && echo ' world ' > world.txt"
echo " hello " > greet.txt && echo " world " > world.txt

print_cmd "bvcs add greet.txt world.txt"
bvcs add greet.txt world.txt

print_cmd "bvcs commit -m 'Initial commit'"
bvcs commit -m "Initial commit"

print_cmd "bvcs add world.txt && bvcs commit -m 'Second commit'"
bvcs add world.txt && bvcs commit -m "Second commit"

print_cmd "echo ' goodbye ' >> greet.txt"
echo " goodbye " >> greet.txt

print_cmd "bvcs restore greet.txt (answering 'y')"
echo "y" | bvcs restore greet.txt

print_cmd "cat greet.txt"
cat greet.txt

print_cmd "echo ' goodbye ' >> greet.txt"
echo " goodbye " >> greet.txt

print_cmd "bvcs restore greet.txt (answering 'n')"
echo "n" | bvcs restore greet.txt

print_cmd "bvcs restore ghost.txt"
bvcs restore ghost.txt


# ------------------------------------------------------------------------------
# EXTRA SUBCOMMAND CHECKS
# ------------------------------------------------------------------------------
print_header "Task 8 Checkpoint: Help Menu Subcommand"
print_cmd "bvcs help"
bvcs help


# ------------------------------------------------------------------------------
# END-TO-END WORKFLOW (SECTION 2 DESIGN REFERENCE)
# ------------------------------------------------------------------------------
print_header "Section 2: Integrated End-to-End Workflow Validation"

rm -rf /tmp/bvcs_e2e && mkdir /tmp/bvcs_e2e && cd /tmp/bvcs_e2e || exit
mkdir myproject && cd myproject || exit

print_cmd "bvcs init"
bvcs init

print_cmd "Generating structural content files..."
echo '#include <stdio.h>' > main.c
echo 'int helper() {}' > util.c
echo '# Notes' > notes.md

print_cmd "bvcs add main.c util.c"
bvcs add main.c util.c

print_cmd "bvcs status"
bvcs status

print_cmd "bvcs commit -m 'Initial commit'"
bvcs commit -m "Initial commit"

print_cmd "echo 'int main() {}' >> main.c"
echo 'int main() {}' >> main.c

print_cmd "bvcs status"
bvcs status

print_cmd "bvcs diff main.c"
bvcs diff main.c

print_cmd "bvcs restore main.c (interactive processing bypass)"
echo "y" | bvcs restore main.c

echo -e "\n\033[1;32m========================================================================="
echo -e " Automated Pipeline Finished Execution."
echo -e " Verify terminal outputs line-by-line with pdf requirements."
echo -e "=========================================================================\033[0m"
