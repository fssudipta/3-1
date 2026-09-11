#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"
#include "kernel/msgbuf.h"

int main(int argc, char *argv[])
{
  if(argc != 2) {
    fprintf(2, "Usage: cipher_run <text>\n");
    exit(1);
  }

  struct msg_buffer buf;
  memset(&buf, 0, sizeof(buf));

  buf.len = strlen(argv[1]);
  if(buf.len >= 32)
    buf.len = 31;

  memmove(buf.data, argv[1], buf.len);
  buf.data[buf.len] = '\0';

  if(transformBuffer(&buf) < 0) {
    fprintf(2, "Transformation failed\n");
    exit(1);
  }

  printf("Transformed: %s\n", buf.data);
  exit(0);
}