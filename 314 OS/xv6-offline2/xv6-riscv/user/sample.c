#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"
#include "kernel/array.h"

int main(int argc, char * argv[])
{
    if(argc<3){
        fprintf(2, "usage sample k len\n");
        exit(1);
    }
    int k=atoi(argv[1]);
    int len=atoi(argv[2]);

    struct array arr;
    memset(&arr, 0, sizeof(arr));
    arr.len=len;

    for(int i=0; i<len; i++){
        if(i+3<argc) arr.array[i]=atoi(argv[i+3]);
        else arr.array[i]=i+1;
    }
    if(sample(&arr, k)==0){
        fprintf(2, "sample failed\n");
        exit(1);
    }

    printf("sample elements are [");
    for(int i=0; i<k; i++) printf("%d%s", arr.selected[i], (i==k-1)?"":", ");
    printf("]\n");
    exit(0);
}