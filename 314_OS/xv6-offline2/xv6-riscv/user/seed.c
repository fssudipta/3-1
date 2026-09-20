#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

int main(int argc, char*argv[])
{
    if(argc!=2){
        fprintf(2, "usage seed\n");
        exit(1);
    }
    int n=atoi(argv[1]);
    if(setSeed(n)<0){
        fprintf(2, "seed failed\n");
        exit(1);
    }
    printf("the seed has been set to %d\n");
    exit(0);
}