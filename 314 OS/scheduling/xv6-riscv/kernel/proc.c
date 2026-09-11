#include "types.h"
#include "param.h"
#include "memlayout.h"
#include "riscv.h"
#include "spinlock.h"
#include "proc.h"
#include "defs.h"
// sudipta : include userspace process stat struct def
#include "pstat.h"

struct cpu cpus[NCPU];
// sudipta : flobal flag to toggle colored output
int print_logs = 1;

// sudipta : multi cpu scheduler sync lock, prng state, rr cursor, last aging tick
static struct spinlock sched_lock;
static uint rand_state = 1;
static int rr_idx = 0;
static uint last_age_tick = 0;

// sudipta: pseudo-random number generator using Linear Congruential Generator (LCG)
static uint
rand_next(void)
{
  rand_state = rand_state * 1664525u + 1013904223u;
  return rand_state;
}

// sudipta: Returns uniform random integer in range (0, n]
static int
rand_range(int n)
{
  if (n <= 0)
    return 1;
  return (rand_next() % (uint)n) + 1;
}

// sudipta: Returns maximum allowed execution time slice ticks for target queue
static int
time_limit(int q)
{
  return (q == 0) ? TIME_LIMIT_0 : TIME_LIMIT_1;
}

struct proc proc[NPROC];

struct proc *initproc;

int nextpid = 1;
struct spinlock pid_lock;

extern void forkret(void);
static void freeproc(struct proc *p);

extern char trampoline[]; // trampoline.S

// helps ensure that wakeups of wait()ing
// parents are not lost. helps obey the
// memory model when using p->parent.
// must be acquired before any p->lock.
struct spinlock wait_lock;

// Allocate a page for each process's kernel stack.
// Map it high in memory, followed by an invalid
// guard page.
void proc_mapstacks(pagetable_t kpgtbl)
{
  struct proc *p;

  for (p = proc; p < &proc[NPROC]; p++)
  {
    char *pa = kalloc();
    if (pa == 0)
      panic("kalloc");
    uint64 va = KSTACK((int)(p - proc));
    kvmmap(kpgtbl, va, (uint64)pa, PGSIZE, PTE_R | PTE_W);
  }
}

// initialize the proc table.
void procinit(void)
{
  struct proc *p;

  initlock(&pid_lock, "nextpid");
  initlock(&wait_lock, "wait_lock");
  // sudipta: Initialize scheduler spinlock for multi-CPU synchronization
  initlock(&sched_lock, "sched");
  for (p = proc; p < &proc[NPROC]; p++)
  {
    initlock(&p->lock, "proc");
    p->state = UNUSED;
    p->kstack = KSTACK((int)(p - proc));
  }
}

// Must be called with interrupts disabled,
// to prevent race with process being moved
// to a different CPU.
int cpuid()
{
  int id = r_tp();
  return id;
}

// Return this CPU's cpu struct.
// Interrupts must be disabled.
struct cpu *
mycpu(void)
{
  int id = cpuid();
  struct cpu *c = &cpus[id];
  return c;
}

// Return the current struct proc *, or zero if none.
struct proc *
myproc(void)
{
  push_off();
  struct cpu *c = mycpu();
  struct proc *p = c->proc;
  pop_off();
  return p;
}

int allocpid()
{
  int pid;

  acquire(&pid_lock);
  pid = nextpid;
  nextpid = nextpid + 1;
  release(&pid_lock);

  return pid;
}

