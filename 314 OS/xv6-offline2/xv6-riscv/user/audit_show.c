#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

static char *
syscall_name(int num)
{
  switch(num){
  case 1:  return "fork";
  case 2:  return "exit";
  case 3:  return "wait";
  case 4:  return "pipe";
  case 5:  return "read";
  case 6:  return "kill";
  case 7:  return "exec";
  case 8:  return "fstat";
  case 9:  return "chdir";
  case 10: return "dup";
  case 11: return "getpid";
  case 12: return "sbrk";
  case 13: return "sleep";
  case 14: return "uptime";
  case 15: return "open";
  case 16: return "write";
  case 17: return "mknod";
  case 18: return "unlink";
  case 19: return "link";
  case 20: return "mkdir";
  case 21: return "close";
  case 22: return "history";
  case 23: return "trace";
  case 24: return "getAuditTrail";
  default: return "unknown";
  }
}

int
main(int argc, char *argv[])
{
  struct audit_trail at;
  int i;

  if(getAuditTrail(&at) < 0){
    fprintf(2, "audit_show: getAuditTrail failed\n");
    exit(1);
  }

  printf("-- Recent Syscalls --\n");
  for(i = 0; i < at.count; i++){
    printf("%d. Syscall #%d (%s) -> Ret: %d\n",
           i + 1,
           at.records[i].syscall_num,
           syscall_name(at.records[i].syscall_num),
           at.records[i].return_val);
  }

  exit(0);
}