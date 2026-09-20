#include "kernel/types.h"
#include "kernel/stat.h"
#include "user/user.h"

int main(int argc, char *argv[])
{
  if(argc != 2) {
    fprintf(2, "Usage: cipher_key <key>\n");
    exit(1);
  }

  int key = atoi(argv[1]);
  if(setCipherKey(key) < 0) {
    fprintf(2, "Failed to set cipher key\n");
    exit(1);
  }

  printf("Cipher key set to %d\n", key);
  exit(0);
}