// Look in the process table for an UNUSED proc.
// If found, initialize state required to run in the kernel,
// and return with p->lock held.
// If there are no free procs, or a memory allocation fails, return 0.
static struct proc *
allocproc(void)
{
  struct proc *p;

  for (p = proc; p < &proc[NPROC]; p++)
  {
    acquire(&p->lock);
    if (p->state == UNUSED)
    {
      goto found;
    }
    else
    {
      release(&p->lock);
    }
  }
  return 0;

found:
  p->pid = allocpid();
  p->state = USED;

  // Allocate a trapframe page.
  if ((p->trapframe = (struct trapframe *)kalloc()) == 0)
  {
    freeproc(p);
    release(&p->lock);
    return 0;
  }

  // An empty user page table.
  p->pagetable = proc_pagetable(p);
  if (p->pagetable == 0)
  {
    freeproc(p);
    release(&p->lock);
    return 0;
  }

  // Set up new context to start executing at forkret,
  // which returns to user space.
  memset(&p->context, 0, sizeof(p->context));
  p->context.ra = (uint64)forkret;
  p->context.sp = p->kstack + PGSIZE;

  // MLFQ
  // sudipta: Initialize MLFQ statistics and queue placement
  p->queue = 0;
  p->tickets_original = DEFAULT_TICKETS;
  p->tickets_current = DEFAULT_TICKETS;
  p->ticks_used = 0;
  p->slice_left = 0;
  p->waiting_time = 0;
  p->running_time = 0;
  p->times_scheduled = 0;
  p->queue_ticks[0] = 0;
  p->queue_ticks[1] = 0;
  p->wait_start = 0;

  return p;
}

// free a proc structure and the data hanging from it,
// including user pages.
// p->lock must be held.
static void
freeproc(struct proc *p)
{
  if (p->trapframe)
    kfree((void *)p->trapframe);
  p->trapframe = 0;
  if (p->pagetable)
    proc_freepagetable(p->pagetable, p->sz);
  p->pagetable = 0;
  p->sz = 0;
  p->pid = 0;
  p->parent = 0;
  p->name[0] = 0;
  p->chan = 0;
  p->killed = 0;
  p->xstate = 0;
  // sudipta: Reset MLFQ statistics and queue fields on proc cleanup
  p->queue = 0;
  p->tickets_original = 0;
  p->tickets_current = 0;
  p->ticks_used = 0;
  p->slice_left = 0;
  p->waiting_time = 0;
  p->running_time = 0;
  p->times_scheduled = 0;
  p->queue_ticks[0] = 0;
  p->queue_ticks[1] = 0;
  p->wait_start = 0;
  p->state = UNUSED;
}

// Create a user page table for a given process, with no user memory,
// but with trampoline and trapframe pages.
pagetable_t
proc_pagetable(struct proc *p)
{
  pagetable_t pagetable;

  // An empty page table.
  pagetable = uvmcreate();
  if (pagetable == 0)
    return 0;

  // map the trampoline code (for system call return)
  // at the highest user virtual address.
  // only the supervisor uses it, on the way
  // to/from user space, so not PTE_U.
  if (mappages(pagetable, TRAMPOLINE, PGSIZE,
               (uint64)trampoline, PTE_R | PTE_X) < 0)
  {
    uvmfree(pagetable, 0);
    return 0;
  }

  // map the trapframe page just below the trampoline page, for
  // trampoline.S.
  if (mappages(pagetable, TRAPFRAME, PGSIZE,
               (uint64)(p->trapframe), PTE_R | PTE_W) < 0)
  {
    uvmunmap(pagetable, TRAMPOLINE, 1, 0);
    uvmfree(pagetable, 0);
    return 0;
  }

  return pagetable;
}

// Free a process's page table, and free the
// physical memory it refers to.
void proc_freepagetable(pagetable_t pagetable, uint64 sz)
{
  uvmunmap(pagetable, TRAMPOLINE, 1, 0);
  uvmunmap(pagetable, TRAPFRAME, 1, 0);
  uvmfree(pagetable, sz);
}

// a user program that calls exec("/init")
// assembled from ../user/initcode.S
// od -t xC ../user/initcode
uchar initcode[] = {
    0x17, 0x05, 0x00, 0x00, 0x13, 0x05, 0x45, 0x02,
    0x97, 0x05, 0x00, 0x00, 0x93, 0x85, 0x35, 0x02,
    0x93, 0x08, 0x70, 0x00, 0x73, 0x00, 0x00, 0x00,
    0x93, 0x08, 0x20, 0x00, 0x73, 0x00, 0x00, 0x00,
    0xef, 0xf0, 0x9f, 0xff, 0x2f, 0x69, 0x6e, 0x69,
    0x74, 0x00, 0x00, 0x24, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00};

