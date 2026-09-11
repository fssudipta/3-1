#include "types.h"
#include "param.h"
#include "memlayout.h"
#include "riscv.h"
#include "spinlock.h"
#include "proc.h"
#include "syscall.h"
#include "defs.h"
//sudipta
#include "syscall_stat.h"
//sudipta
#define NSYSCALL 24
//sudipta
struct {
  struct spinlock lock;
  int count;
  int accum_time;
} syscall_stats[NSYSCALL];
struct spinlock history_lock;

// Fetch the uint64 at addr from the current process.
int
fetchaddr(uint64 addr, uint64 *ip)
{
  struct proc *p = myproc();
  if(addr >= p->sz || addr+sizeof(uint64) > p->sz) // both tests needed, in case of overflow
    return -1;
  if(copyin(p->pagetable, (char *)ip, addr, sizeof(*ip)) != 0)
    return -1;
  return 0;
}

// Fetch the nul-terminated string at addr from the current process.
// Returns length of string, not including nul, or -1 for error.
int
fetchstr(uint64 addr, char *buf, int max)
{
  struct proc *p = myproc();
  if(copyinstr(p->pagetable, buf, addr, max) < 0)
    return -1;
  return strlen(buf);
}

static uint64
argraw(int n)
{
  struct proc *p = myproc();
  switch (n) {
  case 0:
    return p->trapframe->a0;
  case 1:
    return p->trapframe->a1;
  case 2:
    return p->trapframe->a2;
  case 3:
    return p->trapframe->a3;
  case 4:
    return p->trapframe->a4;
  case 5:
    return p->trapframe->a5;
  }
  panic("argraw");
  return -1;
}

// Fetch the nth 32-bit system call argument.
void
argint(int n, int *ip)
{
  *ip = argraw(n);
}

// Retrieve an argument as a pointer.
// Doesn't check for legality, since
// copyin/copyout will do that.
void
argaddr(int n, uint64 *ip)
{
  *ip = argraw(n);
}

// Fetch the nth word-sized system call argument as a null-terminated string.
// Copies into buf, at most max.
// Returns string length if OK (including nul), -1 if error.
int
argstr(int n, char *buf, int max)
{
  uint64 addr;
  argaddr(n, &addr);
  return fetchstr(addr, buf, max);
}

// Prototypes for the functions that handle system calls.
extern uint64 sys_fork(void);
extern uint64 sys_exit(void);
extern uint64 sys_wait(void);
extern uint64 sys_pipe(void);
extern uint64 sys_read(void);
extern uint64 sys_kill(void);
extern uint64 sys_exec(void);
extern uint64 sys_fstat(void);
extern uint64 sys_chdir(void);
extern uint64 sys_dup(void);
extern uint64 sys_getpid(void);
extern uint64 sys_sbrk(void);
extern uint64 sys_sleep(void);
extern uint64 sys_uptime(void);
extern uint64 sys_open(void);
extern uint64 sys_write(void);
extern uint64 sys_mknod(void);
extern uint64 sys_unlink(void);
extern uint64 sys_link(void);
extern uint64 sys_mkdir(void);
extern uint64 sys_close(void);
//sudipta
extern uint64 sys_history(void);
extern uint64 sys_trace(void);
extern uint64 sys_getAuditTrail(void);
extern uint64 sys_startStopwatch(void);
extern uint64 sys_readStopwatch(void);
extern uint64 sys_limitsyscall(void);
extern uint64 sys_setCipherKey(void);
extern uint64 sys_transformBuffer(void);
extern uint64 sys_setSeed(void);
extern uint64 sys_sample(void);

