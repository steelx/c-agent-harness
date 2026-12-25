#include "cJSON.h"
#include "chat.h"
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
  if (argc != 2 || !argv[1][0]) return 1;

  cJSON *history = new_chat();
  char *json = NULL;
  if (history && say(history, "user", argv[1]))
  {
    json = encode(history, "lab-model");
  }

  cJSON_Delete(history);
  if (!json) return 1;

  puts(json);
  cJSON_free(json);
  return 0;
}