// Set up first user process.
void userinit(void)
{
  struct proc *p;

  p = allocproc();
  initproc = p;

  // allocate one user page and copy initcode's instructions
  // and data into it.
  uvmfirst(p->pagetable, initcode, sizeof(initcode));
  p->sz = PGSIZE;

  // prepare for the very first "return" from kernel to user.
  p->trapframe->epc = 0;     // user program counter
  p->trapframe->sp = PGSIZE; // user stack pointer

  safestrcpy(p->name, "initcode", sizeof(p->name));
  p->cwd = namei("/");

  p->state = RUNNABLE;

  release(&p->lock);
}

// Grow or shrink user memory by n bytes.
// Return 0 on success, -1 on failure.
int growproc(int n)
{
  uint64 sz;
  struct proc *p = myproc();

  sz = p->sz;
  if (n > 0)
  {
    if ((sz = uvmalloc(p->pagetable, sz, sz + n, PTE_W)) == 0)
    {
      return -1;
    }
  }
  else if (n < 0)
  {
    sz = uvmdealloc(p->pagetable, sz, sz + n);
  }
  p->sz = sz;
  return 0;
}

// Create a new process, copying the parent.
// Sets up child kernel stack to return as if from fork() system call.
int fork(void)
{
  int i, pid;
  struct proc *np;
  struct proc *p = myproc();

  // Allocate process.
  if ((np = allocproc()) == 0)
  {
    return -1;
  }

  // Copy user memory from parent to child.
  if (uvmcopy(p->pagetable, np->pagetable, p->sz) < 0)
  {
    freeproc(np);
    release(&np->lock);
    return -1;
  }
  np->sz = p->sz;

  // copy saved user registers.
  *(np->trapframe) = *(p->trapframe);

  // Cause fork to return 0 in the child.
  np->trapframe->a0 = 0;

  // increment reference counts on open file descriptors.
  for (i = 0; i < NOFILE; i++)
    if (p->ofile[i])
      np->ofile[i] = filedup(p->ofile[i]);
  np->cwd = idup(p->cwd);

  safestrcpy(np->name, p->name, sizeof(p->name));

  // sudipta: Inherit parent tickets and initialize MLFQ fields for child
  np->tickets_original = p->tickets_original;
  np->tickets_current = p->tickets_current;
  np->queue = 0; // new process starts in queue 0
  np->ticks_used = 0;
  np->slice_left = 0;

  pid = np->pid;

  release(&np->lock);

  acquire(&wait_lock);
  np->parent = p;
  release(&wait_lock);

  acquire(&np->lock);
  np->state = RUNNABLE;
  // sudipta: Timestamp wait arrival for aging track
  np->wait_start = ticks; // unlocked read
  release(&np->lock);

  return pid;
}

// Pass p's abandoned children to init.
// Caller must hold wait_lock.
void reparent(struct proc *p)
{
  struct proc *pp;

  for (pp = proc; pp < &proc[NPROC]; pp++)
  {
    if (pp->parent == p)
    {
      pp->parent = initproc;
      wakeup(initproc);
    }
  }
}

// Exit the current process.  Does not return.
// An exited process remains in the zombie state
// until its parent calls wait().
void exit(int status)
{
  struct proc *p = myproc();

  if (p == initproc)
    panic("init exiting");

  // Close all open files.
  for (int fd = 0; fd < NOFILE; fd++)
  {
    if (p->ofile[fd])
    {
      struct file *f = p->ofile[fd];
      fileclose(f);
      p->ofile[fd] = 0;
    }
  }

  begin_op();
  iput(p->cwd);
  end_op();
  p->cwd = 0;

  acquire(&wait_lock);

  // Give any children to init.
  reparent(p);

  // Parent might be sleeping in wait().
  wakeup(p->parent);

  acquire(&p->lock);

  p->xstate = status;
  p->state = ZOMBIE;

  release(&wait_lock);

  // Jump into the scheduler, never to return.
  sched();
  panic("zombie exit");
}