// An array mapping syscall numbers from syscall.h
// to the function that handles the system call.
static uint64 (*syscalls[])(void) = {
[SYS_fork]    sys_fork,
[SYS_exit]    sys_exit,
[SYS_wait]    sys_wait,
[SYS_pipe]    sys_pipe,
[SYS_read]    sys_read,
[SYS_kill]    sys_kill,
[SYS_exec]    sys_exec,
[SYS_fstat]   sys_fstat,
[SYS_chdir]   sys_chdir,
[SYS_dup]     sys_dup,
[SYS_getpid]  sys_getpid,
[SYS_sbrk]    sys_sbrk,
[SYS_sleep]   sys_sleep,
[SYS_uptime]  sys_uptime,
[SYS_open]    sys_open,
[SYS_write]   sys_write,
[SYS_mknod]   sys_mknod,
[SYS_unlink]  sys_unlink,
[SYS_link]    sys_link,
[SYS_mkdir]   sys_mkdir,
[SYS_close]   sys_close,
//sudipta
[SYS_history] sys_history,
[SYS_trace]   sys_trace,
[SYS_getAuditTrail] sys_getAuditTrail,
[SYS_startStopwatch] sys_startStopwatch,
[SYS_readStopwatch] sys_readStopwatch,
[SYS_limitsyscall] sys_limitsyscall,
[SYS_setCipherKey]    sys_setCipherKey,
[SYS_transformBuffer] sys_transformBuffer,
[SYS_setSeed] sys_setSeed,
[SYS_sample] sys_sample,
};

//sudipta
static char *syscall_names[] = {
[SYS_fork]    "fork",
[SYS_exit]    "exit",
[SYS_wait]    "wait",
[SYS_pipe]    "pipe",
[SYS_read]    "read",
[SYS_kill]    "kill",
[SYS_exec]    "exec",
[SYS_fstat]   "fstat",
[SYS_chdir]   "chdir",
[SYS_dup]     "dup",
[SYS_getpid]  "getpid",
[SYS_sbrk]    "sbrk",
[SYS_sleep]   "sleep",
[SYS_uptime]  "uptime",
[SYS_open]    "open",
[SYS_write]   "write",
[SYS_mknod]   "mknod",
[SYS_unlink]  "unlink",
[SYS_link]    "link",
[SYS_mkdir]   "mkdir",
[SYS_close]   "close",
[SYS_history] "history",
[SYS_trace]   "trace",
[SYS_getAuditTrail] "getAuditTrail",
[SYS_startStopwatch] "startStopwatch",
[SYS_readStopwatch] "readStopwatch",
[SYS_limitsyscall] "limitsyscall",
};

// void
// syscall(void)
// {
//   int num;
//   struct proc *p = myproc();

//   num = p->trapframe->a7;
//   if(num > 0 && num < NELEM(syscalls) && syscalls[num]) {
//     // Use num to lookup the system call function for num, call it,
//     // and store its return value in p->trapframe->a0
//     p->trapframe->a0 = syscalls[num]();
//   } else {
//     printf("%d %s: unknown sys call %d\n",
//             p->pid, p->name, num);
//     p->trapframe->a0 = -1;
//   }
// }

