#include "kernel/msgbuf.h"
#include "kernel/array.h"
struct stat;
//sudipta
struct syscall_stat {
    char syscall_name[16];
    int count;
    int accum_time;
};

struct syscall_record {
  int syscall_num;
  int return_val;
};

struct audit_trail {
  int count;
  struct syscall_record records[3];
};

struct msg_buffer;
struct array;

// system calls
int fork(void);
int exit(int) __attribute__((noreturn));
int wait(int*);
int pipe(int*);
int write(int, const void*, int);
int read(int, void*, int);
int close(int);
int kill(int);
int exec(const char*, char**);
int open(const char*, int);
int mknod(const char*, short, short);
int unlink(const char*);
int fstat(int fd, struct stat*);
int link(const char*, const char*);
int mkdir(const char*);
int chdir(const char*);
int dup(int);
int getpid(void);
char* sbrk(int);
int sleep(int);
int uptime(void);
//sudipta
int history(int, struct syscall_stat*);
int trace(int);
int getAuditTrail(struct audit_trail*);
int startStopwatch(void);
int readStopwatch(void);
int limitsyscall(int, int);
int setCipherKey(int);
int transformBuffer(struct msg_buffer*);
int setSeed(int);
uint64 sample(struct array*, int);

// ulib.c
int stat(const char*, struct stat*);
char* strcpy(char*, const char*);
void *memmove(void*, const void*, int);
char* strchr(const char*, char c);
int strcmp(const char*, const char*);
void fprintf(int, const char*, ...) __attribute__ ((format (printf, 2, 3)));
void printf(const char*, ...) __attribute__ ((format (printf, 1, 2)));
char* gets(char*, int max);
uint strlen(const char*);
void* memset(void*, int, uint);
void* malloc(uint);
void free(void*);
int atoi(const char*);
int memcmp(const void *, const void *, uint);
void *memcpy(void *, const void *, uint);