// Wait for a child process to exit and return its pid.
// Return -1 if this process has no children.
int wait(uint64 addr)
{
  struct proc *pp;
  int havekids, pid;
  struct proc *p = myproc();

  acquire(&wait_lock);

  for (;;)
  {
    // Scan through table looking for exited children.
    havekids = 0;
    for (pp = proc; pp < &proc[NPROC]; pp++)
    {
      if (pp->parent == p)
      {
        // make sure the child isn't still in exit() or swtch().
        acquire(&pp->lock);

        havekids = 1;
        if (pp->state == ZOMBIE)
        {
          // Found one.
          pid = pp->pid;
          if (addr != 0 && copyout(p->pagetable, addr, (char *)&pp->xstate,
                                   sizeof(pp->xstate)) < 0)
          {
            release(&pp->lock);
            release(&wait_lock);
            return -1;
          }
          freeproc(pp);
          release(&pp->lock);
          release(&wait_lock);
          return pid;
        }
        release(&pp->lock);
      }
    }

    // No point waiting if we don't have any children.
    if (!havekids || killed(p))
    {
      release(&wait_lock);
      return -1;
    }

    // Wait for a child to exit.
    sleep(p, &wait_lock); // DOC: wait-sleep
  }
}

// Per-CPU process scheduler.
// Each CPU calls scheduler() after setting itself up.
// Scheduler never returns.  It loops, doing:
//  - choose a process to run.
//  - swtch to start running that process.
//  - eventually that process transfers control
//    via swtch back to the scheduler.

// sudipta: Promote processes waiting in Queue 1 to Queue 0 if waiting time exceeds WAIT_THRESH
static void
do_aging(void)
{
  struct proc *p;
  uint now = ticks;

  if (now == last_age_tick)
    return;
  last_age_tick = now;
  for (p = proc; p < &proc[NPROC]; p++)
  {
    acquire(&p->lock);
    if (p->state == RUNNABLE && p->queue == 1)
    {
      uint waited = now - p->wait_start;
      if (waited >= WAIT_THRESH)
      {
        if (print_logs)
          printf("\033[33mBOOST: Process %d (%s) waited for %d ticks, promoted to queue 0\033[0m\n",
                 p->pid, p->name, waited);
        p->queue = 0;
        p->ticks_used = 0;
        p->slice_left = 0;
        p->wait_start = now;
      }
    }
    release(&p->lock);
  }
}

// sudipta: Select a RUNNABLE process from Queue 0 using ticket lottery (returns with p->lock held)
static struct proc *
lottery_select(void)
{
  struct proc *p;
  struct proc *winner = 0;
  int total = 0;
  int nrunnable = 0;
  int r, running, won_with;

  // Pass 1: how many runnable processes are in queue 0, and how many
  // tickets do they currently hold in total
  for (p = proc; p < &proc[NPROC]; p++)
  {
    acquire(&p->lock);
    if (p->state == RUNNABLE && p->queue == 0)
    {
      nrunnable++;
      total += p->tickets_current;
    }
    release(&p->lock);
  }

  if (nrunnable == 0)
    return 0;

  if (total == 0)
  {
    for (p = proc; p < &proc[NPROC]; p++)
    {
      acquire(&p->lock);
      if (p->state == RUNNABLE && p->queue == 0)
      {
        p->tickets_current = p->tickets_original;
        total += p->tickets_current;
      }
      release(&p->lock);
    }
    if (total <= 0)
      return 0; // everyone has 0 original tickets
  }

  // Draw r uniformly from (0, total] and walk until the running sum reaches it.
  r = rand_range(total);
  running = 0;

  for (p = proc; p < &proc[NPROC]; p++)
  {
    acquire(&p->lock);
    if (p->state == RUNNABLE && p->queue == 0)
    {
      running += p->tickets_current;
      if (running >= r)
      {
        won_with = p->tickets_current;
        if (p->tickets_current > 0)
          p->tickets_current--; // winning consumes one ticket
        p->ticks_used = 0;
        p->slice_left = time_limit(0); // fresh turn at queue 0
        if (print_logs)
          printf("\033[36mLOTTERY: Process %d (%s) won in queue 0 with tickets %d\033[0m\n",
                 p->pid, p->name, won_with);
        winner = p;
        break; // returns with p->lock held
      }
    }
    release(&p->lock);
  }
  return winner;
}