//sudipta
void
syscall(void)
{
  int num;
  struct proc *p = myproc();
  uint start_ticks, end_ticks;
  uint64 saved_a0, saved_a1, saved_a2;
  //uint64 saved_a3, saved_a4, saved_a5;

  num = p->trapframe->a7;
  if(num > 0 && num < NELEM(syscalls) && syscalls[num]) {

    // Save original arguments
    saved_a0 = p->trapframe->a0;
    saved_a1 = p->trapframe->a1;
    saved_a2 = p->trapframe->a2;
    //saved_a3 = p->trapframe->a3;
    //saved_a4 = p->trapframe->a4;
    //saved_a5 = p->trapframe->a5;

    // pre-fetch string arguments if we are tracing
    // (needed because exec replaces user memory)
    char str0[MAXPATH] = {0};
    char str1[MAXPATH] = {0};
    int has_str0 = 0, has_str1 = 0;

    if(p->traced == num){
      switch(num){
      case SYS_exec:
      case SYS_open:
      case SYS_chdir:
      case SYS_unlink:
      case SYS_mkdir:
      case SYS_mknod:
        if(argstr(0, str0, MAXPATH) >= 0)
          has_str0 = 1;
        break;
      case SYS_link:
        if(argstr(0, str0, MAXPATH) >= 0)
          has_str0 = 1;
        if(argstr(1, str1, MAXPATH) >= 0)
          has_str1 = 1;
        break;
      }
    }

    // measure time, miltesena keno 
    acquire(&tickslock);
    start_ticks = ticks;
    release(&tickslock);

    // Call the real system call
    p->trapframe->a0 = syscalls[num]();

    acquire(&tickslock);
    end_ticks = ticks;
    release(&tickslock);

    // Update history statistics
    if(num < NSYSCALL){
      acquire(&syscall_stats[num].lock);
      syscall_stats[num].count++;
      syscall_stats[num].accum_time += (end_ticks - start_ticks);
      release(&syscall_stats[num].lock);
    }

    if(num!=SYS_getAuditTrail){
      for(int i=2; i>0; i--) p->audit.records[i]=p->audit.records[i-1];
      p->audit.records[0].syscall_num=num;
      p->audit.records[0].return_val=(int)p->trapframe->a0;
      if(p->audit.count<3) p->audit.count++;
    }

    if(p->traced == num){
      printf("pid: %d, syscall: %s, args: (", p->pid, syscall_names[num]);

      switch(num){
      case SYS_fork:
      case SYS_getpid:
      case SYS_uptime:
        // no arguments
        break;

      case SYS_exit:
      case SYS_kill:
      case SYS_dup:
      case SYS_sbrk:
      case SYS_sleep:
      case SYS_close:
      case SYS_trace:
        printf("%d", (int)saved_a0);
        break;

      case SYS_wait:
      case SYS_pipe:
        printf("%p", (void*)saved_a0);
        break;

      case SYS_read:
      case SYS_write:
        printf("%d, %p, %d",
               (int)saved_a0,
               (void*)saved_a1,
               (int)saved_a2);
        break;

      case SYS_exec:
        if(has_str0) printf("%s, ", str0);
        else         printf("?, ");
        printf("%p", (void*)saved_a1);
        break;

      case SYS_fstat:
        printf("%d, %p", (int)saved_a0, (void*)saved_a1);
        break;

      case SYS_chdir:
      case SYS_unlink:
      case SYS_mkdir:
        if(has_str0) printf("%s", str0);
        else         printf("?");
        break;

      case SYS_open:
        if(has_str0) printf("%s, ", str0);
        else         printf("?, ");
        printf("%d", (int)saved_a1);
        break;

      case SYS_mknod:
        if(has_str0) printf("%s, ", str0);
        else         printf("?, ");
        printf("%d, %d", (int)saved_a1, (int)saved_a2);
        break;

      case SYS_link:
        if(has_str0) printf("%s, ", str0);
        else         printf("?, ");
        if(has_str1) printf("%s", str1);
        else         printf("?");
        break;

      case SYS_history:
        printf("%d, %p", (int)saved_a0, (void*)saved_a1);
        break;

      default:
        printf("%p", (void*)saved_a0);
        break;
      }

      printf("), return: %d\n", (int)p->trapframe->a0);
    }
  } else {
    printf("%d %s: unknown sys call %d\n",
            p->pid, p->name, num);
    p->trapframe->a0 = -1;
  }
}

// void
// syscall(void)
// {
//   int num;
//   struct proc *p = myproc();

//   num = p->trapframe->a7;
//   if(num > 0 && num < NELEM(syscalls) && syscalls[num]) {
//     // Check if limits apply for this syscall
//     if(p->syscall_limits[num] >= 0) {
//       if(p->syscall_counts[num] >= p->syscall_limits[num]) {
//         p->trapframe->a0 = -1; // Fail call and return -1
//         return;
//       }
//       p->syscall_counts[num]++;
//     }

//     p->trapframe->a0 = syscalls[num]();
//   } else {
//     printf("%d %s: unknown sys call %d\n",
//             p->pid, p->name, num);
//     p->trapframe->a0 = -1;
//   }
// }

//sudipta
void 
syscall_stats_init(void)
{
  for(int i=0; i<NSYSCALL; i++){
    initlock(&syscall_stats[i].lock, "syscall_stat");
    syscall_stats[i].count=0;
    syscall_stats[i].accum_time=0;
  }
}

//sudipta
int 
get_syscall_stat(int num, struct syscall_stat *st)
{
  if(num<=0 || num>=NSYSCALL || !syscall_names[num]) return -1;
  acquire(&syscall_stats[num].lock);
  safestrcpy(st->syscall_name, syscall_names[num], sizeof(st->syscall_name));
  st->count=syscall_stats[num].count;
  st->accum_time=syscall_stats[num].accum_time;
  release(&syscall_stats[num].lock);
  return 0;
}