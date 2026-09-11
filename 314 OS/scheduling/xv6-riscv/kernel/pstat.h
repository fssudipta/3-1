
#ifndef _PSTAT_H_
#define _PSTAT_H_
#include "param.h"

struct pstat {
  int pid[NPROC];              // process ID of each process
  int inuse[NPROC];            // whether this proc slot is in use (1 or 0)
  int inQ[NPROC];              // current queue of the process
  int waiting_time[NPROC];     // ticks spent waiting before being scheduled
  int running_time[NPROC];     // ticks spent before time slice was used
  int times_scheduled[NPROC];  // total times this process was scheduled
  int tickets_original[NPROC]; // tickets originally assigned
  int tickets_current[NPROC];  // tickets currently held
  uint queue_ticks[NPROC][2];  // total ticks spent in each queue
};

#endif // _PSTAT_H_