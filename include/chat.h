#ifndef HARNESS_CHAT_H
#define HARNESS_CHAT_H

#include <cJSON.h>

bool say(cJSON *history, const char *role, const char *text);
cJSON *new_chat(void);
char *encode(const cJSON *history, const char *model);

#endif /* HARNESS_CHAT_H */
