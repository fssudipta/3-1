#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

int main(int argc, char *argv[])
{
    int elapsed;
    elapsed=readStopwatch();
    if(elapsed<0){
        printf("Stopwatch not started!\n");
        exit(0);
    }
    printf("Elapsed time: %d ticks\n", elapsed);
    exit(0);
}