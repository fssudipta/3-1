#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/pstat.h"
#include "user/user.h"

int main(int argc, char *argv[])
{
  struct pstat pst;
  int i;

  if (getpinfo(&pst) < 0)
  {
    fprintf(2, "testprocinfo: getpinfo failed\n");
    exit(1);
  }

  printf("PID\tIn Use\tIn Q\tWaiting\tRunning\tTimes\tOrig.\tCurr.\tq0 \tq1\n");
  printf("\t\t\ttime\ttime\tsched.\ttix\ttix\tticks\tticks\n");
  for (i = 0; i < NPROC; i++)
  {
    if (pst.pid[i] == 0) // do not print empty slots
      continue;
    printf("%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\t%d\n",
           pst.pid[i],
           pst.inuse[i],
           pst.inQ[i],
           pst.waiting_time[i],
           pst.running_time[i],
           pst.times_scheduled[i],
           pst.tickets_original[i],
           pst.tickets_current[i],
           pst.queue_ticks[i][0],
           pst.queue_ticks[i][1]);
  }
  exit(0);
}
