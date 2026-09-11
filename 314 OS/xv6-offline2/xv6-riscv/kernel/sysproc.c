#include "types.h"
#include "riscv.h"
#include "defs.h"
#include "param.h"
#include "memlayout.h"
#include "spinlock.h"
#include "proc.h"
//sudipta
#include "syscall.h"
#include "syscall_stat.h"
#include "msgbuf.h"
#include "array.h"

uint64
sys_exit(void)
{
  int n;
  argint(0, &n);
  exit(n);
  return 0;  // not reached
}

uint64
sys_getpid(void)
{
  return myproc()->pid;
}

uint64
sys_fork(void)
{
  return fork();
}

uint64
sys_wait(void)
{
  uint64 p;
  argaddr(0, &p);
  return wait(p);
}

uint64
sys_sbrk(void)
{
  uint64 addr;
  int n;

  argint(0, &n);
  addr = myproc()->sz;
  if(growproc(n) < 0)
    return -1;
  return addr;
}

uint64
sys_sleep(void)
{
  int n;
  uint ticks0;

  argint(0, &n);
  if(n < 0)
    n = 0;
  acquire(&tickslock);
  ticks0 = ticks;
  while(ticks - ticks0 < n){
    if(killed(myproc())){
      release(&tickslock);
      return -1;
    }
    sleep(&ticks, &tickslock);
  }
  release(&tickslock);
  return 0;
}

uint64
sys_kill(void)
{
  int pid;

  argint(0, &pid);
  return kill(pid);
}

// return how many clock tick interrupts have occurred
// since start.
uint64
sys_uptime(void)
{
  uint xticks;

  acquire(&tickslock);
  xticks = ticks;
  release(&tickslock);
  return xticks;
}

//sudipta
uint64
sys_trace(void)
{
  int n;
  argint(0, &n);
  myproc()->traced=n;
  return 0;
}

//sudipta
uint64
sys_history(void)
{
  int num;
  uint64 addr;
  struct syscall_stat st;
  argint(0, &num);
  argaddr(1, &addr);
  if(get_syscall_stat(num, &st)<0) return -1;
  if(copyout(myproc()->pagetable, addr, (char*)&st, sizeof(st))<0) return -1;
  return 0;
}

uint64
sys_getAuditTrail(void)
{
  uint64 addr;
  struct proc *p=myproc();
  argaddr(0, &addr);
  if(copyout(myproc()->pagetable, addr, (char*)&p->audit, sizeof(p->audit))<0) return -1;
  return 0;
}

static uint global_stopwatch_start = 0;
static int global_stopwatch_running = 0;

uint64
sys_startStopwatch(void)
{
  struct proc *p = myproc();

  acquire(&tickslock);
  global_stopwatch_start = ticks;
  global_stopwatch_running = 1;

  // Set stopwatch state on current process and its parent shell
  p->start_ticks = ticks;
  p->is_running = 1;
  if (p->parent) {
    p->parent->start_ticks = ticks;
    p->parent->is_running = 1;
  }
  release(&tickslock);

  return 0;
}

uint64
sys_readStopwatch(void)
{
  struct proc *p = myproc();
  uint now, start;

  acquire(&tickslock);
  
  // Check process, parent shell, or global stopwatch state
  int running = p->is_running || (p->parent && p->parent->is_running) || global_stopwatch_running;
  if (!running) {
    release(&tickslock);
    return -1;
  }

  now = ticks;
  if (p->is_running) {
    start = p->start_ticks;
  } else if (p->parent && p->parent->is_running) {
    start = p->parent->start_ticks;
  } else {
    start = global_stopwatch_start;
  }

  release(&tickslock);

  return (now - start);
}

uint64
sys_limitsyscall(void)
{
  int num, limit;
  argint(0, &num);
  argint(1, &limit);

  if(num<=0 || num>=32 ||limit<0) return -1;
  struct proc *p=myproc();
  p->syscall_limits[num]=limit;
  p->syscall_counts[num]=0;
  return 0;
}

static int kernel_cipher_key=0;
uint64
sys_setCipherKey(void)
{
  int key;
  argint(0, &key);
  if(key < 1 || key > 25) return -1;
  kernel_cipher_key=key;
  return 0;
}

uint64
sys_transformBuffer(void)
{
  uint64 addr;
  struct msg_buffer buf;
  struct proc *p = myproc();

  argaddr(0, &addr);

  // Copy struct from user space to kernel space
  if(copyin(p->pagetable, (char *)&buf, addr, sizeof(buf)) < 0)
    return -1;

  // Apply Caesar cipher transformation
  for(int i = 0; i < buf.len && i < 32; i++) {
    char c = buf.data[i];
    if(c >= 'a' && c <= 'z') {
      buf.data[i] = 'a' + (c - 'a' + kernel_cipher_key) % 26;
    } else if(c >= 'A' && c <= 'Z') {
      buf.data[i] = 'A' + (c - 'A' + kernel_cipher_key) % 26;
    }
  }

  // Copy updated struct back to user space
  if(copyout(p->pagetable, addr, (char *)&buf, sizeof(buf)) < 0)
    return -1;

  return 0;
}

static int kernel_seed=0;
uint64
sys_setSeed(void)
{
  int z;
  argint(0, &z);
  kernel_seed=z;
  return 0;
}

uint64 
sys_sample(void)
{
  uint64 addr;
  int k;
  struct array arr;
  struct proc *p=myproc();

  argaddr(0, &addr);
  argint(1, &k);

  if(copyin(p->pagetable, (char*)&arr, addr, sizeof(arr))<0) return -1;
  if(arr.len<=0||arr.len>15||k<0||k>15) return -1;
  for (int i=0; i<k; i++){
    kernel_seed++;
    int idx=kernel_seed%arr.len;
    if(idx<0) idx+=arr.len;
    arr.selected[i]=arr.array[idx];
  }
  if(copyout(p->pagetable, addr, (char*)&arr, sizeof(arr))<0) return -1;
  return addr;
}