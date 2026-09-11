#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

int main(int argc, char *argv[])
{
    if(startStopwatch()<0)
    {
        fprintf(2, "watch_start: failed\n");
        exit(1);
    }
    printf("Stopwatch started\n");
    exit(0);
}