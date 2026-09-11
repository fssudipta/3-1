#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"
#include "kernel/syscall.h"

int
main(int argc, char *argv[])
{
  struct syscall_stat st;
  int i, start, end;

  if(argc == 1){
    start = 1;
    end = 23;
  } else if(argc == 2){
    start = end = atoi(argv[1]);
    if(start <= 0 || start > 23){
      fprintf(2, "Usage: history [sys_call_num]\n");
      exit(1);
    }
  } else {
    fprintf(2, "Usage: history [sys_call_num]\n");
    exit(1);
  }

  for(i = start; i <= end; i++){
    if(history(i, &st) < 0){
      fprintf(2, "history: failed for %d\n", i);
      continue;
    }
    printf("%d: syscall: %s, #: %d, time: %d\n",
           i, st.syscall_name, st.count, st.accum_time);
  }
  exit(0);
}

//sudipta