// Round-robin select from queue 1. Returns with lock held, or 0.
// static struct proc *
// rr_select(void)
// {
//   static int rr_idx = 0;
//   struct proc *p;
//   int i;

//   for (i = 0; i < NPROC; i++)
//   {
//     int idx = (rr_idx + i) % NPROC;
//     p = &proc[idx];
//     acquire(&p->lock);
//     if (p->state == RUNNABLE && p->queue == 1)
//     {
//       rr_idx = (idx + 1) % NPROC;
//       // fresh time slice for this RR pick
//       p->ticks_used = 0;
//       p->slice_left = time_limit(1);
//       return p; // lock held
//     }
//     release(&p->lock);
//   }
//   return 0;
// }

// sudipta: Select a RUNNABLE process from Queue 1 using Round-Robin (returns with p->lock held)static struct proc *
rr_select(void)
{
  struct proc *p;
  int i, idx;

  for (i = 0; i < NPROC; i++)
  {
    idx = (rr_idx + i) % NPROC;
    p = &proc[idx];
    acquire(&p->lock);
    if (p->state == RUNNABLE && p->queue == 1)
    {
      rr_idx = (idx + 1) % NPROC;
      p->ticks_used = 0;
      p->slice_left = time_limit(1); // fresh turn at queue 1
      return p;                      // lock held
    }
    release(&p->lock);
  }
  return 0;
}

// sudipta: check for a process in queue q with remaining time slice left to resume execution
static struct proc *
continue_slice(int q)
{
  struct proc *p;

  for (p = proc; p < &proc[NPROC]; p++)
  {
    acquire(&p->lock);
    if (p->state == RUNNABLE && p->queue == q && p->slice_left > 0)
      return p; // lock held - this process still owes ticks to its turn
    release(&p->lock);
  }
  return 0;
}

void scheduler(void)
{
  struct proc *p;
  struct cpu *c = mycpu();
  // sudipta: Track if process selection represents a new scheduling turn
  int fresh;

  c->proc = 0;
  for (;;)
  {
    intr_on();
    // sudipta: acquire scheduler lock and handle MLFQ aging before selection
    acquire(&sched_lock);
    do_aging();

    fresh = 0;
    p = continue_slice(0);
    if (p == 0)
    {
      p = lottery_select(); // queue 0: lottery
      fresh = 1;
    }
    if (p == 0)
    {
      p = continue_slice(1);
      fresh = 0;
    }
    if (p == 0)
    {
      p = rr_select(); // queue 1: round-robin
      fresh = 1;
    }

    if (p == 0)
    {
      release(&sched_lock);
      continue; // nothing runnable
    }

    // p->lock is held here.
    p->state = RUNNING;
    if (fresh)
      p->times_scheduled++; // only a new turn counts as being scheduled
    c->proc = p;

    // Must drop sched_lock before swtch(): sched() insists that p->lock be
    // the only lock this CPU holds.
    release(&sched_lock);

    swtch(&c->context, &p->context);

    // Process has returned control to the scheduler.
    c->proc = 0;
    release(&p->lock);
  }
}

// sudipta: account for tick usage, update statistics, and demote process if time quantum expires
void mlfq_account_tick(void)
{
  struct proc *p = myproc();
  if (p == 0)
    return;

  acquire(&p->lock);
  p->ticks_used++;
  if (p->slice_left > 0)
    p->slice_left--;
  p->running_time++;
  if (p->queue >= 0 && p->queue <= 1)
    p->queue_ticks[p->queue]++;

  if (p->slice_left <= 0)
  {
    if (p->queue == 0)
    {
      if (print_logs)
        printf("\033[31mDEMO: Process %d (%s) ran for %d time ticks, demoted to queue 1\033[0m\n",
               p->pid, p->name, p->ticks_used);
      p->queue = 1;
      p->wait_start = ticks; // start its wait1 clock for aging
    }
    p->ticks_used = 0;
    p->slice_left = 0;
  }
  release(&p->lock);
}

