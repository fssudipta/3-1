#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

#define NSLEEPS 40

static uint64
parse_u64(const char *s)
{
  uint64 n = 0;
  while(*s >= '0' && *s <= '9')
  {
    n = n * 10 + (*s++ - '0');
  }
  return n;
}

static void
work(uint64 iters, int do_sleep)
{
  volatile uint64 acc = 0;
  uint64 step = (iters / NSLEEPS) ? (iters / NSLEEPS) : 1;

  for (uint64 i = 0; i < iters; i++)
  {
    acc += i;
    if (do_sleep && (i % step) == 0 && i != 0)
      sleep(1); // at most NSLEEPS sleeps for the whole run
  }
}

int main(int argc, char *argv[])
{
  if (argc != 3)
  {
    printf("usage: dummyproc <tickets> <iterations>\n");
    exit(1);
  }

  int tickets = atoi(argv[1]);
  uint64 iters = parse_u64(argv[2]);

  if (settickets(tickets) < 0)
    printf("dummyproc: settickets(%d) failed, using default\n", tickets);

  int pid = fork();
  if (pid < 0)
  {
    printf("dummyproc: fork failed\n");
    exit(1);
  }
  if (pid == 0)
  {
    work(iters, 1); // child yields voluntarily -> triggers PROMO
    exit(0);
  }
  work(iters, 0); // parent is pure CPU -> triggers DEMO
  wait(0);
  exit(0);
}