// sudipta: Increment wait time for all RUNNABLE processes on timer ticks
void mlfq_wait_tick(void)
{
  struct proc *p;
  for (p = proc; p < &proc[NPROC]; p++)
  {
    acquire(&p->lock);
    if (p->state == RUNNABLE)
      p->waiting_time++;
    release(&p->lock);
  }
}

// Switch to scheduler.  Must hold only p->lock
// and have changed proc->state. Saves and restores
// intena because intena is a property of this
// kernel thread, not this CPU. It should
// be proc->intena and proc->noff, but that would
// break in the few places where a lock is held but
// there's no process.
void sched(void)
{
  int intena;
  struct proc *p = myproc();

  if (!holding(&p->lock))
    panic("sched p->lock");
  if (mycpu()->noff != 1)
    panic("sched locks");
  if (p->state == RUNNING)
    panic("sched running");
  if (intr_get())
    panic("sched interruptible");

  intena = mycpu()->intena;
  swtch(&p->context, &mycpu()->context);
  mycpu()->intena = intena;
}

// Give up the CPU for one scheduling round.
void yield(void)
{
  struct proc *p = myproc();
  // sudipta: read current tick count without acquiring tickslock inside p->lock
  uint now = ticks; // unlocked read; avoid tickslock under p->lock
  acquire(&p->lock);
  // sudipta
  p->state = RUNNABLE;
  // sudipta: update wait start time on yield
  p->wait_start = now;
  sched();
  release(&p->lock);
}

// A fork child's very first scheduling by scheduler()
// will swtch to forkret.
void forkret(void)
{
  static int first = 1;

  // Still holding p->lock from scheduler.
  release(&myproc()->lock);

  if (first)
  {
    // File system initialization must be run in the context of a
    // regular process (e.g., because it calls sleep), and thus cannot
    // be run from main().
    fsinit(ROOTDEV);

    first = 0;
    // ensure other cores see first=0.
    __sync_synchronize();
  }

  usertrapret();
}

// Atomically release lock and sleep on chan.
// Reacquires lock when awakened.
void sleep(void *chan, struct spinlock *lk)
{
  struct proc *p = myproc();

  // Must acquire p->lock in order to
  // change p->state and then call sched.
  // Once we hold p->lock, we can be
  // guaranteed that we won't miss any wakeup
  // (wakeup locks p->lock),
  // so it's okay to release lk.

  acquire(&p->lock); // DOC: sleeplock1
  release(lk);

  // sudipta: promote process to Queue 0 if it yields voluntarily before its slice expires
  if (p->slice_left > 0)
  {
    if (p->queue == 1)
    {
      if (print_logs)
        printf("\033[32mPROMO: Process %d (%s) ran for %d time ticks, promoted to queue 0\033[0m\n",
               p->pid, p->name, p->ticks_used);
      p->queue = 0;
    }
  }
  p->ticks_used = 0;
  p->slice_left = 0;

  // Go to sleep.
  p->chan = chan;
  p->state = SLEEPING;

  sched();

  // Tidy up.
  p->chan = 0;

  // Reacquire original lock.
  release(&p->lock);
  acquire(lk);
}

// Wake up all processes sleeping on chan.
// Must be called without any p->lock.
void wakeup(void *chan)
{
  struct proc *p;
  uint now = ticks;
  // sudipta: Timestamp wakeup time for wait tracking
  for (p = proc; p < &proc[NPROC]; p++)
  {
    if (p != myproc())
    {
      acquire(&p->lock);
      if (p->state == SLEEPING && p->chan == chan)
      {
        p->state = RUNNABLE;
        // sudipta: Reset wait start timestamp when awakening killed process
        p->wait_start = now;
      }
      release(&p->lock);
    }
  }
}

// Kill the process with the given pid.
// The victim won't exit until it tries to return
// to user space (see usertrap() in trap.c).
int kill(int pid)
{
  struct proc *p;

  for (p = proc; p < &proc[NPROC]; p++)
  {
    acquire(&p->lock);
    if (p->pid == pid)
    {
      p->killed = 1;
      if (p->state == SLEEPING)
      {
        // Wake process from sleep().
        p->state = RUNNABLE;
        p->wait_start = ticks; // unlocked; safe enough for aging
      }
      release(&p->lock);
      return 0;
    }
    release(&p->lock);
  }
  return -1;
}

void setkilled(struct proc *p)
{
  acquire(&p->lock);
  p->killed = 1;
  release(&p->lock);
}

int killed(struct proc *p)
{
  int k;

  acquire(&p->lock);
  k = p->killed;
  release(&p->lock);
  return k;
}

// Copy to either a user address, or kernel address,
// depending on usr_dst.
// Returns 0 on success, -1 on error.
int either_copyout(int user_dst, uint64 dst, void *src, uint64 len)
{
  struct proc *p = myproc();
  if (user_dst)
  {
    return copyout(p->pagetable, dst, src, len);
  }
  else
  {
    memmove((char *)dst, src, len);
    return 0;
  }
}

// Copy from either a user address, or kernel address,
// depending on usr_src.
// Returns 0 on success, -1 on error.
int either_copyin(void *dst, int user_src, uint64 src, uint64 len)
{
  struct proc *p = myproc();
  if (user_src)
  {
    return copyin(p->pagetable, dst, src, len);
  }
  else
  {
    memmove(dst, (char *)src, len);
    return 0;
  }
}

// Print a process listing to console.  For debugging.
// Runs when user types ^P on console.
// No lock to avoid wedging a stuck machine further.
void procdump(void)
{
  static char *states[] = {
      [UNUSED] "unused",
      [USED] "used",
      [SLEEPING] "sleep ",
      [RUNNABLE] "runble",
      [RUNNING] "run   ",
      [ZOMBIE] "zombie"};
  struct proc *p;
  char *state;

  printf("\n");
  for (p = proc; p < &proc[NPROC]; p++)
  {
    if (p->state == UNUSED)
      continue;
    if (p->state >= 0 && p->state < NELEM(states) && states[p->state])
      state = states[p->state];
    else
      state = "???";
    printf("%d %s %s", p->pid, state, p->name);
    printf("\n");
  }
}

// sudipta: populates pstat user struct with active process scheduling metrics
int fill_pstat(struct pstat *pst)
{
  struct proc *p;
  int i;

  for (i = 0; i < NPROC; i++)
  {
    pst->pid[i] = 0;
    pst->inuse[i] = 0;
    pst->inQ[i] = 0;
    pst->waiting_time[i] = 0;
    pst->running_time[i] = 0;
    pst->times_scheduled[i] = 0;
    pst->tickets_original[i] = 0;
    pst->tickets_current[i] = 0;
    pst->queue_ticks[i][0] = 0;
    pst->queue_ticks[i][1] = 0;
  }

  for (i = 0; i < NPROC; i++)
  {
    p = &proc[i];
    acquire(&p->lock);
    if (p->state != UNUSED)
    {
      pst->pid[i] = p->pid;
      pst->inuse[i] = (p->state == RUNNING) ? 1 : 0;
      pst->inQ[i] = p->queue;
      pst->waiting_time[i] = p->waiting_time;
      pst->running_time[i] = p->running_time;
      pst->times_scheduled[i] = p->times_scheduled;
      pst->tickets_original[i] = p->tickets_original;
      pst->tickets_current[i] = p->tickets_current;
      pst->queue_ticks[i][0] = p->queue_ticks[0];
      pst->queue_ticks[i][1] = p->queue_ticks[1];
    }
    release(&p->lock);
  }
  return 0;
}